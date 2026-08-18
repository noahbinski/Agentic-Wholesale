-- Retention and deletion.
-- The shortest applicable period wins: source contract, federal baseline,
-- jurisdiction overlay, or a narrower market-pack rule.
-- Suppression records and evidence chains survive every deletion.

BEGIN;

-- ============================================================================
-- RETENTION RULES
-- ============================================================================

CREATE TABLE IF NOT EXISTS core.retention_rules (
  rule_id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id     uuid NOT NULL REFERENCES core.organizations,
  market_id           uuid REFERENCES core.markets,        -- null = org-wide default
  data_category       text NOT NULL,
  source_id           text REFERENCES core.data_sources,   -- null = any source
  retention_days      integer NOT NULL CHECK (retention_days >= 0),
  basis               text NOT NULL,                       -- SOURCE_CONTRACT | FEDERAL | STATE | MARKET_PACK
  authority_citation  text,
  effective_at        date NOT NULL DEFAULT current_date,
  approved_by         uuid REFERENCES core.users,
  UNIQUE (organization_id, market_id, data_category, source_id, basis)
);

-- Effective retention is the MINIMUM across every applicable rule.
CREATE OR REPLACE FUNCTION core.effective_retention_days(
  p_org uuid, p_market uuid, p_category text, p_source text
) RETURNS integer
LANGUAGE sql STABLE AS $$
  SELECT min(retention_days)
  FROM core.retention_rules
  WHERE organization_id = p_org
    AND data_category = p_category
    AND (market_id IS NULL OR market_id = p_market)
    AND (source_id IS NULL OR source_id = p_source)
    AND effective_at <= current_date;
$$;

-- ============================================================================
-- LEGAL HOLD
-- ============================================================================

CREATE TABLE IF NOT EXISTS core.legal_holds (
  hold_id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  scope_kind        text NOT NULL,                 -- DEAL | ENTITY | MARKET | SOURCE_RUN
  scope_id          text NOT NULL,
  reason            text NOT NULL,
  placed_by         uuid NOT NULL REFERENCES core.users,
  placed_at         timestamptz NOT NULL DEFAULT now(),
  released_by       uuid REFERENCES core.users,
  released_at       timestamptz
);
CREATE INDEX IF NOT EXISTS legal_holds_active ON core.legal_holds (scope_kind, scope_id)
  WHERE released_at IS NULL;

CREATE OR REPLACE FUNCTION core.under_legal_hold(p_kind text, p_id text) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT EXISTS (
    SELECT 1 FROM core.legal_holds
    WHERE scope_kind = p_kind AND scope_id = p_id AND released_at IS NULL
  );
$$;

-- ============================================================================
-- DELETION RUNS
-- ============================================================================

CREATE TABLE IF NOT EXISTS core.deletion_runs (
  deletion_run_id   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  kind              text NOT NULL,                 -- SCHEDULED | DATA_SUBJECT_REQUEST | SOURCE_TERMS
  data_category     text NOT NULL,
  rule_basis        text,
  selected_count    integer NOT NULL DEFAULT 0,
  deleted_count     integer NOT NULL DEFAULT 0,
  skipped_hold_count integer NOT NULL DEFAULT 0,
  vendors_notified  text[] NOT NULL DEFAULT '{}',
  vendors_confirmed text[] NOT NULL DEFAULT '{}',
  verified          boolean NOT NULL DEFAULT false,
  started_at        timestamptz NOT NULL DEFAULT now(),
  finished_at       timestamptz,
  failure_reason    text,
  -- An unverified run has not succeeded, regardless of counts.
  CONSTRAINT finished_runs_must_verify
    CHECK (finished_at IS NULL OR verified OR failure_reason IS NOT NULL)
);

-- ============================================================================
-- SELECTION VIEWS  (what is due, excluding holds)
-- ============================================================================

CREATE OR REPLACE VIEW core.due_source_records AS
SELECT sr.source_record_id, sr.organization_id, sr.market_id, sr.source_id, sr.retention_delete_at
FROM core.source_records sr
WHERE sr.retention_delete_at IS NOT NULL
  AND sr.retention_delete_at <= now()
  AND NOT core.under_legal_hold('SOURCE_RUN', sr.run_id::text);

