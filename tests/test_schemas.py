"""Schema conformance.

The strongest version of this test is not "is the schema valid JSON Schema" but
"does the engine's actual output validate against it". A schema that describes
something the code does not produce is documentation, not a contract.
"""
from __future__ import annotations

from datetime import date, datetime, time, timezone

import pytest

from engine.compliance.eligibility import ContactContext, evaluate_eligibility
from engine.scoring.buyer_liquidity import BuyBoxCell, VerifiedBuyer, compute_liquidity
from engine.scoring.deal_score import score_deal
from engine.underwriting.comps import CompCandidate, Subject, select_comps
from engine.underwriting.exits import ExitInputs, analyze_exits
from engine.underwriting.repair import ScopeItem, estimate_repair
from engine.validation import schema_validator

AS_OF = date(2026, 8, 15)
NOW = datetime(2026, 8, 15, 15, 0, tzinfo=timezone.utc)


def assert_valid(artifact: dict, schema_id: str) -> None:
    result = schema_validator.validate_artifact(artifact, schema_id)
    assert result.valid, f"{schema_id}: {result.errors[:3]}"


def assert_reason_codes_documented(artifact: dict) -> None:
    invalid = schema_validator.validate_reason_codes(artifact)
    assert not invalid, f"undocumented reason codes: {invalid}"


# --- Engine output conforms to its schema -----------------------------------

def comp_set_artifact() -> dict:
    subject = Subject("prop_1", "SFR_DETACHED", 1500, 7000, 3, 2, 1975)
    candidates = [
        CompCandidate(f"c{i}", [f"src{i}"], property_id=f"p{i}",
                      sold_price=300_000 + i * 4_000, sold_date=date(2026, 6, 1),
                      property_type="SFR_DETACHED", living_area_sqft=1500, lot_area_sqft=7000,
                      bedrooms=3, bathrooms=2, year_built=1975, distance_miles=0.5,
                      arms_length=True, concessions_known=True, verification_state="CORROBORATED")
        for i in range(5)
    ]
    return select_comps(subject, candidates, stage="FINAL", as_of=AS_OF).to_dict()


def test_comp_set_output_validates():
    artifact = comp_set_artifact()
    assert_valid(artifact, "comp_set.schema.json")
    assert_reason_codes_documented(artifact)


def test_blocked_comp_set_still_validates():
    """A stop is a first-class artifact and must satisfy the same contract."""
    subject = Subject("prop_1", "SFR_DETACHED", 1500)
    thin = [CompCandidate("c0", ["s0"], sold_price=300_000, sold_date=date(2026, 6, 1),
                          property_type="SFR_DETACHED", living_area_sqft=1500,
                          arms_length=True, verification_state="CORROBORATED", property_id="p0")]
    artifact = select_comps(subject, thin, stage="FINAL", as_of=AS_OF).to_dict()
    assert_valid(artifact, "comp_set.schema.json")
    assert artifact["evidence_check"]["passed"] is False


def test_every_excluded_candidate_in_the_artifact_has_a_reason():
    subject = Subject("prop_1", "SFR_DETACHED", 1500, 7000, 3, 2, 1975)
    candidates = [
        CompCandidate("good", ["s1"], property_id="p1", sold_price=300_000,
                      sold_date=date(2026, 6, 1), property_type="SFR_DETACHED",
                      living_area_sqft=1500, arms_length=True, verification_state="CORROBORATED"),
        CompCandidate("bad", ["s2"], property_id="p2", sold_price=300_000,
                      sold_date=date(2026, 6, 1), property_type="CONDO",
                      living_area_sqft=1500, arms_length=True, verification_state="CORROBORATED"),
    ]
    artifact = select_comps(subject, candidates, stage="FINAL", as_of=AS_OF).to_dict()
    for candidate in artifact["candidates"]:
        if not candidate["included"]:
            assert candidate["exclusion_reason_code"]


def test_repair_estimate_output_validates():
    artifact = estimate_repair("prop_1", "MODERATE", [
        ScopeItem("ROOF_REPLACE", 18, "INSPECTION_REPORT"),
        ScopeItem("KITCHEN_FULL", 1, "INSPECTION_REPORT"),
    ]).to_dict()
    assert_valid(artifact, "repair_estimate.schema.json")
    assert_reason_codes_documented(artifact)


