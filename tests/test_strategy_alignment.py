"""The acquisition method's numbers, pinned to their canonical homes.

`docs/STRATEGY_ALIGNMENT.md` is the prose version of this file. Prose drifts
from configuration silently; this does not. Each value below is stated in the
method, and a change to either side has to be deliberate enough to update a test.

The behavioural half — how the comp discipline acts on a real set — is here too,
because a band written into a file and never enforced is documentation, not a
rule.
"""
from __future__ import annotations

from datetime import date

import pytest

from engine import config
from engine.errors import R
from engine.underwriting.comps import CompCandidate, Subject, select_comps

AS_OF = date(2026, 8, 15)


# --- The stated values ------------------------------------------------------

def test_comp_bands_are_the_stated_ones():
    strict = config.comp_policy()["strict_bands"]
    assert strict["radius_miles"] == 0.5
    assert strict["sale_age_days"] == 90
    assert strict["living_area_sqft_percent"] == 15
    assert strict["bedrooms_delta"] == 0
    assert strict["bathrooms_delta"] == 0


def test_a_shifting_rate_market_shortens_the_comp_window():
    by_regime = config.comp_policy()["strict_bands"]["sale_age_days_by_regime"]
    assert 30 <= by_regime["VOLATILE_RATES"] <= 60
    assert by_regime["STANDARD"] == 90


def test_the_comp_count_is_three_to_five():
    counts = config.comp_policy()["comp_count"]
    assert counts["target_min"] == 3
    assert counts["target_max"] == 5
    assert counts["max_comps_used"] == 5


def test_rehab_multipliers_are_twenty_five_and_fifty():
    rates = config.repair_model()["strategy_multipliers"]["usd_per_sqft"]
    assert rates["COSMETIC"] == 25.00
    assert rates["GUT_OR_STRUCTURAL"] == 50.00


def test_discount_factors_are_the_stated_ones():
    regimes = config.offer_model()["discount_factor"]["regimes"]
    assert regimes["STANDARD"]["value"] == 0.70
    assert regimes["COLD_OR_DECLINING"]["value"] == 0.65
    hot_range = config.offer_model()["discount_factor"]["hot_market_range"]
    assert hot_range["min"] == 0.75 and hot_range["max"] == 0.80
    assert hot_range["min"] <= regimes["HOT_TIER_1"]["value"] <= hot_range["max"]


def test_the_fee_band_and_buyer_floor_are_the_stated_ones():
    model = config.offer_model()
    fee = model["desired_wholesale_fee"]
    assert fee["minimum_usd"] == 10_000
    assert fee["maximum_usd"] == 25_000
    assert fee["minimum_usd"] <= fee["target_usd"] <= fee["maximum_usd"]
    assert model["buyer_pressure_test"]["minimum_buyer_net_profit_usd"] == 30_000


def test_contract_terms_are_the_stated_ones():
    terms = config.deal_terms()
    inspection = terms["inspection_contingency"]
    assert inspection["minimum_days"] == 14
    assert inspection["maximum_days"] == 30
    assert inspection["minimum_days"] <= inspection["target_days"] <= inspection["maximum_days"]
    assert inspection["cancellation_notice_lead_days"] >= 2      # 48 hours

    seller_emd = terms["seller_side_earnest_money"]
    assert seller_emd["minimum_usd"] == 100
    assert seller_emd["maximum_usd"] == 500
    assert seller_emd["operator_may_hold_funds"] is False

    deposit = terms["assignee_deposit"]
    assert deposit["minimum_usd"] == 2_500
    assert deposit["target_usd"] == 5_000
    assert deposit["percent_of_purchase_price_alternative"] == 10
    assert deposit["non_refundable"] is True


def test_the_offer_rule_is_the_stated_five_steps():
    actions = [s["action"] for s in config.offer_model()["sequence"]]
    assert actions == [
        "BASELINE_ARV_DERIVATION",
        "DISCOUNT_FACTOR_SELECTION",
        "REPAIR_COST_DEDUCTION",
        "WHOLESALE_FEE_DEDUCTION",
        "BUYER_PRESSURE_TEST",
    ]