CREATE OR REPLACE VIEW pii.due_contact_candidates AS
SELECT c.contact_id, c.organization_id, c.entity_id, c.retention_delete_at
FROM pii.contact_candidates c
WHERE c.retention_delete_at IS NOT NULL
  AND c.retention_delete_at <= now()
  AND NOT core.under_legal_hold('ENTITY', c.entity_id::text);

CREATE OR REPLACE VIEW core.due_conversations AS
SELECT cv.conversation_id, cv.deal_id, cv.retention_delete_at
FROM core.conversations cv
WHERE cv.retention_delete_at IS NOT NULL
  AND cv.retention_delete_at <= now()
  AND NOT core.under_legal_hold('DEAL', cv.deal_id::text);

-- ============================================================================
-- MINIMIZATION
-- ============================================================================

-- Deleting a contact preserves the hashed identifier in suppressions so a
-- purged contact still cannot be reached. The suppression row is never touched.
CREATE OR REPLACE FUNCTION pii.minimize_contact(p_contact_id uuid) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE
  v_entity uuid;
  v_hash   char(64);
  v_org    uuid;
BEGIN
  SELECT entity_id, endpoint_hash, organization_id
    INTO v_entity, v_hash, v_org
  FROM pii.contact_candidates WHERE contact_id = p_contact_id;

  IF NOT FOUND THEN
    RETURN;
  END IF;

  IF core.under_legal_hold('ENTITY', v_entity::text) THEN
    RAISE EXCEPTION 'contact % is under legal hold', p_contact_id;
  END IF;

  -- If suppressed, ensure the suppression retains the hash before the row goes.
  UPDATE core.suppressions
     SET endpoint_hash = coalesce(endpoint_hash, v_hash)
   WHERE organization_id = v_org AND entity_id = v_entity;

  DELETE FROM pii.contact_candidates WHERE contact_id = p_contact_id;
END;
$$;

-- Source records are minimized rather than dropped: the evidence chain
-- (raw object hash, run, fingerprint) survives so past decisions stay auditable.
CREATE OR REPLACE FUNCTION core.minimize_source_record(p_id text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  UPDATE core.source_records
     SET payload = jsonb_build_object('_minimized', true, '_minimized_at', now()),
         source_url = NULL,
         retention_delete_at = NULL,
         warnings = array_append(warnings, 'RETENTION_MINIMIZED')
   WHERE source_record_id = p_id;
END;
$$;

-- ============================================================================
-- SCHEDULING HELPERS
-- ============================================================================

-- Set retention_delete_at at insert time from the effective rule, so the
-- deletion job never has to recompute policy at scan time.
CREATE OR REPLACE FUNCTION core.set_source_record_retention() RETURNS trigger AS $$
DECLARE
  v_days integer;
BEGIN
  IF NEW.retention_delete_at IS NULL THEN
    v_days := core.effective_retention_days(
      NEW.organization_id, NEW.market_id, 'RAW_SOURCE_RECORD', NEW.source_id);
    IF v_days IS NOT NULL THEN
      NEW.retention_delete_at := NEW.fetched_at + make_interval(days => v_days);
    END IF;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS source_records_set_retention ON core.source_records;
CREATE TRIGGER source_records_set_retention
  BEFORE INSERT ON core.source_records
  FOR EACH ROW EXECUTE FUNCTION core.set_source_record_retention();

-- ============================================================================
-- NOTES
-- ============================================================================
-- 1. A deletion that cannot be verified is a failure. finished_runs_must_verify
--    prevents a run reporting success without verification.
-- 2. Vendor propagation is part of the run record. A run with unconfirmed
--    vendors is not complete.
-- 3. Backups, search indexes, caches, and analytics copies are outside this
--    file; the deletion job must cover them and record the coverage.
-- 4. Suppression rows have no delete grant for any application role
--    (see rls_policies.sql) and are excluded from every selection view.
-- 5. Executed contracts, disclosures, and settlement records are exempt from
--    routine deletion and are minimized only under explicit counsel direction.

COMMIT;
