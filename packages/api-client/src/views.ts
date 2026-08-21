/**
 * View projections over the API's `data` payloads.
 *
 * Why these exist, and what they are not:
 *
 * The transport contract - paths, parameters, the success envelope, the problem
 * document - is *generated* from the service's OpenAPI in `generated/schema.ts`,
 * and no part of it is hand-written. But the read models return composed
 * dictionaries, which OpenAPI types as `unknown`. These interfaces describe the
 * shape the UI reads from that payload.
 *
 * They are presentation projections, not a second source of truth. Every value
 * here originates in the engine, in `_config/`, or in a canonical taxonomy;
 * nothing is computed on this side. To keep them from drifting,
 * `services/application_api/tests/test_ui_contract.py` asserts that every key
 * named below is actually present in the corresponding response.
 */

// --- Vocabulary (mirrors of canonical enumerations, verified by tests) -------

export type CapabilityState =
  | "AVAILABLE"
  | "DEGRADED"
  | "NOT_CONFIGURED"
  | "BLOCKED_BY_POLICY"
  | "NEEDS_HUMAN"
  | "QUARANTINED"
  | "UNSUPPORTED";

export type FactKind = "FACT" | "ESTIMATE" | "HYPOTHESIS" | "UNKNOWN";

export type ChecklistState = "SATISFIED" | "UNRESOLVED" | "BLOCKED" | "NOT_APPLICABLE";

export type StepState = "COMPLETE" | "IN_PROGRESS" | "NOT_STARTED" | "BLOCKED" | "NOT_APPLICABLE";

export type RuntimeMode = "DEMO" | "LOCAL_CONNECTED" | "PRODUCTION";

// --- System -----------------------------------------------------------------

export interface Remediation {
  summary: string;
  steps: string[];
  setup_route: string | null;
  documentation: string | null;
}

export interface CapabilityStatus {
  capability: string;
  state: CapabilityState;
  reason: string;
  required_adapter: string | null;
  configured_connection: string | null;
  permitted_roles: string[];
  available_in_runtime_modes: string[];
  last_tested_at: string | null;
  remediation: Remediation | null;
  reason_codes: string[];
  depends_on: string[];
  operational_consequence: string;
}

export interface CapabilitiesPayload {
  capabilities: CapabilityStatus[];
  resolved_at: string;
}

export interface Principal {
  subject: string;
  display_name: string;
  roles: string[];
  organization_id: string;
  actor_kind: "HUMAN" | "DEVELOPMENT" | "SERVICE";
  authenticated: boolean;
  assurance: string;
  warning: string | null;
}

export interface WorkflowRuntime {
  runtime_id: string;
  runtime_version: string | null;
  connected: boolean;
  supports_durable_operations: boolean;
  supports_signals: boolean;
  supports_event_stream: boolean;
  supports_external_actions: boolean;
  detail: string;
}

export interface SystemStatus {
  runtime_mode: RuntimeMode;
  app_env: string;
  auth_mode: string;
  secret_backend: string;
  deployment_name: string;
  organization_display_name: string | null;
  workspace_root: string;
  principal: Principal;
  workflow_runtime: WorkflowRuntime;
  capability_summary: { usable: string[]; unavailable_count: number; total: number };
  unavailable: CapabilityStatus[];
  resolved_at: string;
}

export interface DoctorFinding {
  severity: "ERROR" | "WARN";
  check: string;
  detail: string;
}

export interface DoctorResult {
  ok: boolean;
  engine_version: string;
  workspace_root: string;
  schema_count: number;
  findings: DoctorFinding[];
  error_count: number;
  warning_count: number;
  exit_code: number;
  ran_at: string;
  duration_ms: number;
}

export interface Versions {
  app: string;
  api: string;
  engine: string;
  calculation_version: string;
  git_commit: string | null;
  git_working_tree_dirty: boolean | null;
  workspace_root: string;
  schema_count: number;
}

// --- Taxonomy ---------------------------------------------------------------

export interface ReasonCode {
  code: string;
  family: string;
  specific: string;
  meaning: string;
  severity: "HARD" | "SOFT" | "HUMAN";
  references: string[];
  source_path: string;
}

export interface ReasonCodeRegistry {
  source_path: string;
  content_sha256: string;
  families: string[];
  count: number;
  codes: ReasonCode[];
}

export interface StatusRegistry {
  forward_path: string[];
  terminal_and_side: string[];
  reason_families: string[];
  canonical_enum_source: string;
  source_path: string;
  content_sha256: string;
  verified_against_database: boolean;
  state_machine_path: string;
  note: string;
}

export interface RoleRegistry {
  source_path: string;
  content_sha256: string;
  roles: { role_id: string; owns: string }[];
  matrix: { action: string; grants: Record<string, "APPROVE" | "EXECUTE" | "READ" | "NONE"> }[];
  separation_of_duties: string[];
  never_held_by_model: string[];
}