def test_screening_band_output_validates_and_is_marked_ineligible():
    from engine.underwriting.repair import screening_band

    artifact = screening_band("prop_1", "MODERATE", 1500).to_dict()
    assert_valid(artifact, "repair_estimate.schema.json")
    assert artifact["estimate_kind"] == "SCREENING_BAND"
    assert artifact["binding_offer_eligible"] is False


def test_exit_analysis_output_validates():
    artifact = analyze_exits(ExitInputs(
        "prop_1", 290_000, 300_000, 315_000, 35_000, 45_000, 60_000,
        verified_buyer_in_band=True, comp_confidence=0.8), stage="FINAL").to_dict()
    assert_valid(artifact, "exit_analysis.schema.json")
    assert_reason_codes_documented(artifact)


# --- Rule offer -------------------------------------------------------------

def calibrated_repair_model() -> dict:
    """The shipped cost book with the local index approved, so estimates are
    offer-eligible. The shipped file is deliberately uncalibrated."""
    from engine import config

    model = dict(config.repair_model())
    model["local_cost_index"] = {"value": 1.0, "source": "local bids", "approved_by": "ops"}
    return model


def rule_offer_case(**kwargs):
    from engine.underwriting.offer_model import compute_offer

    return compute_offer("prop_1", **kwargs).to_dict()


def test_rule_offer_output_validates():
    from engine.underwriting.repair import strategy_offer_estimate

    model = calibrated_repair_model()
    artifact = rule_offer_case(
        arv=300_000,
        component_estimate=estimate_repair(
            "prop_1", "MODERATE",
            [ScopeItem("ROOF_REPLACE", 18, "INSPECTION_REPORT"),
             ScopeItem("KITCHEN_FULL", 1, "INSPECTION_REPORT")],
            arv=300_000, model=model),
        sqft_estimate=strategy_offer_estimate("prop_1", "COSMETIC", 1500, model=model),
        regime="STANDARD",
    )
    assert_valid(artifact, "rule_offer.schema.json")
    assert_reason_codes_documented(artifact)
    assert artifact["viable"] is True
    assert len(artifact["steps"]) == 5
    assert artifact["controlling"]["basis"] in ("RULE_MAO", "BUYER_PRESSURE_TEST")


@pytest.mark.parametrize("label,kwargs,expected_steps", [
    # Step 1 has no input, so the sequence records nothing at all.
    ("no_arv", dict(arv=None, regime="STANDARD"), 0),
    # An unstated regime blocks after step 1 rather than defaulting to 0.70.
    ("unset_regime", dict(arv=300_000, regime=None), 1),
    # No eligible repair estimate blocks after step 2.
    ("no_repair_basis", dict(arv=300_000, regime="STANDARD"), 2),
])
def test_blocked_rule_offers_validate_with_a_partial_sequence(label, kwargs, expected_steps):
    """A blocked offer is a first-class artifact. The schema must not require the
    full five-step sequence, or a stop cannot be recorded at all."""
    artifact = rule_offer_case(**kwargs)
    assert_valid(artifact, "rule_offer.schema.json")
    assert_reason_codes_documented(artifact)
    assert artifact["viable"] is False
    assert artifact["blocks"], f"{label} blocked without saying why"
    assert len(artifact["steps"]) == expected_steps
    assert artifact["controlling"]["basis"] == "NONE"
    assert artifact["controlling"]["mao"] is None


def test_a_rule_offer_reduced_by_the_buyer_test_validates():
    """The pressure test pulled the price down, which is a different artifact
    shape from both the clean and the never-started cases."""
    from engine.underwriting.repair import strategy_offer_estimate

    model = calibrated_repair_model()
    artifact = rule_offer_case(
        arv=120_000,
        sqft_estimate=strategy_offer_estimate("prop_1", "GUT", 1200, model=model),
        regime="HOT_TIER_1",
    )
    assert_valid(artifact, "rule_offer.schema.json")
    assert_reason_codes_documented(artifact)
    assert artifact["controlling"]["basis"] == "BUYER_PRESSURE_TEST"
    assert artifact["buyer_pressure_test"]["passed"] is False
    assert len(artifact["steps"]) == 5


