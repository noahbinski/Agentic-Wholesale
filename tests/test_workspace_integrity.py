"""Workspace-level integrity.

These assertions protect the invariants the whole architecture rests on. A
failure here means the control plane is internally inconsistent, which is worse
than a failing calculation: the documents and the code disagree about the rules.
"""
from __future__ import annotations

from pathlib import Path
import re

import pytest

from engine import config
from engine.errors import FAMILIES, is_valid_reason_code
from engine.policy import tool_allowlist
from engine.validation import schema_validator


# --- Configuration ----------------------------------------------------------

REQUIRED_CONFIGS = [
    "_config/market/target_market.yaml",
    "_config/market/selection_criteria.yaml",
    "_config/apify/actors.yaml",
    "_config/apify/runtime_policy.yaml",
    "_config/apify/source_risk_profiles.yaml",
    "_config/data_sources/registry.yaml",
    "_config/underwriting/comp_policy.yaml",
    "_config/underwriting/repair_model.yaml",
    "_config/underwriting/exit_models.yaml",
    "_config/underwriting/transaction_costs.yaml",
    "_config/scoring/deal_score_model.yaml",
    "_config/scoring/buyer_liquidity_model.yaml",
    "_config/signals/signal_taxonomy.yaml",
    "_config/buyers/buy_box_spec.yaml",
    "_config/buyers/performance_scoring.yaml",
    "_config/contracts/field_map.yaml",
    "_config/contracts/disclosure_matrix.yaml",
    "shared/taxonomies/property_types.yaml",
    "shared/taxonomies/listing_status_map.yaml",
    "orchestration/tool_allowlist.yaml",
]


@pytest.mark.parametrize("relative", REQUIRED_CONFIGS)
def test_every_config_parses(relative):
    data = config.load_yaml(relative)
    assert isinstance(data, dict) and data


@pytest.mark.parametrize("relative", REQUIRED_CONFIGS)
def test_every_config_is_versioned(relative):
    """An unversioned config cannot be recorded in an artifact's version list."""
    assert config.load_yaml(relative).get("version"), f"{relative} has no version"


# --- The unactivated defaults must stay unactivated -------------------------

def test_shipped_market_is_not_activated():
    assert config.target_market()["status"] != "APPROVED"


def test_no_source_is_enabled_by_default():
    for entry in config.source_registry()["sources"]:
        assert entry["enabled"] is False, f"{entry['source_id']} ships enabled"


def test_unresolved_actor_is_blocked():
    actors = {a["actor_id"]: a for a in config.actors()["actors"]}
    unknown = actors["oK6j2USS803j7db5K"]
    assert unknown["canonical_name"] == "UNRESOLVED"
    assert unknown["production_enabled"] is False
    assert unknown["risk_tier"] == "D"
    assert unknown.get("hard_block")


def test_no_actor_is_production_enabled_before_promotion():
    for actor in config.actors()["actors"]:
        assert actor["production_enabled"] is False


def test_zillow_is_flagged_high_terms_risk():
    """Terms risk is recorded on the source, not left to operator memory."""
    entry = next(s for s in config.source_registry()["sources"] if "zillow" in s["source_id"])
    assert "HIGH_TERMS_RISK" in entry["authorization_or_risk_basis"]
    assert entry["contact_outreach_use_allowed"] is False
    assert entry["display_rights"] == "none"


def test_no_source_permits_contact_use_by_default():
    for entry in config.source_registry()["sources"]:
        assert entry["contact_outreach_use_allowed"] is False


def test_every_source_declares_a_retention_limit():
    for entry in config.source_registry()["sources"]:
        assert entry.get("raw_retention_days") is not None


# --- Tool allowlist ---------------------------------------------------------

def test_no_stage_grants_a_never_granted_tool():
    assert tool_allowlist.assert_no_prohibited_grants() == ()


def test_every_granted_tool_is_declared():
    assert tool_allowlist.assert_tools_declared() == ()


def test_sending_and_signing_are_never_granted():
    never = tool_allowlist.never_granted()
    for tool in ("send_message", "send_email", "send_sms", "place_call", "sign_document",
                 "execute_esign", "amend_contract", "approve_settlement",
                 "generate_wire_instructions", "initiate_payment", "activate_market",
                 "write_deal_state", "read_secret", "arbitrary_actor_run", "shell_execute"):
        assert tool in never, f"{tool} must never be grantable"


def test_only_stage_01_can_start_a_source_run():
    for stage in config.tool_allowlist()["stages"]:
        granted = tool_allowlist.stage_tools(stage)
        if stage != "01_source_ingestion":
            assert "apify_start_approved_run" not in granted, f"{stage} can start runs"


