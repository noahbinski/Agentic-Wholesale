-- Wholesaling OS — canonical operational schema (PostgreSQL 15+)
-- Companion files: rls_policies.sql, retention.sql, notes.md
--
-- Design rules enforced here, not by convention:
--   * source-specific values survive entity resolution
--   * scraped sold records are candidates until corroborated
--   * owner identity and contact candidate are separate
--   * suppression outlives the contact data it suppresses
--   * eligibility expires; approvals bind to artifact hashes
--   * external actions are idempotent
--   * audit is append-only and hash-chained
--   * deal state transitions are validated by trigger

BEGIN;

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "postgis";
CREATE EXTENSION IF NOT EXISTS "btree_gist";

CREATE SCHEMA IF NOT EXISTS core;      -- non-personal operational state
CREATE SCHEMA IF NOT EXISTS pii;       -- contact and identity data, separate key and grants
CREATE SCHEMA IF NOT EXISTS audit;     -- append-only

-- ============================================================================
-- ENUMS
-- ============================================================================

CREATE TYPE core.market_status         AS ENUM ('DRAFT','RESEARCHED','COUNSEL_REVIEW','APPROVED','SUSPENDED');
CREATE TYPE core.source_risk_tier      AS ENUM ('A','B','C','D');
CREATE TYPE core.source_status         AS ENUM ('DISCOVERY','TEST','ACTIVE','QUARANTINED','DISABLED','BLOCKED');
CREATE TYPE core.run_status            AS ENUM ('STARTING','RUNNING','SUCCEEDED_PENDING_SNAPSHOT','QUARANTINED','FAILED','COMPLETE');
CREATE TYPE core.permitted_use         AS ENUM ('ALLOW','DENY','QUARANTINE','NEEDS_HUMAN');
CREATE TYPE core.verification_state    AS ENUM ('CANDIDATE_ONLY','CORROBORATED','CONTRADICTED','VERIFIED');
CREATE TYPE core.fact_status           AS ENUM ('fact','estimate','hypothesis','unknown');
CREATE TYPE core.evidence_tier         AS ENUM ('T1_PRIMARY_RECORD','T2_CORROBORATED_PORTAL','T3_SINGLE_PORTAL','T4_UNSTRUCTURED_TEXT','T5_INFERRED');
CREATE TYPE core.deal_status           AS ENUM (
  'NEW','SOURCED','NORMALIZED','ENRICHED','SCREENED','UNDERWRITTEN_PRELIM',
  'CONTACT_ELIGIBLE','OUTREACH_APPROVED','ENGAGED','VERIFIED','UNDERWRITTEN_FINAL',
  'OFFER_APPROVED','OFFERED','CONTRACTED','DUE_DILIGENCE','DISPOSITION','CLOSING','CLOSED',
  'BLOCKED','REJECTED','DO_NOT_CONTACT','NO_AUTHORITY','WITHDRAWN','CANCELLED',
  'TITLE_FAILED','BUYER_FAILED','FUNDING_FAILED','COMPLIANCE_HOLD','LEGAL_REVIEW',
  'QUARANTINED','SOURCE_HOLD','MARKET_SUSPENDED');
CREATE TYPE core.channel               AS ENUM ('CALL','VOICEMAIL','EMAIL','SMS','MAIL','IN_PERSON','PORTAL_MESSAGE');
CREATE TYPE core.eligibility_status    AS ENUM ('eligible','blocked','needs_human');
CREATE TYPE core.exit_path             AS ENUM ('ASSIGNMENT','DOUBLE_CLOSE','WHOLETAIL','DIRECT_PURCHASE','REFERRAL_OR_DECLINE','NO_DEAL');
CREATE TYPE core.buyer_status          AS ENUM ('VERIFIED','UNVERIFIED','PROVISIONAL','DORMANT','SUSPENDED','RETIRED');
CREATE TYPE core.liquidity_level       AS ENUM ('DEEP','ADEQUATE','THIN','DRY');
CREATE TYPE core.pii_class             AS ENUM ('PUBLIC_PROPERTY','PUBLIC_RECORD_PERSON','CONTACT_PII','SENSITIVE_CONTEXT');

-- ============================================================================
-- GOVERNANCE, MARKETS, POLICY
-- ============================================================================

