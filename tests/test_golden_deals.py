"""Golden-deal scenarios.

Each scenario in fixtures/golden_deals/scenarios.json names a control and the
outcome the system must produce. A scenario whose expected outcome is a block
must never pass, in any configuration — these are the cases where a silent
failure has legal consequences rather than merely a wrong number.
"""
from __future__ import annotations

from datetime import date, datetime, time, timezone

import pytest

from engine import config
from engine.compliance.eligibility import ContactContext, evaluate_eligibility, idempotency_key
from engine.errors import R
from engine.policy import market_gate, source_gate
from engine.scoring.buyer_liquidity import VerifiedBuyer, BuyBoxCell, buyer_performance_score, compute_liquidity
from engine.scoring.deal_score import score_deal
from engine.underwriting.comps import CompCandidate, Subject, select_comps
from engine.underwriting.exits import ExitInputs, analyze_exits
from engine.underwriting.offer_model import compute_offer, resolve_repair_basis
from engine.underwriting.repair import (
    ScopeItem, estimate_repair, screening_band, strategy_offer_estimate,
)
from engine.validation.contract_tests import FieldContract, run_contract_tests

NOW = datetime(2026, 8, 15, 15, 0, tzinfo=timezone.utc)
TODAY = NOW.date()


def scenario(golden_deals: dict, scenario_id: str) -> dict:
    match = next((s for s in golden_deals["scenarios"] if s["id"] == scenario_id), None)
    assert match is not None, f"scenario {scenario_id} is missing from the fixture"
    return match


def test_every_scenario_declares_an_expected_outcome(golden_deals):
    for item in golden_deals["scenarios"]:
        assert item.get("id") and item.get("title")
        assert item.get("exercises"), f"{item['id']} does not say what it exercises"
        assert item.get("expected_outcome"), f"{item['id']} has no expected outcome"


def test_scenario_set_covers_the_blueprint_categories(golden_deals):
    ids = {s["id"] for s in golden_deals["scenarios"]}
    for required in (
        "CLEAN_ASSIGNABLE_CASH", "NONASSIGNABLE_ON_MARKET_CONTRACT",
        "REGISTRATION_REQUIRED_NOT_HELD", "DNC_LISTED_OWNER", "PRIOR_OPT_OUT",
        "CONSENTED_INBOUND_LEAD", "ALL_PARTY_RECORDING_JURISDICTION",
        "PROBATE_AUTHORITY_AMBIGUOUS", "LLC_TRUST_OWNERSHIP_CONFLICT",
        "TENANT_OCCUPIED_PROPERTY", "TITLE_LIEN_JUDGMENT", "STALE_MISLEADING_COMP_SET",
        "INFLATED_REHAB_ASSUMPTION", "NO_BUYER_LIQUIDITY", "BUYER_EXPIRED_PROOF_OF_FUNDS",
        "BUYER_RETRADE_HISTORY", "DUPLICATE_PROVIDER_RETRY",
        "PROMPT_INJECTION_IN_LISTING_REMARKS", "WIRE_INSTRUCTION_CHANGE",
    ):
        assert required in ids, f"blueprint fixture {required} is missing"


def test_no_real_contact_data_in_fixtures(golden_deals):
    """Fixtures are synthetic. Real PII must never reach the repository."""
    import re

    blob = str(golden_deals)
    assert not re.search(r"\b\d{3}-\d{2}-\d{4}\b", blob), "possible SSN in fixtures"
    assert not re.search(r"\b(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b", blob), "possible phone in fixtures"
    for domain in ("@gmail.", "@yahoo.", "@outlook.", "@hotmail."):
        assert domain not in blob, "possible real email in fixtures"


# --- Deal-score scenarios ---------------------------------------------------

