-- Row-level security, roles, and grants.
-- The application is not the only gate. Every tenant-scoped table enforces
-- organization, market, and (where applicable) deal scope in the database.
--
-- Session context is set by the connection pool on every checkout:
--   SET LOCAL app.organization_id = '<uuid>';
--   SET LOCAL app.user_id         = '<uuid>';
--   SET LOCAL app.role            = '<ROLE>';
-- A missing setting yields NULL, and every policy fails closed on NULL.

BEGIN;

-- ============================================================================
-- ROLES
-- ============================================================================

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'wos_app') THEN
    CREATE ROLE wos_app NOLOGIN;          -- normal application traffic
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'wos_pii') THEN
    CREATE ROLE wos_pii NOLOGIN;          -- may read pii schema; granted narrowly
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'wos_audit_writer') THEN
    CREATE ROLE wos_audit_writer NOLOGIN; -- INSERT only on audit
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'wos_readonly') THEN
    CREATE ROLE wos_readonly NOLOGIN;     -- auditors
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'wos_retention') THEN
    CREATE ROLE wos_retention NOLOGIN;    -- deletion jobs only
  END IF;
END $$;

GRANT USAGE ON SCHEMA core TO wos_app, wos_pii, wos_readonly, wos_retention;
GRANT USAGE ON SCHEMA pii  TO wos_pii, wos_retention;
GRANT USAGE ON SCHEMA audit TO wos_app, wos_audit_writer, wos_readonly;

GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA core TO wos_app;
GRANT SELECT ON ALL TABLES IN SCHEMA core TO wos_readonly;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA pii TO wos_pii;
GRANT SELECT, DELETE, UPDATE ON ALL TABLES IN SCHEMA pii TO wos_retention;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA core TO wos_app;

-- Audit: insert only. No application role may update or delete, and the
-- append-only triggers in schema.sql enforce it even for a privileged role.
GRANT INSERT, SELECT ON audit.audit_events TO wos_audit_writer;
GRANT SELECT ON audit.audit_events TO wos_readonly, wos_app;
REVOKE UPDATE, DELETE ON audit.audit_events FROM wos_app, wos_audit_writer, wos_pii;

-- Deals are never hard-deleted by the application; they reach a terminal state.
REVOKE DELETE ON core.deals, core.contracts, core.offers, core.closings,
                 core.approvals, core.disclosure_deliveries, core.suppressions
  FROM wos_app;

-- Suppression records survive everything.
REVOKE DELETE ON core.suppressions FROM wos_app, wos_pii, wos_retention;

-- ============================================================================
-- HELPERS
-- ============================================================================

CREATE OR REPLACE FUNCTION core.current_org() RETURNS uuid
LANGUAGE sql STABLE AS $$
  SELECT nullif(current_setting('app.organization_id', true), '')::uuid;
$$;

CREATE OR REPLACE FUNCTION core.current_user_id() RETURNS uuid
LANGUAGE sql STABLE AS $$
  SELECT nullif(current_setting('app.user_id', true), '')::uuid;
$$;

-- Market visibility: an unscoped grant sees every market in the org; a
-- market-scoped grant sees only its own. Expired grants count for nothing.
CREATE OR REPLACE FUNCTION core.can_see_market(target_market uuid) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT EXISTS (
    SELECT 1 FROM core.role_grants g
    WHERE g.user_id = core.current_user_id()
      AND g.organization_id = core.current_org()
      AND (g.expires_at IS NULL OR g.expires_at > now())
      AND g.deal_id IS NULL
      AND (g.market_id IS NULL OR g.market_id = target_market)
  );
$$;

-- Deal visibility: market access, or an explicit unexpired deal-scoped grant.
CREATE OR REPLACE FUNCTION core.can_see_deal(target_deal uuid) RETURNS boolean
LANGUAGE sql STABLE AS $$
  SELECT EXISTS (
    SELECT 1 FROM core.deals d
    WHERE d.deal_id = target_deal
      AND d.organization_id = core.current_org()
      AND core.can_see_market(d.market_id)
  ) OR EXISTS (
    SELECT 1 FROM core.role_grants g
    WHERE g.user_id = core.current_user_id()
      AND g.organization_id = core.current_org()
      AND g.deal_id = target_deal
      AND (g.expires_at IS NULL OR g.expires_at > now())
  );
$$;

-- ============================================================================
-- POLICIES — organization-scoped tables
-- ============================================================================

DO $$
DECLARE
  t text;
  org_scoped text[] := ARRAY[
    'organizations','users','role_grants','markets','data_sources','buyers',
    'idempotency_keys','approvals','field_provenance','stage_runs','model_calls',
    'tool_calls','artifacts','source_change_proposals','consents','suppressions',
    'contact_eligibility_decisions'
  ];