# --- Values that must not drift apart ---------------------------------------

def test_the_repair_multiplier_window_is_inside_the_inspection_band():
    """A per-sqft estimate is covered by the contingency it demands. Demanding
    less than the contract policy's own minimum would leave a gap."""
    required = config.repair_model()["strategy_multipliers"]["requires_inspection_contingency_days"]
    assert required >= config.deal_terms()["inspection_contingency"]["minimum_days"]


def test_the_buyer_floor_matches_the_flip_profit_floor():
    """The pressure test and the exit model must agree on what a buyer needs.
    Two different floors would mean a deal that passes one and fails the other
    with no way to tell which is authoritative."""
    pressure_floor = config.offer_model()["buyer_pressure_test"]["minimum_buyer_net_profit_usd"]
    flip_floor = config.exit_models()["flip_buyer"]["target_profit"]["dollar_floor"]
    assert pressure_floor == flip_floor


def test_the_minimum_fee_is_reachable_within_the_target_band():
    offer = config.offer_model()["desired_wholesale_fee"]
    exits = config.exit_models()["wholesaler"]
    assert exits["minimum_acceptable_fee_usd"] <= offer["minimum_usd"]


def test_creative_finance_stays_blocked_until_counsel_certifies_a_lane():
    pivot = config.offer_model()["creative_finance_pivot"]
    assert pivot["detection_enabled"] is True
    assert pivot["execution_enabled"] is False
    prohibited = set(config.exit_models()["global_rules"]["prohibited_structures"])
    assert {"SUBJECT_TO", "SELLER_FINANCE_SERVICING"} <= prohibited


# --- The comp discipline, acting on a real set ------------------------------

def subject(**overrides) -> Subject:
    base = dict(property_id="subj", property_type="SFR_DETACHED", living_area_sqft=1500,
                lot_area_sqft=7000, bedrooms=3, bathrooms=2, year_built=1975)
    base.update(overrides)
    return Subject(**base)


def comp(i: int, **overrides) -> CompCandidate:
    base = dict(
        candidate_id=f"c{i}", source_record_ids=[f"s{i}"], property_id=f"p{i}",
        sold_price=300_000 + i * 3_000, sold_date=date(2026, 6, 15),
        property_type="SFR_DETACHED", living_area_sqft=1500, lot_area_sqft=7000,
        bedrooms=3, bathrooms=2, year_built=1975, distance_miles=0.3,
        arms_length=True, concessions_known=True, verification_state="CORROBORATED",
        renovation_grade="RENOVATED_FULL", same_submarket=True,
    )
    base.update(overrides)
    return CompCandidate(**base)


def test_a_comp_inside_every_band_is_marked_compliant():
    result = select_comps(subject(), [comp(i) for i in range(4)], as_of=AS_OF)
    assert all(c.within_strict_bands for c in result.included)


@pytest.mark.parametrize("field,value,expected_failure", [
    ("distance_miles", 0.8, "mi beyond"),
    ("sold_date", date(2026, 1, 5), "beyond"),
    ("living_area_sqft", 1900, "living area beyond"),
    ("bedrooms", 4, "bedrooms differ"),
    ("bathrooms", 3, "bathrooms differ"),
    ("same_submarket", False, "different submarket"),
])
def test_each_band_is_actually_enforced(field, value, expected_failure):
    """One parametrized case per band. A band nobody checks is a comment."""
    result = select_comps(subject(), [comp(0, **{field: value})], as_of=AS_OF)
    candidate = result.candidates[0]
    assert candidate.within_strict_bands is False
    assert any(expected_failure in f for f in candidate.strict_band_failures)