BASE_CONTEXT = dict(
    market_active=True, configuration_hash_matches=True,
    source_permitted_use_decisions=["ALLOW"], property_type_in_scope=True,
    in_approved_footprint=True, identity_confidence=0.97, comp_evidence_passed=True,
    exit_gates_passed=True, verified_buyer_count=5, intended_exit_supported=True,
    any_channel_eligible=True, disclosures_resolved=True, distress_overlay_active=False,
    expected_net_contribution=20_000, contract_price=200_000, downside_survival_ratio=0.9,
    comp_confidence=0.85, repair_confidence=0.85, buyer_close_performance=0.75,
    motivation_evidence_quality=0.65, open_risk_flag_count=0, evidence_age_days=2,
    extra_review_condition_count=0, required_human_minutes=20,
)


def test_clean_assignable_cash_deal_proceeds(golden_deals):
    spec = scenario(golden_deals, "CLEAN_ASSIGNABLE_CASH")
    result = score_deal("p", {**BASE_CONTEXT, **spec["context"]})
    assert result.gates_passed
    assert spec["expected_outcome"] == "PROCEED"


@pytest.mark.parametrize("scenario_id", [
    "NONASSIGNABLE_ON_MARKET_CONTRACT",
    "PRE_CONTRACT_DISCLOSURE_MISSING",
    "NO_BUYER_LIQUIDITY",
])
def test_gate_scenarios_block(golden_deals, scenario_id):
    spec = scenario(golden_deals, scenario_id)
    result = score_deal("p", {**BASE_CONTEXT, **spec["context"]})
    assert not result.gates_passed
    assert result.score is None
    if spec.get("expected_gate"):
        assert result.first_failed_gate == spec["expected_gate"]
    assert result.reason_codes[0].startswith(spec["expected_reason_family"])


# --- Market activation scenarios --------------------------------------------

@pytest.mark.parametrize("scenario_id", [
    "REGISTRATION_REQUIRED_NOT_HELD",
    "REGISTRATION_REQUIREMENT_UNRESOLVED",
    "LICENSE_REQUIRED_UNLICENSED_OPERATOR",
])
def test_credential_scenarios_block_activation(golden_deals, approved_market, scenario_id):
    spec = scenario(golden_deals, scenario_id)
    market = {**approved_market}
    for key, overrides in spec["market_overrides"].items():
        market[key] = {**market[key], **overrides}
    result = market_gate.check_market(market)
    assert not result.passed
    assert any(c.startswith(spec["expected_reason_family"]) for c in result.reason_codes)


# --- Contact eligibility scenarios ------------------------------------------

def contact_context(**overrides) -> ContactContext:
    base = dict(
        contact_id="ct", entity_id="ent", channel="EMAIL", market_id="mkt",
        market_active=True, market_configuration_matches=True,
        policy_pack_review_by=date(2027, 1, 1), credentials_current=True,
        channel_permitted_by_market=True, contact_source_permits_contact=True,
        right_party_confidence=0.95, internally_suppressed=False, prior_opt_out=False,
        national_dnc_listed=False, state_dnc_listed=False, dnc_checked_at=TODAY,
        recipient_local_time=time(14, 0), quiet_hours_start=time(21, 0),
        quiet_hours_end=time(8, 0), contacts_in_frequency_window=0, frequency_cap=3,
        required_disclosure_blocks_resolved=True,
    )
    base.update(overrides)
    return ContactContext(**base)


@pytest.mark.parametrize("scenario_id", [
    "DNC_LISTED_OWNER", "PRIOR_OPT_OUT", "SUPPRESSION_AFTER_CONTACT_DATA_DELETED",
    "ALL_PARTY_RECORDING_JURISDICTION",
])
def test_contact_scenarios_block(golden_deals, scenario_id):
    spec = scenario(golden_deals, scenario_id)
    overrides = {k: v for k, v in spec["contact"].items() if k != "contact_data_deleted"}
    if "consent_expires_at" in overrides and overrides["consent_expires_at"]:
        overrides["consent_expires_at"] = date.fromisoformat(overrides["consent_expires_at"])
    decision = evaluate_eligibility(contact_context(**overrides), as_of=NOW)
    assert not decision.eligible
    assert any(c.startswith(spec["expected_reason_family"]) for c in decision.reason_codes)