// --- Setup ------------------------------------------------------------------

export interface SetupStep {
  step_id: string;
  title: string;
  summary: string;
  state: StepState;
  route: string;
  detail: string;
  blocking_capabilities: string[];
}

export interface SetupChecklist {
  runtime_mode: RuntimeMode;
  app_env: string;
  milestone: string;
  milestones: string[];
  steps: SetupStep[];
  complete_count: number;
  total_count: number;
  note: string;
  warnings: string[];
  evaluated_at: string;
}

// --- Configuration ----------------------------------------------------------

export interface ConfigEntryState {
  config_key: string;
  canonical_path: string;
  title: string;
  summary: string;
  owner_role: string;
  approval_class: string;
  sensitivity: string;
  activation_dependency: boolean;
  schema_path: string | null;
  help_source_path: string | null;
  studio_section: string | null;
  editable: boolean;
  exists: boolean;
  version: string | null;
  status: string | null;
  content_sha256: string | null;
  parse_error: string | null;
  content?: Record<string, unknown> | null;
}

export interface ConfigCatalog {
  entries: ConfigEntryState[];
  note: string;
}

export interface DraftLock {
  owner: string;
  acquired_at: string;
  expires_at: string;
  expired: boolean;
}

export interface Draft {
  draft_id: string;
  config_key: string;
  canonical_path: string;
  base_version: string | null;
  base_sha256: string | null;
  proposed_version: string | null;
  proposed_sha256: string | null;
  owner: string;
  created_at: string;
  updated_at: string;
  state: "DRAFT" | "IN_REVIEW" | "WITHDRAWN" | "PROMOTED" | "ARCHIVED";
  revision_id: string;
  etag: string;
  lock: DraftLock | null;
  approval_refs: string[];
  validation: DraftValidation | null;
  notes: string;
  canonical: false;
  canonical_note: string;
  content?: Record<string, unknown>;
}

export interface DraftValidation {
  valid: boolean;
  schema_errors: { path: string; message: string; validator: string; schema_path: string }[];
  semantic_errors: { path: string; message: string; reason_code: string | null }[];
  warnings: string[];
  schema_path: string | null;
  engine_version: string;
  validated_at: string;
  doctor: DoctorResult | null;
}

export interface DiffEntry {
  path: string;
  operation: "added" | "removed" | "changed";
  old: unknown;
  new: unknown;
  impact: "ACTIVATION_INVALIDATING" | "POLICY" | "INFORMATIONAL";
}

export interface ConfigDiff {
  config_key: string;
  canonical_path: string;
  base_sha256: string | null;
  proposed_sha256: string;
  changed: boolean;
  change_count: number;
  entries: DiffEntry[];
  impact: {
    invalidates_market_activation: boolean;
    approval_class: string;
    owner_role: string;
    requires_reactivation: boolean;
    note: string;
  };
}

// --- Market -----------------------------------------------------------------

export interface GateResult {
  passed: boolean;
  reason_codes: string[];
  detail: string[];
  configuration_hash: string | null;
  checked_at: string;
  reason_code_details: ReasonCode[];
  unknown_reason_codes: string[];
}

export interface ChecklistItem {
  item_id: string;
  group: string;
  label: string;
  state: ChecklistState;
  owner_role: string;
  detail: string;
  evidence_path: string | null;
  evidence_pointer: string | null;
  reason_codes: string[];
}

export interface MarketReadiness {
  market: {
    market_id: string | null;
    state_code: string | null;
    metro_name: string | null;
    status: string | null;
    configuration_version: string | null;
    configuration_sha256: string | null;
    canonical_path: string;
    timezone: string | null;
    primary_exit: string | null;
    acquisition_lane: string | null;
  };
  gate: GateResult;
  checklist: {
    groups: string[];
    items: ChecklistItem[];
    satisfied_count: number;
    total_count: number;
    blocker_count: number;
  };
  activation: {
    state: string;
    capability: string;
    note: string;
    required_approvals: { role: string; state: string }[];
  };
  evaluated_at: string;
}

// --- Sources ----------------------------------------------------------------

export interface Freshness {
  fresh: boolean;
  missing: boolean;
  blocked: boolean;
  review_by: string | null;
  days_remaining: number | null;
}

export interface PurposeDecision {
  purpose: string;
  passed: boolean;
  reason_codes: string[];
  detail: string[];
}

