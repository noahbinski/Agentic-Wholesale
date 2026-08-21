/**
 * Presentation metadata for configuration fields.
 *
 * What belongs here: a label, a short description, a group, whether the field is
 * basic or advanced, its mutation class, its owner role, and a pointer to the
 * canonical documentation.
 *
 * What must never appear here: a default value, a numeric constraint, an enum, a
 * formula, or reason-code behaviour. All of those already exist in the canonical
 * schema or the canonical file, and a copy of them here would be a second source
 * of truth that drifts.
 *
 * `services/application_api/tests/test_config_ui_metadata.py` asserts that every
 * `json_pointer` below resolves against the file it names, so a renamed
 * canonical key fails a test rather than silently producing an empty form field.
 */

export type MutationClass =
  | "A_READ_ONLY"
  | "B_VERSIONED_DRAFT"
  | "C_STRUCTURED_PROPOSAL"
  | "D_HUMAN_ONLY"
  | "E_NEVER_AVAILABLE";

export type FieldMode = "BASIC" | "ADVANCED";

export interface FieldMetadata {
  /** Registered configuration key from the API's catalog. */
  canonical_path: string;
  /** RFC 6901 pointer into that file's parsed content. */
  json_pointer: string;
  label: string;
  short_description: string;
  /** Canonical documentation that explains the field, never a copy of it. */
  long_help_source_path: string;
  input_type: "text" | "number" | "select" | "multiselect" | "boolean" | "date" | "list" | "money";
  unit?: string;
  group: string;
  mode: FieldMode;
  mutation_class: MutationClass;
  required_role: string;
  approval_impact: string;
  affected_stages: string[];
  sensitive?: boolean;
}

/**
 * Fields that are displayed with their source and rationale but never offered as
 * an ordinary toggle. Rendering a switch for any of these would imply the
 * protection is negotiable.
 */
export const PROTECTED_DISPLAY_ONLY: { label: string; source_path: string; rationale: string }[] = [
  {
    label: "Never-granted tool capabilities",
    source_path: "orchestration/tool_allowlist.yaml",
    rationale: "A tool the orchestrator may never hold is not a setting.",
  },
  {
    label: "Tier D source prohibition",
    source_path: "_config/apify/source_risk_profiles.yaml",
    rationale: "An unidentified source cannot be risk-accepted into production.",
  },
  {
    label: "Unresolved Actor prohibition",
    source_path: "_config/apify/actors.yaml",
    rationale: "Identity and schema must be established before any production use.",
  },
  {
    label: "Whole-batch quarantine on contract failure",
    source_path: "shared/runbooks/apify_schema_drift.md",
    rationale: "Partial acceptance of a drifted batch silently corrupts downstream facts.",
  },
  {
    label: "No source access-control bypass",
    source_path: "_config/data_sources/registry.yaml",
    rationale: "The concept does not appear in the interface at all.",
  },
  {
    label: "Absent is not permission",
    source_path: "_config/README.md",
    rationale: "A missing policy value blocks; it never means unrestricted.",
  },
  {
    label: "No model value as a calculation input",
    source_path: "shared/prompts/agent_system_contract.md",
    rationale: "Deterministic calculations take deterministic inputs only.",
  },
  {
    label: "Protected-feature prohibition",
    source_path: "_config/signals/prohibited_features.md",
    rationale: "Protected characteristics and their proxies are not selectable.",
  },
  {
    label: "Audit append-only behaviour",
    source_path: "data_model/schema.sql",
    rationale: "The database rejects an update or delete; the UI does not offer one.",
  },
  {
    label: "DO_NOT_CONTACT is absorbing",
    source_path: "shared/taxonomies/deal_state_machine.md",
    rationale: "It exits only on verified affirmative re-consent, never a deal action.",
  },
  {
    label: "Approval binds to a hash",
    source_path: "orchestration/approvals.md",
    rationale: "An approval of different bytes is not an approval.",
  },
  {
    label: "No model approval",
    source_path: "shared/taxonomies/roles_and_permissions.md",
    rationale: "The orchestrator holds no standing role and no approval authority.",
  },
  {
    label: "No wire or bank detail storage",
    source_path: "_config/security/wire_and_settlement_controls.md",
    rationale: "The platform does not store them, so it cannot display them.",
  },
  {
    label: "No automated proof-of-funds generation",
    source_path: "_config/buyers/qualification.md",
    rationale: "Funding evidence is verified with an issuer, never produced.",
  },
  {
    label: "No unverified buyer counted toward depth",
    source_path: "_config/scoring/buyer_liquidity_model.yaml",
    rationale: "Verification is computed from its elements, not trusted as a flag.",
  },
  {
    label: "No arbitrary source or HTTP execution",
    source_path: "orchestration/tool_allowlist.yaml",
    rationale: "Run inputs are materialised from approved templates, never from a form.",
  },
];

/**
 * Target market fields, grouped as the Strategy Studio presents them.
 *
 * Constraints and enums for these come from
 * `_config/market/target_market.schema.json`, fetched at runtime.
 */