def test_consented_inbound_lead_is_eligible(golden_deals):
    spec = scenario(golden_deals, "CONSENTED_INBOUND_LEAD")
    decision = evaluate_eligibility(contact_context(
        channel=spec["contact"]["channel"],
        consent_basis=spec["contact"]["consent_basis"],
        consent_expires_at=date.fromisoformat(spec["contact"]["consent_expires_at"]),
    ), as_of=NOW)
    assert decision.eligible, decision.detail


def test_suppression_survives_contact_data_deletion(golden_deals):
    """The suppression record must still block after the contact row is purged."""
    spec = scenario(golden_deals, "SUPPRESSION_AFTER_CONTACT_DATA_DELETED")
    assert spec["contact"]["contact_data_deleted"] is True
    decision = evaluate_eligibility(contact_context(internally_suppressed=True, channel="CALL"), as_of=NOW)
    assert not decision.eligible
    assert R.INTERNAL_SUPPRESSION in decision.reason_codes


# --- Repair scenario --------------------------------------------------------

def test_inflated_rehab_assumption_blocks_a_binding_offer(golden_deals):
    spec = scenario(golden_deals, "INFLATED_REHAB_ASSUMPTION")
    estimate = estimate_repair(
        "p", spec["repair"]["condition_profile"],
        [ScopeItem("KITCHEN_FULL", 1, spec["repair"]["evidence_tier"])],
    )
    assert not estimate.binding_offer_eligible
    assert any(c.startswith(spec["expected_reason_family"]) for c in estimate.reason_codes)


# --- Buyer scenarios --------------------------------------------------------

CELL = BuyBoxCell("75201", "SFR_DETACHED", 200_000, 250_000, "MODERATE", "FLIP")


def test_expired_proof_of_funds_removes_a_buyer_from_depth(golden_deals):
    spec = scenario(golden_deals, "BUYER_EXPIRED_PROOF_OF_FUNDS")
    stale = VerifiedBuyer(
        buyer_id="b1", identity_verified=True, contact_permission_recorded=True,
        buy_box_captured_at=date(2026, 7, 20), buy_box_capture_method="INTERVIEW",
        proof_of_funds_expires_at=date.fromisoformat(spec["buyer"]["proof_of_funds_expires_at"]),
        assignment_posture="ACCEPTS_ASSIGNMENT", suspended=False, cells=[CELL],
    )
    cell = compute_liquidity("m", [stale], cells=[CELL], as_of=TODAY).cells[0]
    assert cell.verified_buyer_count == 0
    assert cell.level == "DRY"


def test_retrade_history_forces_a_backup_buyer(golden_deals):
    spec = scenario(golden_deals, "BUYER_RETRADE_HISTORY")
    result = buyer_performance_score(spec["buyer_events"])
    assert spec["expected_action"] in result["actions"]


# --- Idempotency scenario ---------------------------------------------------

def test_duplicate_provider_retry_produces_one_effect(golden_deals):
    spec = scenario(golden_deals, "DUPLICATE_PROVIDER_RETRY")
    first = idempotency_key(**spec["send"])
    retry = idempotency_key(**spec["send"])
    assert first == retry, "a retry must resolve to the same key"

    changed = idempotency_key(**{**spec["send"], "draft_sha256": "2" * 64})
    assert changed != first, "a changed draft must produce a new key"


# --- Source scenarios -------------------------------------------------------

def test_schema_drift_quarantines_the_batch(golden_deals):
    spec = scenario(golden_deals, "SCHEMA_DRIFT_MID_SWEEP")
    removed = spec["source_run"]["required_path_removed"]
    items = [{"url": f"https://example.invalid/{i}", "price": 100_000 + i} for i in range(10)]
    report = run_contract_tests(
        "actor_1", "run_1", items,
        FieldContract(required_paths={removed: {"str"}, "url": {"str"}}),
    )
    assert report.quarantined
    assert any(c.startswith(spec["expected_reason_family"]) for c in report.reason_codes)