def test_a_comp_outside_the_bands_is_ranked_down_not_excluded():
    """The discipline is a count requirement, not an admission filter. Hard
    exclusion at half a mile starves a slow submarket."""
    close, far = comp(0), comp(1, distance_miles=0.9)
    result = select_comps(subject(), [close, far], as_of=AS_OF)
    assert all(c.included for c in result.candidates)
    assert result.candidates[1].similarity_score < result.candidates[0].similarity_score


def test_final_underwriting_requires_comps_inside_the_bands():
    distant = [comp(i, distance_miles=1.4) for i in range(5)]
    result = select_comps(subject(), distant, stage="FINAL", as_of=AS_OF)
    assert not result.evidence_passed
    assert R.STRICT_BAND_COMPLIANCE_FAILED in result.reason_codes


def test_a_distressed_sale_is_not_arv_evidence():
    """It is a comp for what the property is worth today. Including one drags
    ARV toward the as-is value that the repair deduction removes again."""
    result = select_comps(
        subject(), [comp(0, renovation_grade="DISTRESSED_OR_TEARDOWN")], as_of=AS_OF,
    )
    candidate = result.candidates[0]
    assert not candidate.included
    assert candidate.exclusion_reason_code == "COMP_CONDITION_GRADE_EXCLUDED"


def test_a_renovated_comp_outranks_a_dated_one():
    renovated, dated = comp(0), comp(1, renovation_grade="ORIGINAL_DATED")
    result = select_comps(subject(), [renovated, dated], as_of=AS_OF)
    assert result.candidates[1].similarity_score < result.candidates[0].similarity_score


def test_unknown_grade_ranks_between_partial_and_dated_never_at_renovated():
    weights = config.comp_policy()["renovation_grade"]["similarity_weight_by_grade"]
    assert weights["ORIGINAL_DATED"] < weights["UNKNOWN"] < weights["UPDATED_PARTIAL"]
    assert weights["UNKNOWN"] < weights["RENOVATED_FULL"]


def test_final_underwriting_requires_renovated_evidence():
    dated = [comp(i, renovation_grade="ORIGINAL_DATED") for i in range(5)]
    result = select_comps(subject(), dated, stage="FINAL", as_of=AS_OF)
    assert not result.evidence_passed
    assert R.RENOVATED_GRADE_EVIDENCE_MISSING in result.reason_codes


def test_preliminary_underwriting_does_not_require_renovated_evidence():
    """Ranking a lead is not pricing an offer. Blocking here kills the funnel
    over a field that is rarely structured in source data."""
    dated = [comp(i, renovation_grade="ORIGINAL_DATED") for i in range(4)]
    result = select_comps(subject(), dated, as_of=AS_OF)
    assert result.evidence_passed, result.evidence_failures
    assert result.valuation_base


def test_a_thin_strict_band_set_lowers_confidence_rather_than_blocking():
    close = [comp(0)]
    far = [comp(i, distance_miles=0.9) for i in range(1, 4)]
    thin = select_comps(subject(), close + far, as_of=AS_OF)
    full = select_comps(subject(), [comp(i) for i in range(4)], as_of=AS_OF)
    assert thin.evidence_passed
    assert thin.confidence < full.confidence


def test_only_the_best_five_comps_are_used():
    result = select_comps(subject(), [comp(i) for i in range(8)], as_of=AS_OF)
    assert len(result.included) == 5
    surplus = [c for c in result.candidates if not c.included]
    assert all(c.exclusion_reason_code == "COMP_BEYOND_MAX_COUNT" for c in surplus)


def test_comp_selection_is_stable_across_input_order():
    """Ties break on candidate id, so the same eight comps yield the same five
    however the source happened to order them."""
    candidates = [comp(i) for i in range(8)]
    forward = select_comps(subject(), candidates, as_of=AS_OF)
    backward = select_comps(subject(), [comp(i) for i in reversed(range(8))], as_of=AS_OF)
    assert ({c.candidate_id for c in forward.included}
            == {c.candidate_id for c in backward.included})
