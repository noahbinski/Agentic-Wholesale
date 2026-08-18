"""Incomplete data must not stop a good deal.

Real listings are missing fields constantly — no lot size, no year built, no
bathroom count, no interior photos. Plenty of those properties are still worth
buying, and a system that refuses to evaluate them is useless in the market it
was built for.

The rule this file holds: **absent data lowers confidence and blocks the
irreversible act. It never removes a property from the pipeline.**

That distinction is the whole design. "Absence is never permission" means absent
data may not be read as a favourable value — it does not mean absent data is a
refusal to work. The audit that produced these tests tightened several fail-open
paths, and this file exists so that tightening cannot drift into fail-shut.
"""
from __future__ import annotations

from datetime import date

from engine import config
from engine.underwriting.comps import CompCandidate, Subject, select_comps
from engine.underwriting.exits import ExitInputs, analyze_exits
from engine.underwriting.repair import ScopeItem, estimate_repair
from engine.scoring.deal_score import score_deal

AS_OF = date(2026, 8, 15)


def sparse_subject() -> Subject:
    """A real listing: living area and beds known, everything else absent."""
    return Subject(property_id="sparse", property_type="SFR_DETACHED",
                   living_area_sqft=1450, lot_area_sqft=None, bedrooms=3,
                   bathrooms=None, year_built=None)


def comp(i: int, *, thin: bool) -> CompCandidate:
    fields = dict(
        candidate_id=f"c{i}", source_record_ids=[f"s{i}"],
        sold_price=298_000 + i * 5_000, sold_date=date(2026, 6, 1),
        property_type="SFR_DETACHED", living_area_sqft=1400 + i * 40,
        distance_miles=0.4 + i * 0.1, arms_length=True,
        verification_state="CORROBORATED",
    )
    if not thin:
        fields.update(lot_area_sqft=7000, bedrooms=3, bathrooms=2, year_built=1975)
    return CompCandidate(**fields)


def sparse_comp_set():
    return select_comps(sparse_subject(),
                        [comp(i, thin=(i % 2 == 0)) for i in range(6)], as_of=AS_OF)


def thin_evidence_repair():
    return estimate_repair("sparse", "MODERATE", [
        ScopeItem("ROOF_REPLACE", 16, "EXTERIOR_PHOTOS_ONLY"),
        ScopeItem("HVAC_REPLACE", 1, "LISTING_REMARKS_ONLY"),
        ScopeItem("KITCHEN_FULL", 1, "LISTING_REMARKS_ONLY"),
    ])


def sparse_analysis():
    comps, repair = sparse_comp_set(), thin_evidence_repair()
    return comps, repair, analyze_exits(ExitInputs(
        property_id="sparse",
        arv_low=comps.valuation_low, arv_base=comps.valuation_base,
        arv_high=comps.valuation_high,
        rehab_low=repair.total_low, rehab_base=repair.total_base,
        rehab_high=repair.total_high,
        verified_buyer_in_band=True, comp_confidence=comps.confidence,
        rehab_binding_eligible=repair.binding_offer_eligible,
    ))


# --- Each stage produces a usable answer ------------------------------------

DATA_QUALITY_EXCLUSIONS = {
    "COMP_MISSING_REQUIRED_FIELD", "COMP_SIZE_OUT_OF_TOLERANCE",
    "COMP_LOT_OUT_OF_TOLERANCE", "COMP_AGE_OUT_OF_TOLERANCE",
    "COMP_BED_BATH_OUT_OF_TOLERANCE", "COMP_CONDITION_UNKNOWN_AND_OUTLIER",
}


def test_comps_with_missing_attributes_still_produce_a_valuation():
    result = sparse_comp_set()
    assert result.evidence_passed, result.evidence_failures
    assert result.valuation_base and result.valuation_base > 0
    dropped = [c.exclusion_reason_code for c in result.candidates if not c.included]
    assert not (set(dropped) & DATA_QUALITY_EXCLUSIONS), (
        f"a comp was excluded for thin data rather than ranked down: {dropped}"
    )


def test_thin_comps_are_ranked_lower_but_not_dropped():
    """Thin comps rank below complete ones and lose the last seat, in that order.

    The policy uses at most five comps, so a sixth is dropped whatever its
    quality. What must not happen is a thin comp being dropped *because* it is
    thin — that is the difference between a ranking and a filter, and only the
    ranking degrades gracefully.
    """
    result = sparse_comp_set()
    thin = [c for c in result.candidates if c.candidate_id in {"c0", "c2", "c4"}]
    full = [c for c in result.candidates if c.candidate_id in {"c1", "c3", "c5"}]
    assert max(c.similarity_score for c in thin) <= max(c.similarity_score for c in full)

    for candidate in thin:
        assert candidate.included or candidate.exclusion_reason_code == "COMP_BEYOND_MAX_COUNT", (
            f"{candidate.candidate_id} was filtered out, not ranked out: "
            f"{candidate.exclusion_reason_code}"
        )
    assert any(c.included for c in thin), "every thin comp lost its seat"


def test_repair_with_thin_evidence_still_produces_a_number():
    estimate = thin_evidence_repair()
    assert estimate.total_base > 0
    assert estimate.confidence is not None and estimate.confidence > 0
    # Thin evidence widens the range rather than refusing to answer.
    assert estimate.total_high > estimate.total_base > estimate.total_low


def test_thin_evidence_blocks_only_the_binding_offer():
    estimate = thin_evidence_repair()
    assert not estimate.binding_offer_eligible
    assert estimate.binding_offer_block_reasons
    assert estimate.missing_information, "the operator must be told what would resolve it"