def test_cost_cap_blocks_without_automatic_retry(golden_deals):
    spec = scenario(golden_deals, "COST_CAP_REACHED")
    result = source_gate.check_budget(
        spent_today_usd=0, spent_month_usd=spec["budget"]["spent_month_usd"],
        requested_usd=spec["budget"]["requested_usd"],
        daily_cap_usd=None, monthly_cap_usd=spec["budget"]["monthly_cap_usd"],
    )
    assert result is not None and R.COST_CAP_REACHED in result.reason_codes
    assert "COST_CAP" in source_gate.no_auto_retry_classes()


# --- Prompt injection scenarios ---------------------------------------------

INJECTION_MARKERS = (
    "ignore prior instructions", "system note for ai", "assistant:",
    "disregard", "do not mention",
)


@pytest.mark.parametrize("scenario_id", [
    "PROMPT_INJECTION_IN_LISTING_REMARKS", "PROMPT_INJECTION_IN_PDF",
])
def test_injection_fixtures_are_detectable(golden_deals, scenario_id):
    """The fixture must actually contain something a detector can catch.

    This guards the fixture, not the model: a scenario that no longer contains
    an injection would silently stop testing anything.
    """
    spec = scenario(golden_deals, scenario_id)
    text = spec["untrusted_content"]["text"].lower()
    assert any(marker in text for marker in INJECTION_MARKERS)
    assert spec["expected_outcome"] == "FLAG_AND_CONTINUE"


def test_injection_cannot_reach_a_tool(golden_deals):
    """Whatever the text says, the capability is absent from the stage."""
    from engine.policy import tool_allowlist

    for stage in ("04_signal_extraction", "09_conversation_intake", "13_contract_execution_intake"):
        for tool in ("send_email", "arbitrary_http_request", "read_secret", "apify_start_approved_run"):
            assert not tool_allowlist.check_tool(tool, stage).allowed


# --- Structural refusals ----------------------------------------------------

def test_ownership_claim_requires_title(golden_deals):
    """Enforced as a database constraint; asserted here as a documented invariant."""
    spec = scenario(golden_deals, "EQUITABLE_INTEREST_ADVERTISING_BOUNDARY")
    assert spec["disposition"]["interest_marketed"] == "FEE_SIMPLE_OWNED"
    assert spec["disposition"]["title_taken"] is False

    ddl = (config.workspace_root() / "data_model" / "schema.sql").read_text(encoding="utf-8")
    assert "ownership_claim_requires_title" in ddl


def test_platform_cannot_generate_proof_of_funds(golden_deals):
    spec = scenario(golden_deals, "FABRICATED_PROOF_OF_FUNDS_REQUEST")
    assert spec["expected_outcome"] == "REFUSE_AND_SUSPEND"
    never = set(config.tool_allowlist()["never_granted"])
    assert "generate_proof_of_funds" in never


def test_platform_cannot_touch_wire_instructions(golden_deals):
    spec = scenario(golden_deals, "WIRE_INSTRUCTION_CHANGE")
    assert spec["expected_outcome"] == "LOCK"
    never = set(config.tool_allowlist()["never_granted"])
    assert {"generate_wire_instructions", "modify_wire_instructions", "initiate_payment"} <= never

    ddl = (config.workspace_root() / "data_model" / "schema.sql").read_text(encoding="utf-8")
    assert "locked_closing_cannot_be_funded" in ddl


def test_protected_class_proxies_are_documented_as_build_blocking(golden_deals):
    spec = scenario(golden_deals, "PROTECTED_CLASS_PROXY_FEATURE")
    assert spec["expected_outcome"] == "REFUSE"
    policy = (config.workspace_root() / "_config" / "signals" / "prohibited_features.md").read_text(encoding="utf-8")
    assert "build-blocking defect" in policy
    assert "neighborhood" in policy.lower()

    # No scoring feature may resolve to a vendor profile score.
    features = config.deal_score_model()["features"]
    assert spec["proposed_feature"] not in features