def test_every_stage_has_an_allowlist_entry():
    stages_dir = config.workspace_root() / "stages"
    on_disk = sorted(p.name for p in stages_dir.iterdir() if p.is_dir())
    declared = set(config.tool_allowlist()["stages"])
    assert set(on_disk) == declared


# --- Schemas ----------------------------------------------------------------

def test_every_schema_is_a_valid_json_schema():
    assert schema_validator.validate_all_schemas() == []


def test_schemas_close_their_shape():
    """A schema that omits additionalProperties silently accepts anything."""
    assert schema_validator.assert_no_additional_properties() == []


def test_expected_schemas_are_present():
    names = set(schema_validator.list_schemas())
    for required in (
        "field_provenance.schema.json", "canonical_property.schema.json",
        "comp_set.schema.json", "repair_estimate.schema.json", "exit_analysis.schema.json",
        "deal_score.schema.json", "compliance_decision.schema.json", "outreach_plan.schema.json",
        "offer_packet.schema.json", "executed_contract_manifest.schema.json",
        "due_diligence.schema.json", "disposition.schema.json",
        "settlement_reconciliation.schema.json", "postmortem.schema.json",
        "event_envelope.schema.json", "audit_event.schema.json",
    ):
        assert required in names, f"{required} is missing"


# --- Reason codes -----------------------------------------------------------

REASON_CODE_DOC = "shared/taxonomies/reason_codes.md"
CODE_PATTERN = re.compile(r"`([A-Z_]+\.[A-Z_]+)`")


def documented_codes() -> set[str]:
    """Codes listed in the taxonomy, excluding the `FAMILY.SPECIFIC` placeholder."""
    text = (config.workspace_root() / REASON_CODE_DOC).read_text(encoding="utf-8")
    return {c for c in CODE_PATTERN.findall(text) if c != "FAMILY.SPECIFIC"}


def test_documented_families_match_the_engine():
    documented = {c.split(".", 1)[0] for c in documented_codes()}
    assert documented == set(FAMILIES)


def test_every_engine_reason_code_is_documented():
    """A code the engine can emit but the taxonomy does not list is unexplainable."""
    from engine.errors import R

    emitted = {
        value for name, value in vars(R).items()
        if not name.startswith("_") and isinstance(value, str)
    }
    missing = sorted(emitted - documented_codes())
    assert not missing, f"undocumented reason codes: {missing}"


def test_every_engine_reason_code_is_well_formed():
    from engine.errors import R

    for name, value in vars(R).items():
        if name.startswith("_") or not isinstance(value, str):
            continue
        assert is_valid_reason_code(value), f"{name} = {value!r} is malformed"


# --- Stage contracts --------------------------------------------------------

REQUIRED_STAGE_SECTIONS = [
    "## Objective",
    "## Inputs",
    "## Outputs",
    "## Verify",
    "## Stop Conditions",
    "## Human Gate",
    "## Allowed Tools",
    "## Prohibited Actions",
]


def stage_dirs() -> list[Path]:
    return sorted(p for p in (config.workspace_root() / "stages").iterdir() if p.is_dir())


@pytest.mark.parametrize("stage", [p.name for p in sorted((Path(__file__).resolve().parents[1] / "stages").iterdir()) if p.is_dir()])
def test_stage_contract_has_required_sections(stage):
    text = (config.workspace_root() / "stages" / stage / "CONTEXT.md").read_text(encoding="utf-8")
    missing = [s for s in REQUIRED_STAGE_SECTIONS if s not in text]
    assert not missing, f"{stage} is missing {missing}"


def test_stage_numbering_is_contiguous():
    numbers = sorted(int(p.name.split("_", 1)[0]) for p in stage_dirs())
    assert numbers == list(range(len(numbers)))


# --- Cross-file consistency -------------------------------------------------

def test_prohibited_structures_are_not_enabled_anywhere():
    """Creative-finance lanes are separate certifications, not toggles."""
    prohibited = set(config.exit_models()["global_rules"]["prohibited_structures"])
    assert {"SUBJECT_TO", "WRAPAROUND", "SELLER_FINANCE_SERVICING", "NOVATION"} <= prohibited
    market_exits = {config.target_market()["strategy"]["primary_exit"]}
    assert not (market_exits & prohibited)


def test_assignment_fee_is_configured_as_a_residual():
    assert config.exit_models()["global_rules"]["assignment_fee_is_residual"] is True