def test_exit_economics_run_on_a_sparse_property():
    _, _, analysis = sparse_analysis()
    assert analysis.gates_passed, analysis.gate_failures
    assert analysis.offer_ceiling > 0
    assert analysis.expected_fee and analysis.expected_fee > 0


def test_a_sparse_property_reaches_the_operator_queue():
    """The end-to-end guarantee. A good deal with gaps is still a good deal."""
    comps, repair, analysis = sparse_analysis()
    score = score_deal("sparse", dict(
        market_active=True, configuration_hash_matches=True,
        source_permitted_use_decisions=["ALLOW"], property_type_in_scope=True,
        in_approved_footprint=True, identity_confidence=0.88,
        comp_evidence_passed=comps.evidence_passed, exit_gates_passed=analysis.gates_passed,
        verified_buyer_count=4, intended_exit_supported=True,
        any_channel_eligible=True, disclosures_resolved=True, distress_overlay_active=False,
        expected_net_contribution=analysis.expected_fee, contract_price=analysis.offer_ceiling,
        downside_survival_ratio=analysis.downside_survival_ratio,
        comp_confidence=comps.confidence, repair_confidence=repair.confidence,
        # Genuinely unknown early in a deal's life.
        buyer_close_performance=None, motivation_evidence_quality=None,
        open_risk_flag_count=1, evidence_age_days=4,
        extra_review_condition_count=0, required_human_minutes=25,
    ))
    assert score.gates_passed, [g.detail for g in score.gates if not g.passed]
    assert score.score is not None and score.score > 0
    assert score.band is not None and score.queue_action is not None
    assert score.missing_feature_count > 0, "the scenario is meant to have gaps"


def test_missing_features_are_flagged_rather_than_imputed():
    """Scored at worst and counted — never filled in with a favourable guess."""
    context = dict(
        market_active=True, configuration_hash_matches=True,
        source_permitted_use_decisions=["ALLOW"], property_type_in_scope=True,
        in_approved_footprint=True, identity_confidence=0.9, comp_evidence_passed=True,
        exit_gates_passed=True, verified_buyer_count=4, intended_exit_supported=True,
        any_channel_eligible=True, disclosures_resolved=True, distress_overlay_active=False,
        expected_net_contribution=15_000, contract_price=200_000,
        downside_survival_ratio=0.8, comp_confidence=0.8, repair_confidence=0.7,
        buyer_close_performance=0.7, motivation_evidence_quality=0.6,
        open_risk_flag_count=1, evidence_age_days=4,
        extra_review_condition_count=0, required_human_minutes=25,
        buyer_net_profit_at_offer=42_000,
        comps_within_strict_bands=3, comp_count=5,
        motivation_pillars_evidenced=3,
    )
    complete = score_deal("p", context)
    gapped = score_deal("p", {**context, "buyer_close_performance": None,
                              "motivation_evidence_quality": None})
    assert gapped.gates_passed, "two missing features must not block"
    assert gapped.missing_feature_count == 2
    assert gapped.score < complete.score, "a gap lowers the score, it does not raise it"


def test_the_missing_feature_ceiling_tolerates_normal_gaps():
    """The block threshold must sit above the number of fields a real listing lacks."""
    policy = config.deal_score_model()["missing_feature_policy"]
    assert policy["max_missing_features_before_block"] >= 3
    assert policy["action"] == "SCORE_AS_WORST_AND_FLAG"


# --- The opposite failure: nonsense accepted --------------------------------
# Tightening for absent data must not distract from the other direction. A scope
# priced in the wrong unit produces a confident, enormous number that reads as a
# bad deal rather than as bad input.

def test_a_unit_error_is_flagged_rather_than_read_as_a_bad_deal():
    """ROOF_REPLACE is priced per SQUARE (100 sqft). Entering square feet is a
    hundredfold error, and it used to pass through silently."""
    model = dict(config.repair_model())
    model["local_cost_index"] = {"value": 1.0, "source": "local", "approved_by": "ops"}
    estimate = estimate_repair(
        "p", "MODERATE", [ScopeItem("ROOF_REPLACE", 1400, "CONTRACTOR_WRITTEN_BID")],
        arv=310_000, model=model,
    )
    assert not estimate.binding_offer_eligible
    assert any("IMPLAUSIBLE" in w for w in estimate.warnings)
    assert any("plausibility ceiling" in b for b in estimate.binding_offer_block_reasons)


def test_a_genuinely_expensive_rehab_is_not_flagged():
    """The ceiling is loose on purpose — a real gut must not be second-guessed."""
    model = dict(config.repair_model())
    model["local_cost_index"] = {"value": 1.0, "source": "local", "approved_by": "ops"}
    estimate = estimate_repair(
        "p", "HEAVY",
        [ScopeItem("ROOF_REPLACE", 16, "CONTRACTOR_WRITTEN_BID"),
         ScopeItem("KITCHEN_FULL", 1, "CONTRACTOR_WRITTEN_BID"),
         ScopeItem("HVAC_REPLACE", 1, "CONTRACTOR_WRITTEN_BID")],
        arv=310_000, model=model,
    )
    assert estimate.binding_offer_eligible, estimate.binding_offer_block_reasons


def test_an_unknown_arv_yields_no_plausibility_opinion():
    """Absent ARV means no view on plausibility — not a refusal to estimate."""
    model = dict(config.repair_model())
    model["local_cost_index"] = {"value": 1.0, "source": "local", "approved_by": "ops"}
    estimate = estimate_repair(
        "p", "MODERATE", [ScopeItem("ROOF_REPLACE", 16, "CONTRACTOR_WRITTEN_BID")],
        model=model,
    )
    assert estimate.total_base > 0
    assert estimate.binding_offer_eligible