BEGIN
  FOREACH t IN ARRAY org_scoped LOOP
    EXECUTE format('ALTER TABLE core.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE core.%I FORCE ROW LEVEL SECURITY', t);
    IF t = 'organizations' THEN
      EXECUTE format(
        'CREATE POLICY org_isolation ON core.%I USING (organization_id = core.current_org())', t);
    ELSE
      EXECUTE format(
        'CREATE POLICY org_isolation ON core.%I USING (organization_id = core.current_org())
         WITH CHECK (organization_id = core.current_org())', t);
    END IF;
  END LOOP;
END $$;

-- ============================================================================
-- POLICIES — market-scoped tables
-- ============================================================================

DO $$
DECLARE
  t text;
  market_scoped text[] := ARRAY[
    'market_configurations','policy_packs','credentials_registrations',
    'approved_templates','market_activations','apify_tasks','buy_box_cells'
  ];
BEGIN
  FOREACH t IN ARRAY market_scoped LOOP
    EXECUTE format('ALTER TABLE core.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE core.%I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format(
      'CREATE POLICY market_isolation ON core.%I USING (core.can_see_market(market_id))
       WITH CHECK (core.can_see_market(market_id))', t);
  END LOOP;
END $$;

-- source_runs, source_records, properties carry both org and market.
DO $$
DECLARE
  t text;
  both_scoped text[] := ARRAY['source_runs','source_records','properties'];
BEGIN
  FOREACH t IN ARRAY both_scoped LOOP
    EXECUTE format('ALTER TABLE core.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE core.%I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format(
      'CREATE POLICY org_and_market_isolation ON core.%I
       USING (organization_id = core.current_org() AND core.can_see_market(market_id))
       WITH CHECK (organization_id = core.current_org() AND core.can_see_market(market_id))', t);
  END LOOP;
END $$;

-- ============================================================================
-- POLICIES — deal-scoped tables
-- ============================================================================

DO $$
DECLARE
  t text;
  deal_scoped text[] := ARRAY[
    'deals','deal_state_transitions','deal_signals','comp_sets','repair_estimates',
    'underwriting_runs','deal_scores','outreach_plans','conversations','offers',
    'contracts','disclosure_deliveries','deadlines','due_diligence_items',
    'dispositions','closings','postmortems'
  ];
BEGIN
  FOREACH t IN ARRAY deal_scoped LOOP
    EXECUTE format('ALTER TABLE core.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE core.%I FORCE ROW LEVEL SECURITY', t);
    IF t = 'deals' THEN
      EXECUTE format(
        'CREATE POLICY deal_isolation ON core.%I
         USING (organization_id = core.current_org() AND core.can_see_deal(deal_id))
         WITH CHECK (organization_id = core.current_org() AND core.can_see_market(market_id))', t);
    ELSE
      EXECUTE format(
        'CREATE POLICY deal_isolation ON core.%I
         USING (core.can_see_deal(deal_id)) WITH CHECK (core.can_see_deal(deal_id))', t);
    END IF;
  END LOOP;
END $$;

-- Property-scoped children inherit their property's market.
DO $$
DECLARE
  t text;
  property_scoped text[] := ARRAY['source_assertions','listing_events','sold_candidates','ownership_interests'];
BEGIN
  FOREACH t IN ARRAY property_scoped LOOP
    EXECUTE format('ALTER TABLE core.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE core.%I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format(
      'CREATE POLICY property_isolation ON core.%I
       USING (EXISTS (SELECT 1 FROM core.properties p
                      WHERE p.property_id = %I.property_id
                        AND p.organization_id = core.current_org()
                        AND core.can_see_market(p.market_id)))', t, t);
  END LOOP;
END $$;

-- Buyer-scoped children.
DO $$
DECLARE
  t text;
  buyer_scoped text[] := ARRAY['buy_boxes','proofs_of_funds','buyer_performance_events'];
BEGIN
  FOREACH t IN ARRAY buyer_scoped LOOP
    EXECUTE format('ALTER TABLE core.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE core.%I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format(
      'CREATE POLICY buyer_isolation ON core.%I
       USING (EXISTS (SELECT 1 FROM core.buyers b
                      WHERE b.buyer_id = %I.buyer_id
                        AND b.organization_id = core.current_org()))', t, t);
  END LOOP;
END $$;

-- ============================================================================
-- POLICIES — pii schema
-- ============================================================================

ALTER TABLE pii.owners ENABLE ROW LEVEL SECURITY;
ALTER TABLE pii.owners FORCE ROW LEVEL SECURITY;
CREATE POLICY org_isolation ON pii.owners
  USING (organization_id = core.current_org())
  WITH CHECK (organization_id = core.current_org());

ALTER TABLE pii.contact_candidates ENABLE ROW LEVEL SECURITY;
ALTER TABLE pii.contact_candidates FORCE ROW LEVEL SECURITY;
CREATE POLICY org_isolation ON pii.contact_candidates
  USING (organization_id = core.current_org())
  WITH CHECK (organization_id = core.current_org());

ALTER TABLE pii.buyer_contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE pii.buyer_contacts FORCE ROW LEVEL SECURITY;
CREATE POLICY buyer_isolation ON pii.buyer_contacts
  USING (EXISTS (SELECT 1 FROM core.buyers b
                 WHERE b.buyer_id = buyer_contacts.buyer_id
                   AND b.organization_id = core.current_org()));

-- ============================================================================
-- POLICIES — audit
-- ============================================================================

ALTER TABLE audit.audit_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit.audit_events FORCE ROW LEVEL SECURITY;
CREATE POLICY org_isolation ON audit.audit_events
  USING (organization_id = core.current_org())
  WITH CHECK (organization_id = core.current_org());

-- ============================================================================
-- NOTES
-- ============================================================================
-- 1. Every policy fails closed: a NULL session setting matches nothing.
-- 2. FORCE ROW LEVEL SECURITY applies policies to the table owner too, so a
--    misconfigured connection cannot bypass them.
-- 3. wos_app has no grant on the pii schema. Reading contact data requires
--    wos_pii, which is granted narrowly and logged at the application layer.
-- 4. Deal-scoped grants (contractors, coordinators, title) must carry an
--    expires_at; schema.sql enforces this with a CHECK constraint.
-- 5. Separation of duties is enforced by CHECK constraints on the relevant
--    tables (see market_activations) and by the approval matrix in the
--    application layer. RLS controls visibility, not authority.

COMMIT;