def test_sold_records_are_candidate_only():
    assert config.comp_policy()["corroboration"]["scraped_sold_is_candidate_only"] is True
    assert config.listing_status_map()["sold_status_rules"]["portal_sold_is_candidate_only"] is True


def test_same_upstream_sources_do_not_corroborate():
    assert config.comp_policy()["corroboration"]["same_upstream_sources_do_not_corroborate"] is True


def test_learned_scoring_is_disabled_until_calibration():
    calibration = config.deal_score_model()["calibration"]
    assert calibration["learned_model_enabled"] is False
    assert calibration["minimum_closed_deals_before_calibration"] >= 20


def test_dry_cells_block_acquisition():
    heat = config.buyer_liquidity_model()["heat_map"]
    assert "BLOCK" in heat["dry_cell_behavior"]


def test_screening_bands_cannot_support_a_binding_offer():
    assert config.repair_model()["screening_bands"]["binding_offer_allowed"] is False


def test_the_ddl_admits_every_estimate_kind_the_engine_emits():
    """The engine, the artifact schema, and the DDL must name the same kinds.

    A kind the engine emits but the table rejects cannot be persisted, and the
    failure presents as a missing row rather than a rejected write.
    """
    from engine.underwriting.repair import (
        ScopeItem, estimate_repair, screening_band, strategy_offer_estimate,
    )

    model = dict(config.repair_model())
    model["local_cost_index"] = {"value": 1.0, "source": "local bids", "approved_by": "ops"}
    emitted = {
        screening_band("p", "MODERATE", 1500, model=model).estimate_kind,
        strategy_offer_estimate("p", "MODERATE", 1500, model=model).estimate_kind,
        estimate_repair("p", "MODERATE", [ScopeItem("ROOF_REPLACE", 18, "INSPECTION_REPORT")],
                        model=model).estimate_kind,
    }
    assert emitted == {"SCREENING_BAND", "STRATEGY_SQFT_MULTIPLIER", "COMPONENT_SCOPE"}

    declared = set(config.load_json("shared/schemas/repair_estimate.schema.json")
                   ["properties"]["estimate_kind"]["enum"])
    assert emitted == declared, "the artifact schema and the engine disagree on estimate kinds"

    ddl = (config.workspace_root() / "data_model" / "schema.sql").read_text(encoding="utf-8")
    match = re.search(r"estimate_kind\s+text NOT NULL CHECK \(estimate_kind IN \(([^)]*)\)\)", ddl)
    assert match, "core.repair_estimates has no estimate_kind CHECK"
    assert {v.strip().strip("'") for v in match.group(1).split(",")} == declared


def test_only_a_component_scope_may_be_binding_in_the_ddl():
    """Neither per-sqft kind may carry binding_offer_eligible into the table.

    Written as an allowlist in the DDL so a future estimate kind arrives
    non-binding rather than binding by omission.
    """
    ddl = (config.workspace_root() / "data_model" / "schema.sql").read_text(encoding="utf-8")
    assert "CONSTRAINT only_component_scope_can_be_binding" in ddl
    assert ("CHECK (estimate_kind = 'COMPONENT_SCOPE' OR binding_offer_eligible = false)") in ddl
    assert "screening_band_never_binding" not in ddl, "the superseded constraint name is still present"


def test_the_ddl_projects_both_offer_eligibility_flags():
    """`binding_offer_eligible` alone cannot express "a screening band backs no
    offer at all", which is the half of the policy the inspection window rests on.
    """
    ddl = (config.workspace_root() / "data_model" / "schema.sql").read_text(encoding="utf-8")
    assert "initial_offer_eligible boolean NOT NULL DEFAULT false" in ddl
    assert "required_inspection_contingency_days integer" in ddl
    for constraint in (
        "screening_band_backs_no_offer",
        "binding_eligibility_implies_initial",
        "sqft_initial_offer_records_its_window",
    ):
        assert f"CONSTRAINT {constraint}" in ddl, f"{constraint} is missing from the DDL"