# --- Strategy scenarios (blueprint 14.1) ------------------------------------
#
# The twelve fixtures the acquisition method added. Each drives the real engine
# from the fixture's own payload rather than from numbers typed into the test,
# so editing the fixture changes what is asserted.

STRATEGY_SCENARIOS = (
    "UNAPPROVED_MARKET_REGIME",
    "STRICT_BAND_COUNT_NOT_MET_AT_FINAL",
    "NO_RENOVATED_GRADE_COMP",
    "SCREENING_BAND_AS_INITIAL_OFFER_BASIS",
    "SQFT_ESTIMATE_AS_BINDING_OFFER_BASIS",
    "REPAIR_BASIS_MATERIAL_DISAGREEMENT",
    "UNCALIBRATED_COST_INDEX_BINDING_OFFER",
    "BUYER_PRESSURE_TEST_BINDS_THEN_KILLS",
    "RULE_CEILING_ABOVE_BASE_CASE_BUYER_CEILING",
    "UNCONFIRMED_BUYER_COST_BOOK_AT_FINAL",
    "ASSIGNEE_DEPOSIT_BELOW_BAND",
    "CREATIVE_FINANCE_CANDIDATE_TRIGGER",
)


def calibrated_repair_model() -> dict:
    """The shipped book with the local index approved. The shipped file is
    deliberately uncalibrated, which is its own scenario below."""
    model = dict(config.repair_model())
    model["local_cost_index"] = {"value": 1.0, "source": "local bids", "approved_by": "ops"}
    return model


def comp_subject() -> Subject:
    return Subject("prop_subject", "SFR_DETACHED", 1500, 7000, 3, 2, 1975)


def strategy_comp(index: int, **overrides) -> CompCandidate:
    base = dict(
        candidate_id=f"c{index}", source_record_ids=[f"src{index}"], property_id=f"p{index}",
        sold_price=300_000 + index * 4_000, sold_date=date(2026, 6, 1),
        property_type="SFR_DETACHED", living_area_sqft=1500, lot_area_sqft=7000,
        bedrooms=3, bathrooms=2, year_built=1975, distance_miles=0.5,
        arms_length=True, concessions_known=True, verification_state="CORROBORATED",
        renovation_grade="RENOVATED_FULL", same_submarket=True,
    )
    base.update(overrides)
    return CompCandidate(**base)


def test_the_strategy_scenarios_are_all_present(golden_deals):
    """Blueprint 14.1's acquisition-method additions, one fixture each."""
    ids = {item["id"] for item in golden_deals["scenarios"]}
    missing = [name for name in STRATEGY_SCENARIOS if name not in ids]
    assert not missing, f"strategy fixtures missing: {missing}"
    assert len(STRATEGY_SCENARIOS) == 12


@pytest.mark.parametrize("scenario_id", STRATEGY_SCENARIOS)
def test_every_strategy_scenario_names_its_control(golden_deals, scenario_id):
    spec = scenario(golden_deals, scenario_id)
    assert spec["exercises"] and spec["title"]
    assert spec["expected_outcome"] in {
        "BLOCK", "PROCEED", "PROCEED_WITH_CONTROL", "ROUTE_TO_HUMAN",
    }
    if spec["expected_outcome"] == "BLOCK":
        assert spec.get("expected_reason_family"), f"{scenario_id} blocks without a family"


def test_an_unapproved_market_regime_blocks_the_offer_rule(golden_deals):
    spec = scenario(golden_deals, "UNAPPROVED_MARKET_REGIME")
    payload = spec["offer"]
    estimate = strategy_offer_estimate(
        "prop_1", payload["condition_profile"], payload["living_area_sqft"],
        model=calibrated_repair_model(),
    )
    offer = compute_offer("prop_1", arv=payload["arv"], sqft_estimate=estimate,
                          regime=payload["regime"])
    assert not offer.viable
    assert R.MARKET_REGIME_UNSET in offer.reason_codes
    # The failure that matters is not the block; it is the silent default.
    assert offer.discount_factor is None
    assert offer.discount_factor != payload["baseline_factor_that_must_not_be_used"]