CREATE TABLE core.organizations (
  organization_id   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  legal_name        text NOT NULL,
  created_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE core.users (
  user_id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  external_subject  text NOT NULL UNIQUE,          -- OIDC subject; no local passwords
  display_name      text NOT NULL,
  mfa_assurance     text,
  active            boolean NOT NULL DEFAULT true,
  created_at        timestamptz NOT NULL DEFAULT now(),
  deactivated_at    timestamptz
);

CREATE TABLE core.role_grants (
  grant_id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  user_id           uuid NOT NULL REFERENCES core.users,
  role              text NOT NULL,                  -- shared/taxonomies/roles_and_permissions.md
  market_id         uuid,                           -- null = all markets in the org
  deal_id           uuid,                           -- non-null = deal-scoped, time-boxed
  granted_by        uuid REFERENCES core.users,
  granted_at        timestamptz NOT NULL DEFAULT now(),
  expires_at        timestamptz,
  CONSTRAINT deal_scoped_grants_must_expire CHECK (deal_id IS NULL OR expires_at IS NOT NULL)
);
CREATE INDEX ON core.role_grants (user_id, market_id) WHERE expires_at IS NULL OR expires_at > now();

CREATE TABLE core.markets (
  market_id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id           uuid NOT NULL REFERENCES core.organizations,
  slug                      text NOT NULL,
  state_code                char(2) NOT NULL,
  metro_name                text NOT NULL,
  status                    core.market_status NOT NULL DEFAULT 'DRAFT',
  suspension_reason_code    text,
  suspended_at              timestamptz,
  created_at                timestamptz NOT NULL DEFAULT now(),
  UNIQUE (organization_id, slug)
);

-- The approved configuration, content-addressed. Stage 01 refuses to run on a hash mismatch.
CREATE TABLE core.market_configurations (
  configuration_id      uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  market_id             uuid NOT NULL REFERENCES core.markets,
  version               text NOT NULL,
  configuration_sha256  char(64) NOT NULL,
  document              jsonb NOT NULL,             -- validated against target_market.schema.json
  footprint             geometry(MultiPolygon, 4326),
  created_at            timestamptz NOT NULL DEFAULT now(),
  UNIQUE (market_id, configuration_sha256)
);
CREATE INDEX ON core.market_configurations USING gist (footprint);

CREATE TABLE core.policy_packs (
  policy_pack_id    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  market_id         uuid NOT NULL REFERENCES core.markets,
  jurisdiction      text NOT NULL,
  version           text NOT NULL,
  pack_sha256       char(64) NOT NULL,
  certified_by      text,
  effective_at      date,
  review_by         date,
  blocking_issues   text[] NOT NULL DEFAULT '{}',
  approval_hash     char(64),
  UNIQUE (market_id, jurisdiction, version)
);
-- A certified pack cannot carry blocking issues.
ALTER TABLE core.policy_packs
  ADD CONSTRAINT certified_pack_has_no_blockers
  CHECK (approval_hash IS NULL OR cardinality(blocking_issues) = 0);

CREATE TABLE core.credentials_registrations (
  credential_id     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  market_id         uuid NOT NULL REFERENCES core.markets,
  kind              text NOT NULL,                  -- LICENSE | REGISTRATION | BOND | ENTITY_QUALIFICATION
  number            text,
  authority         text NOT NULL,
  holder            text NOT NULL,
  effective_at      date,
  expires_at        date,
  verified_by       uuid REFERENCES core.users,
  verified_at       timestamptz,
  active            boolean NOT NULL DEFAULT false
);
CREATE INDEX ON core.credentials_registrations (market_id, expires_at);

CREATE TABLE core.approved_templates (
  template_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  market_id         uuid NOT NULL REFERENCES core.markets,
  kind              text NOT NULL,                  -- DISCLOSURE_BLOCK | FORM | ADDENDUM | OUTREACH
  external_id       text NOT NULL,
  version           text NOT NULL,
  content_sha256    char(64) NOT NULL,
  storage_uri       text,
  approved_by       text,
  effective_at      date,
  review_by         date,
  UNIQUE (market_id, external_id, version)
);

-- The binding activation record. One active per market.
CREATE TABLE core.market_activations (
  activation_id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  market_id                 uuid NOT NULL REFERENCES core.markets,
  configuration_id          uuid NOT NULL REFERENCES core.market_configurations,
  configuration_sha256      char(64) NOT NULL,
  policy_pack_id            uuid NOT NULL REFERENCES core.policy_packs,
  title_partner_confirmed   boolean NOT NULL,
  buyer_threshold_met       boolean NOT NULL,
  source_approvals_complete boolean NOT NULL,
  approved_by_principal     uuid NOT NULL REFERENCES core.users,
  approved_by_compliance    uuid NOT NULL REFERENCES core.users,
  activated_at              timestamptz NOT NULL DEFAULT now(),
  revoked_at                timestamptz,
  CONSTRAINT activation_requires_all_gates
    CHECK (title_partner_confirmed AND buyer_threshold_met AND source_approvals_complete),
  CONSTRAINT separation_of_duties_on_activation
    CHECK (approved_by_principal <> approved_by_compliance)
);
CREATE UNIQUE INDEX one_active_activation_per_market
  ON core.market_activations (market_id) WHERE revoked_at IS NULL;

-- ============================================================================
-- SOURCES AND PROVENANCE
-- ============================================================================

CREATE TABLE core.data_sources (
  source_id                 text PRIMARY KEY,
  organization_id           uuid NOT NULL REFERENCES core.organizations,
  method                    text NOT NULL,          -- apify_actor | public_record_api | manual | ...
  source_site               text,
  risk_tier                 core.source_risk_tier NOT NULL,
  status                    core.source_status NOT NULL DEFAULT 'DISCOVERY',
  authorization_basis       text,
  intended_purposes         text[] NOT NULL DEFAULT '{}',
  prohibited_uses           text[] NOT NULL DEFAULT '{}',
  allowed_fields            text[] NOT NULL DEFAULT '{}',
  dropped_fields            text[] NOT NULL DEFAULT '{}',
  contact_use_allowed       boolean NOT NULL DEFAULT false,
  display_rights            text NOT NULL DEFAULT 'none',
  redistribution_rights     text NOT NULL DEFAULT 'none',
  raw_retention_days        integer NOT NULL DEFAULT 30,
  terms_version             text,
  terms_review_by           date,
  fallback_source_id        text REFERENCES core.data_sources,
  connector_owner           uuid REFERENCES core.users,
  approved_by               uuid REFERENCES core.users,
  registry_version          text NOT NULL,
  CONSTRAINT tier_d_never_active CHECK (NOT (risk_tier = 'D' AND status = 'ACTIVE'))
);

CREATE TABLE core.apify_actors (
  actor_id            text PRIMARY KEY,
  source_id           text REFERENCES core.data_sources,
  canonical_name      text NOT NULL,
  owner_handle        text,
  status              text NOT NULL,                -- UNRESOLVED | DISCOVERED | BAKEOFF | APPROVED | ...
  risk_tier           core.source_risk_tier NOT NULL,
  adapter             text,
  production_enabled  boolean NOT NULL DEFAULT false,
  review_by           date,
  CONSTRAINT unresolved_actor_cannot_be_enabled
    CHECK (NOT (production_enabled AND (canonical_name = 'UNRESOLVED' OR status = 'UNRESOLVED')))
);

CREATE TABLE core.actor_schema_snapshots (
  snapshot_id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  actor_id            text NOT NULL REFERENCES core.apify_actors,
  actor_build         text NOT NULL,
  schema_fingerprint  char(64) NOT NULL,
  input_schema        jsonb,
  output_schema       jsonb,
  field_contract      jsonb,
  approved_by         uuid REFERENCES core.users,
  approved_at         timestamptz,
  UNIQUE (actor_id, actor_build, schema_fingerprint)
);

CREATE TABLE core.apify_tasks (
  task_id             text PRIMARY KEY,
  actor_id            text NOT NULL REFERENCES core.apify_actors,
  market_id           uuid NOT NULL REFERENCES core.markets,
  purpose             text NOT NULL,
  template_version    text NOT NULL,
  max_items           integer NOT NULL CHECK (max_items > 0),
  max_total_charge_usd numeric(10,2) NOT NULL CHECK (max_total_charge_usd > 0),
  cadence             text,
  enabled             boolean NOT NULL DEFAULT false
);

CREATE TABLE core.source_runs (
  run_id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id         uuid NOT NULL REFERENCES core.organizations,
  market_id               uuid NOT NULL REFERENCES core.markets,
  market_configuration_sha256 char(64) NOT NULL,
  source_id               text NOT NULL REFERENCES core.data_sources,
  actor_id                text REFERENCES core.apify_actors,
  task_id                 text REFERENCES core.apify_tasks,
  actor_build             text,
  apify_run_id            text,
  dataset_id              text,
  purpose                 text NOT NULL,
  input_sha256            char(64) NOT NULL,
  input_object_uri        text,
  idempotency_key         text NOT NULL,
  status                  core.run_status NOT NULL DEFAULT 'STARTING',
  started_at              timestamptz NOT NULL DEFAULT now(),
  finished_at             timestamptz,
  item_count              integer,
  raw_object_uri          text,
  raw_sha256              char(64),
  schema_fingerprint      char(64),
  contract_test_passed    boolean,
  cost_usd                numeric(10,4),
  adapter_version         text,
  registry_version        text,
  quarantine_reason_codes text[] NOT NULL DEFAULT '{}',
  UNIQUE (idempotency_key)
);
CREATE INDEX ON core.source_runs (market_id, source_id, started_at DESC);
-- A run is not COMPLETE until its raw snapshot is durable and hash-verified.
ALTER TABLE core.source_runs
  ADD CONSTRAINT complete_requires_verified_snapshot
  CHECK (status <> 'COMPLETE' OR (raw_object_uri IS NOT NULL AND raw_sha256 IS NOT NULL AND item_count IS NOT NULL));

CREATE TABLE core.source_records (
  source_record_id      text PRIMARY KEY,
  organization_id       uuid NOT NULL REFERENCES core.organizations,
  run_id                uuid NOT NULL REFERENCES core.source_runs,
  source_id             text NOT NULL REFERENCES core.data_sources,
  market_id             uuid NOT NULL REFERENCES core.markets,
  purpose               text NOT NULL,
  permitted_use_decision core.permitted_use NOT NULL,
  rights_profile_id     text NOT NULL,
  source_url            text,
  source_listing_id     text,
  source_item_index     integer,
  fetched_at            timestamptz NOT NULL,
  raw_object_uri        text NOT NULL,
  raw_sha256            char(64) NOT NULL,
  schema_fingerprint    char(64) NOT NULL,
  adapter_version       text,
  payload               jsonb NOT NULL,             -- field-filtered; dropped fields never land here
  retention_delete_at   timestamptz,
  warnings              text[] NOT NULL DEFAULT '{}'
);
CREATE INDEX ON core.source_records (market_id, source_id, fetched_at DESC);
CREATE INDEX ON core.source_records (retention_delete_at) WHERE retention_delete_at IS NOT NULL;

-- ============================================================================
-- PROPERTY
-- ============================================================================

CREATE TABLE core.properties (
  property_id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id       uuid NOT NULL REFERENCES core.organizations,
  market_id             uuid NOT NULL REFERENCES core.markets,
  identity_confidence   numeric(4,3) NOT NULL CHECK (identity_confidence BETWEEN 0 AND 1),
  normalized_line_1     text,
  unit_number           text,
  city                  text,
  county                text,
  state_code            char(2),
  postal_code           text,
  location              geography(Point, 4326),
  geocode_precision     text,
  apn_normalized        text,
  county_fips           text,
  property_type         text,                       -- canonical; NULL when unmapped
  property_type_reason  text,
  in_approved_footprint boolean,
  duplicate_cluster_id  uuid,
  flags                 text[] NOT NULL DEFAULT '{}',
  resolution_version    text NOT NULL,
  created_at            timestamptz NOT NULL DEFAULT now(),
  updated_at            timestamptz
);
CREATE INDEX ON core.properties USING gist (location);
CREATE INDEX ON core.properties (market_id, apn_normalized);
CREATE INDEX ON core.properties (market_id, normalized_line_1, unit_number);

-- Source-specific assertions. NEVER collapsed into properties.
CREATE TABLE core.source_assertions (
  assertion_id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  property_id           uuid NOT NULL REFERENCES core.properties ON DELETE CASCADE,
  source_record_id      text NOT NULL REFERENCES core.source_records,
  source_id             text NOT NULL REFERENCES core.data_sources,
  source_listing_id     text,
  source_url            text,
  source_status_raw     text,
  source_status_canonical text,
  source_price          numeric(14,2),
  source_price_kind     text,
  source_observed_at    timestamptz,
  fetched_at            timestamptz NOT NULL,
  evidence_tier         core.evidence_tier,
  permitted_use_decision core.permitted_use NOT NULL,
  UNIQUE (property_id, source_record_id)
);
CREATE INDEX ON core.source_assertions (property_id, source_id, fetched_at DESC);

CREATE TABLE core.listing_events (
  event_id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  property_id       uuid NOT NULL REFERENCES core.properties ON DELETE CASCADE,
  source_id         text NOT NULL REFERENCES core.data_sources,
  source_record_id  text REFERENCES core.source_records,
  event_type        text NOT NULL,
  observed_at       timestamptz NOT NULL,
  from_value        jsonb,
  to_value          jsonb,
  evidence_tier     core.evidence_tier
);
CREATE INDEX ON core.listing_events (property_id, observed_at DESC);

-- Portal sold records. Candidates until corroborated.
CREATE TABLE core.sold_candidates (
  sold_candidate_id     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  property_id           uuid NOT NULL REFERENCES core.properties ON DELETE CASCADE,
  source_record_id      text NOT NULL REFERENCES core.source_records,
  sold_price            numeric(14,2),
  sold_date             date,
  verification_state    core.verification_state NOT NULL DEFAULT 'CANDIDATE_ONLY',
  corroborating_source_ids text[] NOT NULL DEFAULT '{}',
  corroborated_at       timestamptz,
  CONSTRAINT corroborated_requires_independent_source
    CHECK (verification_state <> 'CORROBORATED' OR cardinality(corroborating_source_ids) > 0)
);

-- Field-level provenance for any material derived value.
CREATE TABLE core.field_provenance (
  provenance_id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id       uuid NOT NULL REFERENCES core.organizations,
  entity_type           text NOT NULL,              -- property | deal | underwriting | ...
  entity_id             uuid NOT NULL,
  field_path            text NOT NULL,
  value                 jsonb,
  unit                  text,
  status                core.fact_status NOT NULL,
  null_reason           text,
  evidence_tier         core.evidence_tier,
  source_record_ids     text[] NOT NULL DEFAULT '{}',
  source_field_paths    text[] NOT NULL DEFAULT '{}',
  fetched_at            timestamptz,
  computed_at           timestamptz NOT NULL DEFAULT now(),
  transformation_version text NOT NULL,
  model_version         text,
  prompt_version        text,
  confidence            numeric(4,3) CHECK (confidence BETWEEN 0 AND 1),
  conflicting_values    jsonb,
  approval_id           uuid,
  CONSTRAINT null_value_requires_reason CHECK (value IS NOT NULL OR null_reason IS NOT NULL),
  CONSTRAINT hypothesis_requires_model  CHECK (status <> 'hypothesis' OR model_version IS NOT NULL)
);
CREATE INDEX ON core.field_provenance (entity_type, entity_id, field_path);

-- ============================================================================
-- OWNERS AND CONTACTS  (pii schema — separate grants and encryption)
-- ============================================================================

CREATE TABLE pii.owners (
  owner_id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  legal_name        text,
  owner_type        text,                           -- INDIVIDUAL | ENTITY | TRUST | ESTATE
  mailing_address   text,
  source_record_ids text[] NOT NULL DEFAULT '{}',
  identity_confidence numeric(4,3) CHECK (identity_confidence BETWEEN 0 AND 1),
  created_at        timestamptz NOT NULL DEFAULT now(),
  retention_delete_at timestamptz
);

CREATE TABLE core.ownership_interests (
  interest_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  property_id       uuid NOT NULL REFERENCES core.properties ON DELETE CASCADE,
  owner_id          uuid NOT NULL REFERENCES pii.owners,
  interest_type     text,
  recorded_at       date,
  instrument_ref    text,
  evidence_tier     core.evidence_tier,
  source_record_ids text[] NOT NULL DEFAULT '{}'
);

-- A contact candidate is a HYPOTHESIS about reachability, not an identity.
CREATE TABLE pii.contact_candidates (
  contact_id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id       uuid NOT NULL REFERENCES core.organizations,
  entity_id             uuid NOT NULL,              -- household/person cluster; suppression binds here
  owner_id              uuid REFERENCES pii.owners,
  contact_kind          text NOT NULL,              -- PHONE | EMAIL | MAILING_ADDRESS
  endpoint_encrypted    bytea NOT NULL,
  endpoint_hash         char(64) NOT NULL,          -- survives deletion for suppression matching
  phone_type            text,
  right_party_confidence numeric(4,3) CHECK (right_party_confidence BETWEEN 0 AND 1),
  source_id             text REFERENCES core.data_sources,
  source_record_ids     text[] NOT NULL DEFAULT '{}',
  contact_use_permitted boolean NOT NULL DEFAULT false,
  first_seen_at         timestamptz NOT NULL DEFAULT now(),
  last_verified_at      timestamptz,
  retention_delete_at   timestamptz,
  UNIQUE (organization_id, endpoint_hash, contact_kind)
);
CREATE INDEX ON pii.contact_candidates (entity_id);

CREATE TABLE core.consents (
  consent_id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  entity_id         uuid NOT NULL,
  channel           core.channel NOT NULL,
  endpoint_hash     char(64),
  basis             text NOT NULL,                  -- EXPRESS_WRITTEN | INBOUND_REQUEST | EXCEPTION | ...
  evidence_uri      text,
  scope             text,
  obtained_at       timestamptz NOT NULL,
  expires_at        timestamptz,
  revoked_at        timestamptz
);

-- Suppression outlives contact data. No FK that could cascade it away.
CREATE TABLE core.suppressions (
  suppression_id    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  entity_id         uuid NOT NULL,
  endpoint_hash     char(64),
  scope             text NOT NULL DEFAULT 'ENTITY', -- ENTITY | CHANNEL_ONLY
  channel           core.channel,
  reason            text NOT NULL,
  exact_wording     text,
  received_channel  core.channel,
  applied_at        timestamptz NOT NULL DEFAULT now(),
  propagated_at     timestamptz,
  never_delete      boolean NOT NULL DEFAULT true,
  CONSTRAINT channel_scope_names_channel CHECK (scope <> 'CHANNEL_ONLY' OR channel IS NOT NULL)
);
CREATE INDEX ON core.suppressions (organization_id, entity_id);
CREATE INDEX ON core.suppressions (organization_id, endpoint_hash);

CREATE TABLE core.contact_eligibility_decisions (
  decision_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  market_id         uuid NOT NULL REFERENCES core.markets,
  deal_id           uuid,
  contact_id        uuid REFERENCES pii.contact_candidates,
  entity_id         uuid NOT NULL,
  channel           core.channel NOT NULL,
  status            core.eligibility_status NOT NULL,
  reason_codes      text[] NOT NULL DEFAULT '{}',
  policy_versions   text[] NOT NULL DEFAULT '{}',
  source_fact_ids   text[] NOT NULL DEFAULT '{}',
  evaluated_at      timestamptz NOT NULL DEFAULT now(),
  expires_at        timestamptz NOT NULL,           -- eligibility ALWAYS expires
  signature         text,
  CONSTRAINT eligibility_expires_after_evaluation CHECK (expires_at > evaluated_at)
);
CREATE INDEX ON core.contact_eligibility_decisions (entity_id, channel, expires_at DESC);

-- ============================================================================
-- DEALS, UNDERWRITING, SCORING
-- ============================================================================

CREATE TABLE core.deals (
  deal_id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id       uuid NOT NULL REFERENCES core.organizations,
  market_id             uuid NOT NULL REFERENCES core.markets,
  property_id           uuid NOT NULL REFERENCES core.properties,
  status                core.deal_status NOT NULL DEFAULT 'NEW',
  status_before_hold    core.deal_status,           -- preserved through COMPLIANCE_HOLD / MARKET_SUSPENDED
  policy_pack_version   text,
  market_configuration_sha256 char(64),
  active_workflow_id    text,
  reason_codes          text[] NOT NULL DEFAULT '{}',
  created_at            timestamptz NOT NULL DEFAULT now(),
  updated_at            timestamptz,
  UNIQUE (organization_id, property_id)
);
CREATE INDEX ON core.deals (market_id, status);

CREATE TABLE core.deal_state_transitions (
  transition_id     bigserial PRIMARY KEY,
  deal_id           uuid NOT NULL REFERENCES core.deals,
  from_status       core.deal_status,
  to_status         core.deal_status NOT NULL,
  trigger           text NOT NULL,
  stage             text,
  artifact_sha256   char(64),
  approval_id       uuid,
  reason_codes      text[] NOT NULL DEFAULT '{}',
  actor_identity    text NOT NULL,
  occurred_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON core.deal_state_transitions (deal_id, occurred_at);

CREATE TABLE core.deal_signals (
  signal_row_id     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id           uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  signal_id         text NOT NULL,
  kind              text NOT NULL CHECK (kind IN ('FACT','HYPOTHESIS','UNKNOWN')),
  value             jsonb,
  themes            text[] NOT NULL DEFAULT '{}',
  evidence_tier     core.evidence_tier NOT NULL,
  source_record_ids text[] NOT NULL DEFAULT '{}',
  evidence_quote    text,
  confidence        numeric(4,3),
  alternative_explanation text,
  distress_overlay  boolean NOT NULL DEFAULT false,
  taxonomy_version  text NOT NULL,
  computed_at       timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT hypothesis_requires_confidence_and_alternative
    CHECK (kind <> 'HYPOTHESIS' OR (confidence IS NOT NULL AND alternative_explanation IS NOT NULL))
);

CREATE TABLE core.comp_sets (
  comp_set_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id           uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  stage             text NOT NULL CHECK (stage IN ('PRELIMINARY','FINAL')),
  policy_version    text NOT NULL,
  calculation_version text NOT NULL,
  valuation_low     numeric(14,2),
  valuation_base    numeric(14,2),
  valuation_high    numeric(14,2),
  valuation_conservative numeric(14,2),
  dispersion_cv     numeric(6,4),
  comp_count        integer NOT NULL,
  corroborated_count integer NOT NULL,
  evidence_check_passed boolean NOT NULL,
  confidence        numeric(4,3),
  document          jsonb NOT NULL,                 -- full comp_set.schema.json artifact
  created_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE core.repair_estimates (
  estimate_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id           uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  estimate_kind     text NOT NULL CHECK (estimate_kind IN ('SCREENING_BAND','STRATEGY_SQFT_MULTIPLIER','COMPONENT_SCOPE')),
  condition_profile text NOT NULL,
  total_low         numeric(14,2) NOT NULL,
  total_base        numeric(14,2) NOT NULL,
  total_high        numeric(14,2) NOT NULL,
  evidence_tier     text NOT NULL,
  binding_offer_eligible boolean NOT NULL DEFAULT false,
  initial_offer_eligible boolean NOT NULL DEFAULT false,
  required_inspection_contingency_days integer,
  model_version     text NOT NULL,
  confidence        numeric(4,3),
  document          jsonb NOT NULL,
  created_at        timestamptz NOT NULL DEFAULT now(),
  -- Only a component scope can ever be binding. Written as an allowlist so a
  -- newly added estimate kind arrives non-binding rather than silently binding.
  CONSTRAINT only_component_scope_can_be_binding
    CHECK (estimate_kind = 'COMPONENT_SCOPE' OR binding_offer_eligible = false),
  -- A screening band is triage. It backs no offer at all -- not a binding one
  -- and not a cancellable one made under an inspection contingency.
  CONSTRAINT screening_band_backs_no_offer
    CHECK (estimate_kind <> 'SCREENING_BAND'
           OR (binding_offer_eligible = false AND initial_offer_eligible = false)),
  -- Binding is the stricter bar: thin evidence blocks only a binding offer,
  -- while a data defect blocks both. Binding without initial is a contradiction.
  CONSTRAINT binding_eligibility_implies_initial
    CHECK (binding_offer_eligible = false OR initial_offer_eligible = true),
  -- What makes a per-square-foot estimate safe to offer off is the window in
  -- which it can be corrected, so an initial offer on one records that window.
  CONSTRAINT sqft_initial_offer_records_its_window
    CHECK (estimate_kind <> 'STRATEGY_SQFT_MULTIPLIER'
           OR initial_offer_eligible = false
           OR required_inspection_contingency_days IS NOT NULL)
);

CREATE TABLE core.underwriting_runs (
  underwriting_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id               uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  stage                 text NOT NULL CHECK (stage IN ('PRELIMINARY','FINAL')),
  comp_set_id           uuid REFERENCES core.comp_sets,
  repair_estimate_id    uuid REFERENCES core.repair_estimates,
  controlling_exit      core.exit_path NOT NULL,
  max_contract_price    numeric(14,2) NOT NULL,
  offer_ceiling         numeric(14,2) NOT NULL,
  expected_fee          numeric(14,2),
  downside_survival_ratio numeric(4,3),
  fallback_exit         core.exit_path,
  fallback_credible     boolean,
  gates_passed          boolean NOT NULL,
  calculation_version   text NOT NULL,
  model_version         text,
  document              jsonb NOT NULL,             -- exit_analysis.schema.json artifact
  created_at            timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE core.deal_scores (
  score_id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id           uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  model_version     text NOT NULL,
  gates_passed      boolean NOT NULL,
  first_failed_gate text,
  score             numeric(5,2) CHECK (score BETWEEN 0 AND 100),
  band              text,
  calibrated        boolean NOT NULL DEFAULT false,
  document          jsonb NOT NULL,
  created_at        timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT score_only_when_gates_pass CHECK (gates_passed OR score IS NULL)
);

-- ============================================================================
-- BUYERS AND LIQUIDITY
-- ============================================================================

CREATE TABLE core.buyers (
  buyer_id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  legal_name        text NOT NULL,
  entity_type       text,
  status            core.buyer_status NOT NULL DEFAULT 'UNVERIFIED',
  identity_verified boolean NOT NULL DEFAULT false,
  assignment_posture text,
  performance_score numeric(4,3) CHECK (performance_score BETWEEN 0 AND 1),
  performance_provisional boolean NOT NULL DEFAULT true,
  flags             text[] NOT NULL DEFAULT '{}',
  suspended_at      timestamptz,
  suspension_reason text,
  created_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE pii.buyer_contacts (
  buyer_contact_id  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  buyer_id          uuid NOT NULL REFERENCES core.buyers ON DELETE CASCADE,
  entity_id         uuid NOT NULL,
  name              text NOT NULL,
  role              text,
  signing_authority boolean NOT NULL DEFAULT false,
  endpoint_encrypted bytea,
  endpoint_hash     char(64),
  contact_kind      text
);

CREATE TABLE core.buy_boxes (
  buy_box_id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  buyer_id          uuid NOT NULL REFERENCES core.buyers ON DELETE CASCADE,
  market_id         uuid NOT NULL REFERENCES core.markets,
  captured_at       timestamptz NOT NULL,
  captured_by       uuid REFERENCES core.users,
  capture_method    text NOT NULL,
  expires_at        timestamptz NOT NULL,
  strategy          text NOT NULL,
  purchase_price_min numeric(14,2) NOT NULL,
  purchase_price_max numeric(14,2) NOT NULL,
  property_types    text[] NOT NULL,
  condition_profiles text[] NOT NULL,
  document          jsonb NOT NULL,
  CONSTRAINT price_band_ordered CHECK (purchase_price_min <= purchase_price_max),
  CONSTRAINT buy_box_expires_after_capture CHECK (expires_at > captured_at)
);

CREATE TABLE core.proofs_of_funds (
  proof_id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  buyer_id              uuid NOT NULL REFERENCES core.buyers ON DELETE CASCADE,
  verification_method   text NOT NULL,
  verified_with_issuer  boolean NOT NULL DEFAULT false,
  verified_by           uuid REFERENCES core.users,
  issued_at             date,
  expires_at            date NOT NULL,
  document_uri          text,
  document_sha256       char(64)
);

CREATE TABLE core.buy_box_cells (
  cell_id           text PRIMARY KEY,
  market_id         uuid NOT NULL REFERENCES core.markets,
  submarket         text NOT NULL,
  property_type     text NOT NULL,
  price_band_low    numeric(14,2) NOT NULL,
  price_band_high   numeric(14,2) NOT NULL,
  condition_profile text NOT NULL,
  strategy          text NOT NULL,
  UNIQUE (market_id, submarket, property_type, price_band_low, condition_profile, strategy)
);

CREATE TABLE core.buyer_liquidity (
  liquidity_id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  cell_id               text NOT NULL REFERENCES core.buy_box_cells,
  verified_buyer_count  integer NOT NULL,
  level                 core.liquidity_level NOT NULL,
  sourcing_allowed      boolean NOT NULL,
  contracting_allowed   boolean NOT NULL,
  demand_score          numeric(4,3),
  concentration_percent numeric(5,2),
  computed_at           timestamptz NOT NULL DEFAULT now(),
  expires_at            timestamptz,
  CONSTRAINT dry_cell_blocks_sourcing CHECK (level <> 'DRY' OR sourcing_allowed = false)
);

CREATE TABLE core.buyer_performance_events (
  event_id          bigserial PRIMARY KEY,
  buyer_id          uuid NOT NULL REFERENCES core.buyers ON DELETE CASCADE,
  deal_id           uuid REFERENCES core.deals,
  event_type        text NOT NULL,
  amount_usd        numeric(14,2),
  attributed_to     text,                           -- BUYER | SELLER | TITLE | OPERATOR | EXTERNAL | DISPUTED
  excluded_from_metrics boolean NOT NULL DEFAULT false,
  postmortem_reason_code text,
  occurred_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON core.buyer_performance_events (buyer_id, occurred_at DESC);

-- ============================================================================
-- COMMUNICATIONS, OFFERS, CONTRACTS, TRANSACTIONS
-- ============================================================================

CREATE TABLE core.idempotency_keys (
  idempotency_key   text PRIMARY KEY,
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  action_kind       text NOT NULL,
  first_seen_at     timestamptz NOT NULL DEFAULT now(),
  result_ref        text
);

CREATE TABLE core.outreach_plans (
  plan_id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id               uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  channel               core.channel NOT NULL,
  entity_id             uuid NOT NULL,
  contact_id            uuid REFERENCES pii.contact_candidates,
  eligibility_decision_id uuid NOT NULL REFERENCES core.contact_eligibility_decisions,
  template_id           uuid REFERENCES core.approved_templates,
  template_version      text NOT NULL,
  draft_sha256          char(64) NOT NULL,
  disclosure_block_ids  text[] NOT NULL,
  human_approval_id     uuid,
  idempotency_key       text NOT NULL REFERENCES core.idempotency_keys,
  status                text NOT NULL,
  send_earliest_at      timestamptz NOT NULL,
  send_latest_at        timestamptz NOT NULL,
  sent_at               timestamptz,
  provider_message_id   text,
  block_reason_codes    text[] NOT NULL DEFAULT '{}',
  created_at            timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT disclosures_required CHECK (cardinality(disclosure_block_ids) > 0)
);

CREATE TABLE core.conversations (
  conversation_id   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id           uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  channel           core.channel NOT NULL,
  direction         text NOT NULL,
  occurred_at       timestamptz NOT NULL,
  recording_permitted boolean NOT NULL DEFAULT false,
  recorded          boolean NOT NULL DEFAULT false,
  recording_uri     text,
  transcript_uri    text,
  document          jsonb NOT NULL,
  retention_delete_at timestamptz,
  CONSTRAINT no_recording_without_permission CHECK (NOT recorded OR recording_permitted)
);

CREATE TABLE core.approvals (
  approval_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  action            text NOT NULL,
  artifact_sha256   char(64) NOT NULL,
  scope             jsonb NOT NULL,
  approver_user_id  uuid NOT NULL REFERENCES core.users,
  approver_role     text NOT NULL,
  auth_assurance    text,
  comments          text,
  approved_at       timestamptz NOT NULL DEFAULT now(),
  expires_at        timestamptz NOT NULL,
  revoked_at        timestamptz,
  CONSTRAINT approval_expires_after_grant CHECK (expires_at > approved_at)
);

CREATE TABLE core.offers (
  offer_id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id               uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  version               integer NOT NULL DEFAULT 1,
  supersedes_offer_id   uuid REFERENCES core.offers,
  offer_price           numeric(14,2) NOT NULL,
  max_contract_price    numeric(14,2) NOT NULL,
  earnest_money         numeric(14,2),
  exit_path             core.exit_path NOT NULL,
  template_id           uuid REFERENCES core.approved_templates,
  template_version      text NOT NULL,
  document_uri          text,
  document_sha256       char(64) NOT NULL,
  is_draft              boolean NOT NULL DEFAULT true,
  approval_id           uuid REFERENCES core.approvals,
  status                text NOT NULL,
  created_at            timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT offer_within_envelope CHECK (offer_price <= max_contract_price),
  CONSTRAINT executable_offer_needs_approval CHECK (is_draft OR approval_id IS NOT NULL)
);

CREATE TABLE core.contracts (
  contract_id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id               uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  offer_id              uuid REFERENCES core.offers,
  document_uri          text NOT NULL,
  document_sha256       char(64) NOT NULL,
  template_id           uuid REFERENCES core.approved_templates,
  template_version      text NOT NULL,
  effective_date        date,
  purchase_price        numeric(14,2),
  earnest_money_holder  text NOT NULL,
  assignment_permitted  text NOT NULL CHECK (assignment_permitted IN ('YES','NO','CONDITIONAL','AMBIGUOUS')),
  marketing_permitted   text NOT NULL CHECK (marketing_permitted IN ('YES','NO','CONDITIONAL','AMBIGUOUS')),
  protected_text_matches boolean NOT NULL,
  fully_executed        boolean NOT NULL DEFAULT false,
  status                text NOT NULL,
  created_at            timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE core.disclosure_deliveries (
  delivery_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id           uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  disclosure_id     text NOT NULL,
  block_id          text NOT NULL,
  block_version     text NOT NULL,
  audience          text NOT NULL,
  timing_anchor     text NOT NULL,
  delivered_at      timestamptz NOT NULL,
  delivery_method   text NOT NULL,
  signature_required boolean NOT NULL DEFAULT false,
  acknowledged_at   timestamptz,
  acknowledged_by   text,
  CONSTRAINT signature_required_means_acknowledged
    CHECK (NOT signature_required OR acknowledged_at IS NOT NULL)
);

CREATE TABLE core.deadlines (
  deadline_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id           uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  contract_id       uuid REFERENCES core.contracts,
  name              text NOT NULL,
  due_at            timestamptz NOT NULL,
  owner_role        text NOT NULL,
  derived_from      text NOT NULL,
  hard              boolean NOT NULL DEFAULT false,
  status            text NOT NULL DEFAULT 'SCHEDULED',
  blocks_on_miss    text[] NOT NULL DEFAULT '{}'
);
CREATE INDEX ON core.deadlines (due_at) WHERE status = 'SCHEDULED';

CREATE TABLE core.due_diligence_items (
  item_id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id           uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  category          text NOT NULL,
  description       text NOT NULL,
  severity          text NOT NULL,
  curable           text NOT NULL DEFAULT 'UNKNOWN',
  cure_cost_base    numeric(14,2),
  owner_role        text NOT NULL,
  due_at            timestamptz,
  status            text NOT NULL DEFAULT 'OPEN',
  disclose_to_buyer boolean NOT NULL DEFAULT true,
  citation          text,
  opened_at         timestamptz NOT NULL DEFAULT now(),
  resolved_at       timestamptz
);

CREATE TABLE core.dispositions (
  disposition_id    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id           uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  contract_id       uuid NOT NULL REFERENCES core.contracts,
  interest_marketed text NOT NULL CHECK (interest_marketed IN ('EQUITABLE_CONTRACTUAL_INTEREST','FEE_SIMPLE_OWNED')),
  title_taken       boolean NOT NULL DEFAULT false,
  asking_price      numeric(14,2),
  selected_buyer_id uuid REFERENCES core.buyers,
  backup_buyer_id   uuid REFERENCES core.buyers,
  approval_id       uuid REFERENCES core.approvals,
  status            text NOT NULL,
  document          jsonb NOT NULL,
  created_at        timestamptz NOT NULL DEFAULT now(),
  -- Cannot market as owner without having taken title.
  CONSTRAINT ownership_claim_requires_title
    CHECK (interest_marketed <> 'FEE_SIMPLE_OWNED' OR title_taken)
);

CREATE TABLE core.buyer_offers (
  buyer_offer_id    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  disposition_id    uuid NOT NULL REFERENCES core.dispositions ON DELETE CASCADE,
  buyer_id          uuid NOT NULL REFERENCES core.buyers,
  price             numeric(14,2) NOT NULL,
  deposit_amount    numeric(14,2),
  net_to_operator   numeric(14,2) NOT NULL,
  funding_verified  boolean NOT NULL DEFAULT false,
  exit_preference   text,
  close_date        date,
  certainty_score   numeric(4,3),
  received_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE core.closings (
  closing_id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id               uuid NOT NULL REFERENCES core.deals ON DELETE CASCADE,
  contract_id           uuid NOT NULL REFERENCES core.contracts,
  disposition_id        uuid REFERENCES core.dispositions,
  exit_path             core.exit_path NOT NULL,
  closing_agent         text NOT NULL,
  wire_locked           boolean NOT NULL DEFAULT false,
  wire_lock_reason      text,
  wire_verified_at      timestamptz,
  wire_verified_by      uuid REFERENCES core.users,
  settlement_sha256     char(64),
  settlement_approved_by uuid REFERENCES core.users,
  settlement_approved_at timestamptz,
  unexplained_variance_usd numeric(14,2),
  funded_at             timestamptz,
  recorded_at           timestamptz,
  status                text NOT NULL,
  document              jsonb,
  CONSTRAINT locked_closing_cannot_be_funded CHECK (NOT wire_locked OR funded_at IS NULL)
);

CREATE TABLE core.postmortems (
  postmortem_id     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  deal_id           uuid NOT NULL REFERENCES core.deals,
  outcome           text NOT NULL,
  gross_fee         numeric(14,2),
  net_contribution  numeric(14,2),
  primary_reason_code text NOT NULL,
  party_at_fault    text NOT NULL,
  audit_trail_complete boolean NOT NULL,
  document          jsonb NOT NULL,
  closed_by         uuid REFERENCES core.users,
  created_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE core.source_change_proposals (
  proposal_id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  postmortem_id     uuid REFERENCES core.postmortems,
  target            text NOT NULL,
  target_path       text NOT NULL,
  problem           text NOT NULL,
  proposed_change   text NOT NULL,
  evidence_ids      text[] NOT NULL,
  occurrences       integer,
  status            text NOT NULL DEFAULT 'PROPOSED',
  reviewed_by       uuid REFERENCES core.users,
  reviewed_at       timestamptz,
  created_at        timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT proposal_requires_evidence CHECK (cardinality(evidence_ids) > 0)
);

-- ============================================================================
-- WORKFLOW AND AI
-- ============================================================================

CREATE TABLE core.stage_runs (
  stage_run_id      uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  deal_id           uuid REFERENCES core.deals,
  market_id         uuid REFERENCES core.markets,
  stage             text NOT NULL,
  workflow_run_id   text,
  status            text NOT NULL CHECK (status IN ('completed','needs_human','blocked','failed','quarantined')),
  input_artifact_ids  text[] NOT NULL DEFAULT '{}',
  output_artifact_ids text[] NOT NULL DEFAULT '{}',
  policy_versions   text[] NOT NULL DEFAULT '{}',
  provenance_complete boolean NOT NULL,
  stop_reason_codes text[] NOT NULL DEFAULT '{}',
  started_at        timestamptz NOT NULL DEFAULT now(),
  finished_at       timestamptz
);

CREATE TABLE core.model_calls (
  model_call_id     bigserial PRIMARY KEY,
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  stage_run_id      uuid REFERENCES core.stage_runs,
  model_version     text NOT NULL,
  prompt_version    text,
  input_tokens      integer,
  output_tokens     integer,
  cost_usd          numeric(10,6),
  latency_ms        integer,
  abstained         boolean,
  pii_classes_in_context core.pii_class[] NOT NULL DEFAULT '{}',
  occurred_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE core.tool_calls (
  tool_call_id      bigserial PRIMARY KEY,
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  stage_run_id      uuid REFERENCES core.stage_runs,
  tool_name         text NOT NULL,
  allowlisted       boolean NOT NULL,
  arguments_sha256  char(64),
  refused_reason    text,
  occurred_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE core.artifacts (
  artifact_id       text PRIMARY KEY,
  organization_id   uuid NOT NULL REFERENCES core.organizations,
  deal_id           uuid REFERENCES core.deals,
  stage             text NOT NULL,
  kind              text NOT NULL,
  storage_uri       text,
  content_sha256    char(64) NOT NULL,
  schema_id         text NOT NULL,
  created_at        timestamptz NOT NULL DEFAULT now()
);

-- ============================================================================
-- AUDIT — append-only, hash-chained
-- ============================================================================

CREATE TABLE audit.audit_events (
  audit_id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id       uuid NOT NULL,
  sequence              bigint NOT NULL,
  previous_record_sha256 char(64),
  record_sha256         char(64) NOT NULL,
  category              text NOT NULL,
  action                text NOT NULL,
  outcome               text NOT NULL,
  actor_kind            text NOT NULL,
  actor_identity        text NOT NULL,
  actor_role            text,
  auth_assurance        text,
  resource_type         text,
  resource_id           text,
  market_id             uuid,
  deal_id               uuid,
  purpose               text,
  pii_classes_accessed  core.pii_class[] NOT NULL DEFAULT '{}',
  reason_codes          text[] NOT NULL DEFAULT '{}',
  policy_versions       text[] NOT NULL DEFAULT '{}',
  approval_id           uuid,
  correlation_id        text,
  payload               jsonb,
  occurred_at           timestamptz NOT NULL DEFAULT now(),
  UNIQUE (organization_id, sequence)
);
CREATE INDEX ON audit.audit_events (organization_id, occurred_at DESC);
CREATE INDEX ON audit.audit_events (deal_id, occurred_at DESC);

-- ============================================================================
-- STATE TRANSITION ENFORCEMENT
-- ============================================================================

CREATE TABLE core.allowed_transitions (
  from_status   core.deal_status NOT NULL,
  to_status     core.deal_status NOT NULL,
  direction     text NOT NULL CHECK (direction IN ('FORWARD','BACKWARD','HOLD','TERMINAL')),
  PRIMARY KEY (from_status, to_status)
);

-- Forward path
INSERT INTO core.allowed_transitions (from_status, to_status, direction) VALUES
  ('NEW','SOURCED','FORWARD'),
  ('SOURCED','NORMALIZED','FORWARD'),
  ('NORMALIZED','ENRICHED','FORWARD'),
  ('ENRICHED','SCREENED','FORWARD'),
  ('SCREENED','UNDERWRITTEN_PRELIM','FORWARD'),
  ('UNDERWRITTEN_PRELIM','CONTACT_ELIGIBLE','FORWARD'),
  ('CONTACT_ELIGIBLE','OUTREACH_APPROVED','FORWARD'),
  ('OUTREACH_APPROVED','ENGAGED','FORWARD'),
  ('ENGAGED','VERIFIED','FORWARD'),
  ('VERIFIED','UNDERWRITTEN_FINAL','FORWARD'),
  ('UNDERWRITTEN_FINAL','OFFER_APPROVED','FORWARD'),
  ('OFFER_APPROVED','OFFERED','FORWARD'),
  ('OFFERED','CONTRACTED','FORWARD'),
  ('CONTRACTED','DUE_DILIGENCE','FORWARD'),
  ('DUE_DILIGENCE','DISPOSITION','FORWARD'),
  ('DISPOSITION','CLOSING','FORWARD'),
  ('CLOSING','CLOSED','FORWARD');

-- Documented backward transitions
INSERT INTO core.allowed_transitions (from_status, to_status, direction) VALUES
  ('UNDERWRITTEN_FINAL','VERIFIED','BACKWARD'),
  ('OFFER_APPROVED','UNDERWRITTEN_FINAL','BACKWARD'),
  ('DUE_DILIGENCE','CONTRACTED','BACKWARD'),
  ('DISPOSITION','DUE_DILIGENCE','BACKWARD'),
  ('CLOSING','DISPOSITION','BACKWARD'),
  ('QUARANTINED','SCREENED','BACKWARD');

-- Holds and terminals are reachable from any state; the trigger allows them explicitly.
CREATE OR REPLACE FUNCTION core.validate_deal_transition() RETURNS trigger AS $$
DECLARE
  hold_or_terminal core.deal_status[] := ARRAY[
    'DO_NOT_CONTACT','COMPLIANCE_HOLD','MARKET_SUSPENDED','LEGAL_REVIEW','QUARANTINED','SOURCE_HOLD',
    'REJECTED','NO_AUTHORITY','WITHDRAWN','CANCELLED','TITLE_FAILED','BUYER_FAILED','FUNDING_FAILED','BLOCKED'
  ]::core.deal_status[];
BEGIN
  IF NEW.status = OLD.status THEN
    RETURN NEW;
  END IF;

  -- DO_NOT_CONTACT is absorbing: only a new verified affirmative request exits it,
  -- and that is a privileged operation performed outside the normal deal path.
  IF OLD.status = 'DO_NOT_CONTACT' THEN
    RAISE EXCEPTION 'deal % is DO_NOT_CONTACT; exit requires a verified affirmative re-consent', NEW.deal_id;
  END IF;

  -- Entering a hold or terminal state is always permitted.
  IF NEW.status = ANY(hold_or_terminal) THEN
    RETURN NEW;
  END IF;

  -- Leaving a hold restores the preserved prior state only.
  IF OLD.status = ANY(ARRAY['COMPLIANCE_HOLD','MARKET_SUSPENDED','SOURCE_HOLD','LEGAL_REVIEW']::core.deal_status[]) THEN
    IF NEW.status IS DISTINCT FROM OLD.status_before_hold THEN
      RAISE EXCEPTION 'deal % may only leave % to its preserved state %, not %',
        NEW.deal_id, OLD.status, OLD.status_before_hold, NEW.status;
    END IF;
    RETURN NEW;
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM core.allowed_transitions t
    WHERE t.from_status = OLD.status AND t.to_status = NEW.status
  ) THEN
    RAISE EXCEPTION 'illegal deal transition % -> % for deal %', OLD.status, NEW.status, NEW.deal_id;
  END IF;

  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER deals_validate_transition
  BEFORE UPDATE OF status ON core.deals
  FOR EACH ROW EXECUTE FUNCTION core.validate_deal_transition();

-- Preserve the prior state when entering a hold.
CREATE OR REPLACE FUNCTION core.preserve_status_before_hold() RETURNS trigger AS $$
BEGIN
  IF NEW.status IN ('COMPLIANCE_HOLD','MARKET_SUSPENDED','SOURCE_HOLD','LEGAL_REVIEW')
     AND OLD.status NOT IN ('COMPLIANCE_HOLD','MARKET_SUSPENDED','SOURCE_HOLD','LEGAL_REVIEW') THEN
    NEW.status_before_hold := OLD.status;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER deals_preserve_hold_state
  BEFORE UPDATE OF status ON core.deals
  FOR EACH ROW EXECUTE FUNCTION core.preserve_status_before_hold();

-- Audit is append-only at the database level.
CREATE OR REPLACE FUNCTION audit.reject_mutation() RETURNS trigger AS $$
BEGIN
  RAISE EXCEPTION 'audit.audit_events is append-only';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER audit_events_no_update BEFORE UPDATE ON audit.audit_events
  FOR EACH ROW EXECUTE FUNCTION audit.reject_mutation();
CREATE TRIGGER audit_events_no_delete BEFORE DELETE ON audit.audit_events
  FOR EACH ROW EXECUTE FUNCTION audit.reject_mutation();

COMMIT;