export const TARGET_MARKET_FIELDS: FieldMetadata[] = [
  {
    canonical_path: "market.target_market",
    json_pointer: "/market/state_code",
    label: "State",
    short_description: "The single state this market operates in.",
    long_help_source_path: "_config/market/README.md",
    input_type: "text",
    group: "Market scope",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "PRINCIPAL_OPERATOR",
    approval_impact: "Invalidates the market activation hash.",
    affected_stages: ["00_market_activation", "01_source_ingestion"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/market/metro_name",
    label: "Metro",
    short_description: "The metropolitan area, for labelling and submarket definition.",
    long_help_source_path: "_config/market/README.md",
    input_type: "text",
    group: "Market scope",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "PRINCIPAL_OPERATOR",
    approval_impact: "Invalidates the market activation hash.",
    affected_stages: ["00_market_activation"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/market/counties",
    label: "Counties",
    short_description: "Counties inside the approved footprint. An empty footprint includes nothing.",
    long_help_source_path: "_config/market/README.md",
    input_type: "list",
    group: "Market scope",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "PRINCIPAL_OPERATOR",
    approval_impact: "Invalidates the market activation hash.",
    affected_stages: ["00_market_activation", "02_normalize_and_resolve"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/market/excluded_areas",
    label: "Excluded areas",
    short_description: "Evaluated before inclusions: an excluded area inside an included county stays excluded.",
    long_help_source_path: "_config/market/README.md",
    input_type: "list",
    group: "Market scope",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "PRINCIPAL_OPERATOR",
    approval_impact: "Invalidates the market activation hash.",
    affected_stages: ["00_market_activation"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/asset_scope/allowed_property_types",
    label: "Allowed property types",
    short_description: "An empty allow-list excludes every property type.",
    long_help_source_path: "shared/taxonomies/property_types.yaml",
    input_type: "multiselect",
    group: "Asset scope",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "ACQUISITIONS_LEAD",
    approval_impact: "Changes which properties enter the funnel.",
    affected_stages: ["02_normalize_and_resolve", "05_preliminary_underwriting"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/strategy/primary_exit",
    label: "Primary exit",
    short_description: "Must be confirmed in writing by the closing partner before activation.",
    long_help_source_path: "_config/underwriting/exit_models.md",
    input_type: "select",
    group: "Operating strategy",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "PRINCIPAL_OPERATOR",
    approval_impact: "Invalidates activation and requires title-partner confirmation.",
    affected_stages: ["00_market_activation", "11_final_underwriting_offer_strategy"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/strategy/fallback_exit",
    label: "Fallback exit",
    short_description: "A second exit that must clear the minimum on its own.",
    long_help_source_path: "_config/underwriting/exit_models.md",
    input_type: "select",
    group: "Operating strategy",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "PRINCIPAL_OPERATOR",
    approval_impact: "Changes the economics gate.",
    affected_stages: ["11_final_underwriting_offer_strategy"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/underwriting/market_regime",
    label: "Market regime",
    short_description:
      "Selects the discount factor and comp recency window. Null blocks the offer rule rather than defaulting.",
    long_help_source_path: "_config/underwriting/offer_model.md",
    input_type: "select",
    group: "Underwriting",
    mode: "ADVANCED",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "ACQUISITIONS_LEAD",
    approval_impact: "Changes every offer this market produces.",
    affected_stages: ["05_preliminary_underwriting", "11_final_underwriting_offer_strategy"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/underwriting/market_regime_evidence",
    label: "Market regime evidence",
    short_description: "What supports the regime selection, and who approved it.",
    long_help_source_path: "_config/underwriting/offer_model.md",
    input_type: "text",
    group: "Underwriting",
    mode: "ADVANCED",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "ACQUISITIONS_LEAD",
    approval_impact: "Evidence for a change that alters pricing.",
    affected_stages: ["05_preliminary_underwriting"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/buyer_liquidity/verified_buyers_required_before_activation",
    label: "Verified buyers required before activation",
    short_description: "Depth is computed from verified buyer records, never asserted.",
    long_help_source_path: "_config/buyers/qualification.md",
    input_type: "number",
    group: "Buyer liquidity",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "DISPOSITION_LEAD",
    approval_impact: "Gates market activation.",
    affected_stages: ["00_market_activation", "15_buyer_matching"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/buyer_liquidity/proof_of_funds_max_age_days",
    label: "Proof-of-funds maximum age",
    short_description: "Undated funding evidence is not current funding evidence.",
    long_help_source_path: "_config/buyers/qualification.md",
    input_type: "number",
    unit: "days",
    group: "Buyer liquidity",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "DISPOSITION_LEAD",
    approval_impact: "Changes which buyers count toward depth.",
    affected_stages: ["15_buyer_matching", "16_disposition_offer_collection"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/pilot/maximum_total_pilot_cost",
    label: "Maximum total pilot cost",
    short_description: "An uncapped pilot is an unbounded charge.",
    long_help_source_path: "_config/risk_appetite.md",
    input_type: "money",
    unit: "USD",
    group: "Pilot",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "PRINCIPAL_OPERATOR",
    approval_impact: "Caps total spend for the pilot.",
    affected_stages: ["01_source_ingestion"],
  },
  {
    canonical_path: "market.target_market",
    json_pointer: "/pilot/kill_criteria",
    label: "Kill criteria",
    short_description: "Conditions that stop the pilot regardless of other progress.",
    long_help_source_path: "_config/risk_appetite.md",
    input_type: "list",
    group: "Pilot",
    mode: "BASIC",
    mutation_class: "B_VERSIONED_DRAFT",
    required_role: "PRINCIPAL_OPERATOR",
    approval_impact: "Defines when the pilot must stop.",
    affected_stages: ["18_reconciliation_postmortem"],
  },
];

export const FIELD_REGISTRY: FieldMetadata[] = [...TARGET_MARKET_FIELDS];

export function fieldsForSection(section: string, mode?: FieldMode): FieldMetadata[] {
  return FIELD_REGISTRY.filter(
    (field) => field.group.toLowerCase().includes(section.toLowerCase()) && (!mode || field.mode === mode),
  );
}

export function groupsFor(canonicalPath: string): string[] {
  const seen = new Set<string>();
  for (const field of FIELD_REGISTRY) {
    if (field.canonical_path === canonicalPath) seen.add(field.group);
  }
  return [...seen];
}