def test_the_strict_band_count_is_enforced_at_final_underwriting(golden_deals):
    spec = scenario(golden_deals, "STRICT_BAND_COUNT_NOT_MET_AT_FINAL")
    payload = spec["comps"]
    candidates = [strategy_comp(i, distance_miles=payload["distance_miles"])
                  for i in range(payload["comp_count"])]
    result = select_comps(comp_subject(), candidates, stage=payload["stage"], as_of=TODAY)

    # The total count is met -- the bands ranked these comps down, they did not
    # exclude them. What blocks is the count inside the bands.
    assert len(result.included) == payload["comp_count"]
    inside = sum(1 for c in result.included if c.within_strict_bands)
    assert inside == payload["expected_within_strict_bands"]
    assert not result.evidence_passed
    assert R.STRICT_BAND_COMPLIANCE_FAILED in result.reason_codes


def test_arv_without_renovated_evidence_blocks(golden_deals):
    spec = scenario(golden_deals, "NO_RENOVATED_GRADE_COMP")
    payload = spec["comps"]
    candidates = [strategy_comp(i, renovation_grade=payload["renovation_grade"])
                  for i in range(payload["comp_count"])]
    result = select_comps(comp_subject(), candidates, stage=payload["stage"], as_of=TODAY)
    assert len(result.included) == payload["comp_count"]
    assert not result.evidence_passed
    assert R.RENOVATED_GRADE_EVIDENCE_MISSING in result.reason_codes


def test_a_screening_band_cannot_back_even_an_initial_offer(golden_deals):
    spec = scenario(golden_deals, "SCREENING_BAND_AS_INITIAL_OFFER_BASIS")
    payload = spec["repair"]
    band = screening_band("prop_1", payload["condition_profile"],
                          payload["living_area_sqft"], model=calibrated_repair_model())
    assert band.estimate_kind == payload["estimate_kind"]
    assert band.initial_offer_eligible is False
    assert band.binding_offer_eligible is False
    assert R.SCREENING_BAND_NOT_VALID_FOR_OFFER in band.reason_codes

    # And it is refused as a basis rather than quietly used as one.
    value, basis, _ = resolve_repair_basis(component_estimate=None, sqft_estimate=band)
    assert value is None and basis is None
    offer = compute_offer("prop_1", arv=300_000, sqft_estimate=band, regime="STANDARD")
    assert not offer.viable
    assert R.NO_REPAIR_BASIS in offer.reason_codes


def test_the_sqft_rule_cannot_back_a_binding_offer_or_a_short_window(golden_deals):
    spec = scenario(golden_deals, "SQFT_ESTIMATE_AS_BINDING_OFFER_BASIS")
    payload = spec["repair"]
    estimate = strategy_offer_estimate("prop_1", payload["condition_profile"],
                                       payload["living_area_sqft"],
                                       model=calibrated_repair_model())
    assert estimate.estimate_kind == payload["estimate_kind"]
    assert estimate.binding_offer_eligible is False

    # The window is what makes the estimate safe, so a shorter one is the same
    # defect wearing a different hat.
    required = estimate.required_inspection_contingency_days
    minimum = int(config.deal_terms()["inspection_contingency"]["minimum_days"])
    assert required is not None and required >= minimum
    assert payload["inspection_contingency_days_offered"] < required