export interface SourceRow {
  source_id: string;
  source_site: string | null;
  method: string | null;
  risk_tier: string | null;
  operational_status: "APPROVED" | "BLOCKED" | "DISABLED" | "UNRESOLVED" | "PROHIBITED";
  enabled: boolean;
  approved_purposes: string[];
  prohibited_uses: string[];
  terms_review: Freshness;
  approved_by: string | null;
  connector_owner: string | null;
  actor: {
    actor_id: string | null;
    canonical_name: string | null;
    promotion_status: string | null;
    production_enabled: boolean;
    adapter: string | null;
  };
  fallback_source_id: string | null;
  contact_outreach_use_allowed: boolean;
  display_rights: string | null;
  raw_retention_days: number | null;
  gate: PurposeDecision[];
  blocking_reason_codes: string[];
  /** Null means unknown because canonical state is unreachable - never zero. */
  last_run_at: string | null;
  last_verified_snapshot_at: string | null;
  current_spend_usd: string | null;
  quarantine_count: number | null;
  operational_data_available: boolean;
}

export interface SourceList {
  sources: SourceRow[];
  counts: {
    total: number;
    enabled: number;
    blocked: number;
    unresolved: number;
    prohibited: number;
  };
  runtime_policy: Record<string, unknown>;
  evaluated_at: string;
}

export interface SourceDetail {
  source: Record<string, unknown>;
  operational_status: SourceRow["operational_status"];
  actor: Record<string, unknown>;
  tasks: { template_id: string; path: string; actor_id?: string; immutable?: boolean; content?: unknown; parse_error?: string }[];
  gate: {
    by_purpose: PurposeDecision[];
    contact_use: { passed: boolean; reason_codes: string[]; detail: string[] };
    public_display: { passed: boolean; reason_codes: string[]; detail: string[] };
    reason_code_details: ReasonCode[];
  };
  terms_review: Freshness;
  runtime_policy: Record<string, unknown>;
  promotion_requirements: string[];
  operational_data_available: boolean;
  operational_data_note: string;
  evaluated_at: string;
}

// --- Connections ------------------------------------------------------------

export interface SecretMetadata {
  ref_id: string;
  connector: string;
  key: string;
  state: "NOT_SET" | "CONFIGURED" | "INVALID" | "EXPIRING" | "REVOKED";
  backend: string;
  env_var: string | null;
  last_validated_at: string | null;
  last_rotated_at: string | null;
  created_by: string | null;
  writable_from_ui: boolean;
  restart_required_after_change: boolean;
  note: string | null;
}

export interface Connector {
  connector_id: string;
  display_name: string;
  purpose: string;
  state: "NOT_CONFIGURED" | "CONFIGURED_UNTESTED" | "HEALTHY" | "DEGRADED" | "BLOCKED";
  capabilities: string[];
  documentation: string;
  testable: boolean;
  non_secret_settings: Record<string, unknown>;
  notes: string;
  secrets: SecretMetadata[];
  last_test: Record<string, unknown> | null;
}

export interface ConnectionList {
  connectors: Connector[];
  note: string;
}

// --- Demo fixtures ----------------------------------------------------------

export interface SourceAssertion {
  source_id: string;
  label: string;
  observed_at: string;
  listing_status: string;
  price: string | null;
  currency: string;
  url_ref: string;
}

export interface RangeValue {
  fact_kind: "ESTIMATE";
  low: string;
  base: string;
  high: string;
  confidence: string;
  basis: string;
}

export interface UnknownValue {
  fact_kind: "UNKNOWN";
  value: null;
  reason: string;
}

export interface LeadRow {
  property_id: string;
  address: string;
  deal_id: string;
  deal_status: string;
  stage: string;
  property_type: string;
  sources: SourceAssertion[];
  conflict: { present: boolean; fields: string[]; reason_code: string | null; detail: string | null };
  signals: {
    facts: { value: string; fact_kind: "FACT"; evidence_tier: string; source_ref: string }[];
    hypotheses: { value: string; fact_kind: "HYPOTHESIS"; basis: string; usable_as_input: false }[];
  };
  arv: RangeValue | UnknownValue;
  repairs: RangeValue | UnknownValue;
  offer: { state: string; reason_code: string | null; detail: string | null };
  buyer_liquidity: { cell: string | null; level: string; verified_buyers: number | null };
  contact_eligibility: {
    state: string;
    expires_at: string | null;
    absorbing?: boolean;
    detail?: string;
  };
  gates: { passed: boolean; reason_codes: string[] };
  /** Null when a hard gate failed. Absent is not zero. */
  score: { value: number; band: string; model_version: string } | null;
  score_absent_reason: string | null;
  estimated_human_minutes: number;
  visible_while_blocked?: boolean;
}

export interface LeadInbox {
  synthetic: boolean;
  watermark: string;
  market: { market_id: string; state_code: string; metro_name: string; status: string };
  rows: LeadRow[];
  total: number;
  as_of: string;
  denominators: Record<string, number>;
  note: string;
}