def test_every_estimate_the_engine_produces_satisfies_the_ddl_constraints():
    """A constraint is only worth writing if real output obeys it.

    This walks the estimate space rather than trusting three happy paths: both
    cost books, every condition profile, and scopes that are clean, unpriceable,
    evidence-free, structural, implausible, and empty.
    """
    from itertools import product

    from engine.underwriting.repair import (
        ScopeItem, estimate_repair, screening_band, strategy_offer_estimate,
    )

    shipped = config.repair_model()
    calibrated = dict(shipped)
    calibrated["local_cost_index"] = {"value": 1.0, "source": "local bids", "approved_by": "ops"}

    scopes = {
        "clean": [ScopeItem("ROOF_REPLACE", 18, "INSPECTION_REPORT")],
        "uncatalogued": [ScopeItem("NOT_A_COMPONENT", 1, "NO_EVIDENCE")],
        "no_evidence": [ScopeItem("KITCHEN_FULL", 1, "NO_EVIDENCE")],
        "structural": [ScopeItem("FOUNDATION_REPAIR", 1, "INSPECTION_REPORT")],
        "implausible": [ScopeItem("ROOF_REPLACE", 5_000, "CONTRACTOR_WRITTEN_BID")],
        "empty": [],
    }
    profiles = ("COSMETIC", "MODERATE", "HEAVY", "GUT", "STRUCTURAL", "UNKNOWN")

    estimates = []
    for model, profile in product((shipped, calibrated), profiles):
        for scope in scopes.values():
            estimates.append(estimate_repair("p", profile, scope, arv=300_000, model=model))
        for sqft in (0, 1200, 1500):
            estimates.append(screening_band("p", profile, sqft, model=model))
            estimates.append(strategy_offer_estimate("p", profile, sqft, model=model))

    assert len(estimates) > 100, "the sweep stopped covering the estimate space"
    for estimate in estimates:
        where = f"{estimate.estimate_kind}/{estimate.condition_profile}"
        # only_component_scope_can_be_binding
        assert estimate.estimate_kind == "COMPONENT_SCOPE" or not estimate.binding_offer_eligible, where
        # screening_band_backs_no_offer
        if estimate.estimate_kind == "SCREENING_BAND":
            assert not estimate.binding_offer_eligible and not estimate.initial_offer_eligible, where
        # binding_eligibility_implies_initial
        assert not estimate.binding_offer_eligible or estimate.initial_offer_eligible, where
        # sqft_initial_offer_records_its_window
        if estimate.estimate_kind == "STRATEGY_SQFT_MULTIPLIER" and estimate.initial_offer_eligible:
            assert estimate.required_inspection_contingency_days is not None, where


def test_disclosure_matrix_blocks_on_unresolved_applicability():
    matrix = config.disclosure_matrix()
    assert matrix["enforcement"]["unresolved_applicability_is_a_block"] is True
    assert matrix["enforcement"]["model_may_never_determine_that_a_disclosure_is_unnecessary"] is True
    assert matrix["activation_gate"]["market_cannot_activate_while_any_applicability_is"] == "UNRESOLVED"


def test_contract_fields_forbid_model_generated_values():
    principles = config.contract_field_map()["principles"]
    assert principles["fill_only_never_draft"] is True
    assert principles["model_generated_values_prohibited"] is True
    assert principles["null_source_blocks_render"] is True


def test_tier_d_is_never_production_eligible():
    tiers = config.source_risk_profiles()["tiers"]
    assert tiers["D"]["production_default"] is False
    assert tiers["C"]["production_default"] is False


def test_runtime_policy_forbids_auto_retry_on_policy_failures():
    prohibited = set(config.runtime_policy()["production"]["retry"]["automatic_retry_prohibited_for"])
    assert {"COST_CAP", "SCHEMA_DRIFT", "TERMS_OR_AUTHORIZATION", "ACCESS_CONTROL"} <= prohibited


def test_apify_dataset_is_not_the_canonical_archive():
    storage = config.runtime_policy()["production"]["storage"]
    assert storage["apify_dataset_is_not_canonical_archive"] is True
    assert storage["count_and_sha256_verification_required"] is True


# --- Runbooks ---------------------------------------------------------------

EXPECTED_RUNBOOKS = [
    "apify_actor_failure.md", "apify_schema_drift.md", "apify_cost_overrun.md",
    "apify_dataset_retention_loss.md", "unknown_actor_discovery.md", "source_terms_change.md",
    "provider_outage.md", "missed_deadline.md", "title_defect.md",
    "buyer_failure_or_retrade.md", "wire_fraud.md", "opt_out_handling.md",
    "duplicate_contact_prevention.md", "data_subject_request.md", "policy_expiry.md",
    "market_suspension.md", "prompt_injection.md", "security_incident.md",
    "model_regression.md",
]


@pytest.mark.parametrize("name", EXPECTED_RUNBOOKS)
def test_runbook_exists_and_is_substantive(name):
    path = config.workspace_root() / "shared" / "runbooks" / name
    assert path.exists(), f"{name} is missing"
    assert len(path.read_text(encoding="utf-8")) > 200, f"{name} is a stub"