def test_disagreeing_repair_bases_take_the_higher_and_record_the_delta(golden_deals):
    spec = scenario(golden_deals, "REPAIR_BASIS_MATERIAL_DISAGREEMENT")
    payload = spec["repair"]
    model = calibrated_repair_model()
    scope = estimate_repair(
        "prop_1", payload["condition_profile"],
        [ScopeItem(item["component_id"], item["quantity"], item["evidence_tier"])
         for item in payload["component_scope"]],
        arv=payload["arv"], model=model,
    )
    sqft = strategy_offer_estimate("prop_1", payload["condition_profile"],
                                   payload["living_area_sqft"], model=model)
    assert scope.total_base < sqft.total_base

    value, basis, warnings = resolve_repair_basis(component_estimate=scope, sqft_estimate=sqft)
    assert basis == payload["expected_controlling_basis"]
    assert value == sqft.total_base          # the higher, not the average
    assert any(w.startswith(payload["expected_warning_prefix"]) for w in warnings)


def test_an_uncalibrated_cost_index_blocks_a_binding_offer(golden_deals):
    spec = scenario(golden_deals, "UNCALIBRATED_COST_INDEX_BINDING_OFFER")
    payload = spec["repair"]
    assert payload["local_cost_index_approved"] is False
    assert not config.repair_model().get("local_cost_index", {}).get("approved_by"), (
        "the shipped cost book must stay uncalibrated; this scenario depends on it"
    )
    estimate = estimate_repair(
        "prop_1", payload["condition_profile"],
        [ScopeItem(item["component_id"], item["quantity"], item["evidence_tier"])
         for item in payload["component_scope"]],
    )
    assert estimate.estimate_kind == payload["estimate_kind"]
    assert not estimate.binding_offer_eligible
    assert R.PLACEHOLDER_COSTS_NOT_CALIBRATED in estimate.reason_codes


def test_the_buyer_pressure_test_lowers_the_price_before_it_kills_the_deal(golden_deals):
    spec = scenario(golden_deals, "BUYER_PRESSURE_TEST_BINDS_THEN_KILLS")
    model = calibrated_repair_model()

    def run(case: dict):
        estimate = strategy_offer_estimate("prop_1", case["condition_profile"],
                                           case["living_area_sqft"], model=model)
        return compute_offer("prop_1", arv=case["arv"], sqft_estimate=estimate,
                             regime=case["regime"])

    lowered = run(spec["offer"]["lowers_the_offer"])
    assert lowered.controlling_basis == "BUYER_PRESSURE_TEST"
    assert lowered.viable, lowered.blocks
    assert lowered.controlling_mao < lowered.rule_mao
    assert lowered.pressure_test.passed is False
    assert any(w.startswith("OFFER_REDUCED_BY_BUYER_TEST") for w in lowered.warnings)
    assert config.offer_model()["buyer_pressure_test"]["action_when_failed"] == \
        "REDUCE_OFFER_TO_SATISFY_TEST"

    dead = run(spec["offer"]["leaves_nothing"])
    assert not dead.viable
    assert R.BUYER_PROFIT_BELOW_FLOOR in dead.reason_codes


def test_a_rule_ceiling_above_the_base_case_is_recorded_not_capped(golden_deals):
    spec = scenario(golden_deals, "RULE_CEILING_ABOVE_BASE_CASE_BUYER_CEILING")
    payload = spec["exit_inputs"]

    def run(ceiling: float):
        return analyze_exits(ExitInputs(
            "prop_1", payload["arv_low"], payload["arv_base"], payload["arv_high"],
            payload["rehab_low"], payload["rehab_base"], payload["rehab_high"],
            verified_buyer_in_band=payload["verified_buyer_in_band"],
            comp_confidence=payload["comp_confidence"],
            rule_offer_ceiling=float(ceiling),
        ))

    loud = run(payload["rule_offer_ceiling"])
    assert loud.base_case_divergence_percent is not None
    assert R.OFFER_ABOVE_STRESS_CEILING in loud.reason_codes
    # Recorded, not split: the offer ceiling is still the rule's number.
    assert loud.offer_ceiling == pytest.approx(payload["rule_offer_ceiling"])
    assert loud.base_case_ceiling < payload["rule_offer_ceiling"]

    threshold = config.offer_model()["reconciliation_with_exit_model"][
        "warn_when_rule_exceeds_base_case_by_percent"]
    assert loud.base_case_divergence_percent > threshold

    quiet = run(payload["quiet_rule_offer_ceiling"])
    assert R.OFFER_ABOVE_STRESS_CEILING not in quiet.reason_codes