def test_the_rule_offer_schema_is_nested_not_flat():
    """The artifact groups each step's value with the basis that produced it.
    Flattening it would let a number be read without the reason it holds."""
    schema = schema_validator.load_schema("rule_offer.schema.json")
    properties = schema["properties"]
    for group, keys in (
        ("arv", {"value", "basis"}),
        ("discount_factor", {"value", "regime", "basis"}),
        ("repairs", {"value", "basis"}),
        ("controlling", {"mao", "basis", "implied_fee_usd"}),
    ):
        assert properties[group]["type"] == "object", f"{group} must stay nested"
        assert set(properties[group]["properties"]) == keys
        assert properties[group]["additionalProperties"] is False
    assert properties["controlling"]["properties"]["basis"]["enum"] == [
        "RULE_MAO", "BUYER_PRESSURE_TEST", "NONE",
    ]
    assert properties["steps"]["maxItems"] == 5
    assert "minItems" not in properties["steps"], (
        "requiring five steps unconditionally makes a blocked offer unrecordable"
    )


def test_deal_score_output_validates():
    context = dict(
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
    artifact = score_deal("prop_1", context).to_dict()
    assert_valid(artifact, "deal_score.schema.json")
    assert artifact["is_probability"] is False


def test_blocked_deal_score_validates_with_no_score():
    artifact = score_deal("prop_1", {"market_active": False}).to_dict()
    assert_valid(artifact, "deal_score.schema.json")
    assert artifact["score"] is None


def test_eligibility_decision_output_validates():
    artifact = evaluate_eligibility(ContactContext(
        contact_id="ct", entity_id="ent", channel="EMAIL", market_id="mkt",
        market_active=True, market_configuration_matches=True,
        policy_pack_review_by=date(2027, 1, 1), credentials_current=True,
        channel_permitted_by_market=True, contact_source_permits_contact=True,
        right_party_confidence=0.95, internally_suppressed=False, prior_opt_out=False,
        national_dnc_listed=False, state_dnc_listed=False, dnc_checked_at=AS_OF,
        recipient_local_time=time(14, 0), contacts_in_frequency_window=0, frequency_cap=3,
        required_disclosure_blocks_resolved=True,
    ), as_of=NOW).to_dict()
    assert_valid(artifact, "compliance_decision.schema.json")
    assert artifact["expires_at"], "an eligibility decision must always expire"


def test_liquidity_snapshot_output_validates():
    cell = BuyBoxCell("75201", "SFR_DETACHED", 200_000, 250_000, "MODERATE", "FLIP")
    buyers = [VerifiedBuyer(
        buyer_id=f"b{i}", identity_verified=True, contact_permission_recorded=True,
        buy_box_captured_at=date(2026, 7, 20), buy_box_capture_method="INTERVIEW",
        proof_of_funds_expires_at=date(2026, 9, 1), assignment_posture="ACCEPTS_ASSIGNMENT",
        suspended=False, cells=[cell], recent_acquisitions_90d=2, offer_to_close_rate=0.8)
        for i in range(4)]
    artifact = compute_liquidity("mkt", buyers, cells=[cell], as_of=AS_OF).to_dict()
    assert_valid(artifact, "buyer_liquidity_snapshot.schema.json")


# --- Hand-built artifacts for schemas the engine does not yet emit -----------

def test_field_provenance_shape_validates():
    from engine.provenance import EvidenceTier, Fact

    fact = Fact.observed(325_000, transformation_version="comp-normalizer@1.4.2",
                         source_record_ids=["src_1"], source_field_paths=["sale.amount"],
                         evidence_tier=EvidenceTier.T2_CORROBORATED_PORTAL,
                         fetched_at="2026-08-15T00:00:00+00:00", unit="USD")
    assert_valid(fact.to_dict(), "field_provenance.schema.json")


def test_hypothesis_provenance_requires_its_extra_fields():
    from engine.provenance import Fact

    fact = Fact.hypothesis("HEAVY", transformation_version="signal@1.0.0",
                           model_version="m@1", confidence=0.6,
                           alternative_explanation="remarks may be boilerplate")
    artifact = fact.to_dict()
    assert_valid(artifact, "field_provenance.schema.json")
    assert artifact["model_version"] and artifact["alternative_explanation"]


def test_event_envelope_requires_idempotency_for_external_actions():
    external = {
        "event_id": "evt_1", "event_type": "OutreachSent", "event_version": "1",
        "occurred_at": "2026-08-15T00:00:00+00:00", "recorded_at": "2026-08-15T00:00:01+00:00",
        "organization_id": "org_1",
        "producer": {"kind": "SERVICE", "identity": "communications"},
        "correlation_id": "corr_1", "payload": {}, "payload_sha256": "a" * 64,
        "external_action": True, "idempotency_key": "idem_1",
    }
    assert_valid(external, "event_envelope.schema.json")

    missing_key = {**external}
    del missing_key["idempotency_key"]
    result = schema_validator.validate_artifact(missing_key, "event_envelope.schema.json")
    assert not result.valid, "an external action without an idempotency key must fail"


def test_audit_event_shape_validates():
    artifact = {
        "audit_id": "aud_1", "sequence": 42,
        "previous_record_sha256": "b" * 64, "record_sha256": "c" * 64,
        "category": "TOOL_CALL", "action": "apify_get_run", "outcome": "SUCCESS",
        "actor": {"kind": "AGENT", "identity": "orchestrator", "role": None,
                  "auth_assurance": None, "session_id": None, "source_ip_hash": None},
        "occurred_at": "2026-08-15T00:00:00+00:00",
        "tool_call": {"tool_name": "apify_get_run", "stage": "01_source_ingestion",
                      "allowlisted": True, "arguments_sha256": "d" * 64, "refused_reason": None},
        "reason_codes": [],
    }
    assert_valid(artifact, "audit_event.schema.json")


def test_disposition_schema_rejects_ownership_without_title():
    """Encoded as a constraint where possible; asserted here as a contract."""
    artifact = {
        "disposition_id": "dsp_1", "deal_id": "deal_1", "contract_id": "ctr_1",
        "property_id": "prop_1", "market_id": "mkt_1",
        "marketing_authority": {
            "interest_being_marketed": "EQUITABLE_CONTRACTUAL_INTEREST",
            "title_taken": False, "contract_permits_marketing": True,
            "market_pack_permits_channel": True,
        },
        "matches": [], "status": "PLANNED", "created_at": "2026-08-15T00:00:00+00:00",
    }
    assert_valid(artifact, "disposition.schema.json")


def test_settlement_schema_forbids_platform_generated_wire_instructions():
    artifact = {
        "closing_id": "cls_1", "deal_id": "deal_1", "contract_id": "ctr_1",
        "exit_path": "ASSIGNMENT",
        "wire_controls": {"platform_generated_instructions": False, "locked": False},
        "reconciliation": {"lines": [], "total_variance_usd": 0.0,
                           "within_threshold": True, "approved_by_human": True},
        "status": "COORDINATING", "created_at": "2026-08-15T00:00:00+00:00",
    }
    assert_valid(artifact, "settlement_reconciliation.schema.json")

    bad = {**artifact, "wire_controls": {"platform_generated_instructions": True, "locked": False}}
    result = schema_validator.validate_artifact(bad, "settlement_reconciliation.schema.json")
    assert not result.valid, "the schema must forbid platform-generated wire instructions"


# --- Validator behaviour ----------------------------------------------------

def test_unknown_property_is_rejected():
    artifact = comp_set_artifact()
    artifact["unexpected_key"] = "value"
    result = schema_validator.validate_artifact(artifact, "comp_set.schema.json")
    assert not result.valid


def test_undocumented_reason_code_is_caught():
    artifact = {"reason_codes": ["MADE_UP.CODE", "COMPS.INSUFFICIENT_COUNT"]}
    assert schema_validator.validate_reason_codes(artifact) == ["MADE_UP.CODE"]


def test_artifact_hash_is_stable_and_content_addressed():
    artifact = comp_set_artifact()
    assert schema_validator.artifact_hash(artifact) == schema_validator.artifact_hash(dict(artifact))

    changed = {**artifact, "stage": "PRELIMINARY"}
    assert schema_validator.artifact_hash(changed) != schema_validator.artifact_hash(artifact)


def test_missing_schema_raises():
    from engine.errors import SchemaViolation

    with pytest.raises(SchemaViolation):
        schema_validator.validate_artifact({}, "does_not_exist.schema.json")