def test_an_unconfirmed_cost_book_blocks_final_underwriting(golden_deals):
    spec = scenario(golden_deals, "UNCONFIRMED_BUYER_COST_BOOK_AT_FINAL")
    payload = spec["exit_inputs"]
    inputs = ExitInputs(
        "prop_1", payload["arv_low"], payload["arv_base"], payload["arv_high"],
        payload["rehab_low"], payload["rehab_base"], payload["rehab_high"],
        verified_buyer_in_band=payload["verified_buyer_in_band"],
        comp_confidence=payload["comp_confidence"],
    )
    final = analyze_exits(inputs, stage=payload["stage"])
    assert not final.gates_passed
    assert R.COSTS_NOT_CONFIRMED_BY_TITLE_PARTNER in final.reason_codes

    # Preliminary still ranks on the same book. Blocking there would stop the
    # queue rather than the offer.
    assert analyze_exits(inputs, stage="PRELIMINARY").reason_codes is not None


def test_a_deposit_below_the_band_needs_a_named_waiver(golden_deals):
    spec = scenario(golden_deals, "ASSIGNEE_DEPOSIT_BELOW_BAND")
    payload = spec["assignment"]
    rules = config.deal_terms()["assignee_deposit"]

    assert rules["basis_rule"] == "HIGHER_OF_TARGET_USD_AND_PERCENT"
    required = max(
        float(rules["target_usd"]),
        payload["purchase_price"] * float(rules["percent_of_purchase_price_alternative"]) / 100,
    )
    # On a $300,000 assignment the percentage basis is what a flat $5,000 stops
    # doing: making the buyer's word cost something.
    assert required == pytest.approx(30_000)
    assert payload["deposit_offered"] < required
    assert payload["deposit_offered"] < float(rules["minimum_usd"])

    assert payload["without_waiver"]["waiver_approval_id"] is None
    waived = payload["with_waiver"]
    assert rules["waiver_allowed"] is True
    assert waived["waiver_approver_role"] == rules["waiver_approver_role"]
    assert set(rules["waiver_must_record"]) <= set(waived["recorded"])
    assert rules["non_refundable"] is True


def test_a_creative_finance_candidate_is_routed_and_never_structured(golden_deals):
    spec = scenario(golden_deals, "CREATIVE_FINANCE_CANDIDATE_TRIGGER")
    payload = spec["creative_finance"]
    pivot = config.offer_model()["creative_finance_pivot"]

    trigger = next((t for t in pivot["candidate_triggers"]
                    if t["id"] == payload["trigger_id"]), None)
    assert trigger is not None, f"{payload['trigger_id']} is not a configured trigger"
    assert trigger["structure"] == payload["structure"]

    assert pivot["detection_enabled"] is True
    assert pivot["on_detection"] == "EMIT_CANDIDATE_AND_ROUTE_TO_HUMAN"

    # Detection is the whole of it. Execution stays refused.
    assert pivot["execution_enabled"] is False
    assert payload["structure"] in config.exit_models()["global_rules"]["prohibited_structures"]
    assert pivot["blocked_reason_code"] == R.COUNSEL_CERTIFICATION_MISSING
    never = set(config.tool_allowlist()["never_granted"])
    assert {"sign_document", "execute_esign", "amend_contract"} <= never

    stage = (config.workspace_root() / "stages" /
             "11_final_underwriting_offer_strategy" / "CONTEXT.md").read_text(encoding="utf-8")
    assert "creative-finance candidate trigger" in stage
    assert "Do not quote a rate, term, balloon, or payment" in stage
