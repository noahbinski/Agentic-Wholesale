"""Underwriting: comps, repair, and exit economics.

The properties being protected: failure is a valid output, adjustments cannot
rescue a bad comp set, contingency tracks evidence, and the assignment fee is a
residual rather than an input.
"""
from __future__ import annotations

from datetime import date

import pytest

from engine import config
from engine.errors import ConfigError, R
from engine.underwriting import cost_model
from engine.underwriting.comps import (
    BASE_METHODS, ZERO_WEIGHT_FALLBACKS, CompCandidate, Subject,
    _weighted_mean, _weighted_median, resolve_base_method, select_comps,
)
from engine.underwriting.exits import ExitInputs, analyze_exits, _flip_buyer_mao, _rental_buyer_mao
from engine.underwriting.repair import ScopeItem, estimate_repair, screening_band

AS_OF = date(2026, 8, 15)


def subject(**overrides) -> Subject:
    base = dict(property_id="prop_subject", property_type="SFR_DETACHED",
                living_area_sqft=1500, lot_area_sqft=7000, bedrooms=3, bathrooms=2, year_built=1975)
    base.update(overrides)
    return Subject(**base)


def comp(i: int, **overrides) -> CompCandidate:
    base = dict(
        candidate_id=f"c{i}", source_record_ids=[f"src{i}"], property_id=f"p{i}",
        sold_price=300_000 + i * 4_000, sold_date=date(2026, 6, 1),
        property_type="SFR_DETACHED", living_area_sqft=1500, lot_area_sqft=7000,
        bedrooms=3, bathrooms=2, year_built=1975, distance_miles=0.5,
        arms_length=True, concessions_known=True, verification_state="CORROBORATED",
        # A clean comp is a renovated top-of-market sale. ARV is a renovated
        # value, so a fixture representing good evidence has to say so.
        renovation_grade="RENOVATED_FULL", same_submarket=True,
    )
    base.update(overrides)
    return CompCandidate(**base)


# --- Comp selection ---------------------------------------------------------

def test_clean_set_passes_and_produces_a_range():
    result = select_comps(subject(), [comp(i) for i in range(5)], stage="FINAL", as_of=AS_OF)
    assert result.evidence_passed
    assert len(result.included) == 5
    assert result.valuation_low <= result.valuation_base <= result.valuation_high
    assert result.valuation_conservative <= result.valuation_base


def test_too_few_comps_blocks_rather_than_widening():
    result = select_comps(subject(), [comp(0), comp(1)], stage="FINAL", as_of=AS_OF)
    assert not result.evidence_passed
    assert R.INSUFFICIENT_COUNT in result.reason_codes
    assert result.valuation_base is None
    assert result.stop is not None and result.stop.status == "blocked"


def test_every_excluded_candidate_carries_a_reason_code():
    candidates = [comp(i) for i in range(4)] + [
        comp(9, property_type="CONDO"),
        comp(10, arms_length=False),
        comp(11, sold_date=date(2023, 1, 1)),
        comp(12, distance_miles=50),
    ]
    result = select_comps(subject(), candidates, stage="FINAL", as_of=AS_OF)
    for candidate in result.candidates:
        if not candidate.included:
            assert candidate.exclusion_reason_code, f"{candidate.candidate_id} has no reason"


def test_property_type_mismatch_is_excluded():
    result = select_comps(subject(), [comp(i) for i in range(4)] + [comp(9, property_type="CONDO")],
                          stage="FINAL", as_of=AS_OF)
    dropped = next(c for c in result.candidates if c.candidate_id == "c9")
    assert dropped.exclusion_reason_code == "COMP_PROPERTY_TYPE_MISMATCH"


def test_ambiguous_property_type_cannot_be_a_comp():
    result = select_comps(subject(), [comp(i) for i in range(4)] +
                          [comp(9, property_type="SMALL_MULTIFAMILY_AMBIGUOUS")],
                          stage="FINAL", as_of=AS_OF)
    dropped = next(c for c in result.candidates if c.candidate_id == "c9")
    assert not dropped.included


def test_non_arms_length_is_excluded():
    result = select_comps(subject(), [comp(i) for i in range(4)] +
                          [comp(9, transaction_type="FORECLOSURE_TRUSTEE_SALE")],
                          stage="FINAL", as_of=AS_OF)
    dropped = next(c for c in result.candidates if c.candidate_id == "c9")
    assert dropped.exclusion_reason_code == "COMP_NOT_ARMS_LENGTH"


def test_uncorroborated_sold_record_blocked_at_final_but_allowed_preliminary():
    candidates = [comp(i, verification_state="CANDIDATE_ONLY") for i in range(5)]

    final = select_comps(subject(), candidates, stage="FINAL", as_of=AS_OF)
    assert not final.evidence_passed
    assert all(c.exclusion_reason_code == "COMP_UNCORROBORATED_SOLD_RECORD"
               for c in final.candidates if not c.included)

    preliminary = select_comps(subject(), [comp(i, verification_state="CANDIDATE_ONLY") for i in range(5)],
                               stage="PRELIMINARY", as_of=AS_OF)
    assert preliminary.evidence_passed
    assert preliminary.confidence < final_confidence_ceiling()


def final_confidence_ceiling() -> float:
    return 0.8


def test_contradicted_sold_evidence_is_always_excluded():
    result = select_comps(subject(), [comp(i) for i in range(4)] +
                          [comp(9, verification_state="CONTRADICTED")],
                          stage="FINAL", as_of=AS_OF)
    dropped = next(c for c in result.candidates if c.candidate_id == "c9")
    assert dropped.exclusion_reason_code == "COMP_SOURCE_CONFLICT_UNRESOLVED"


def test_duplicate_sale_from_two_sources_counts_once():
    duplicate = comp(1, candidate_id="c1_dup", source_record_ids=["src_other"])
    result = select_comps(subject(), [comp(i) for i in range(5)] + [duplicate],
                          stage="FINAL", as_of=AS_OF)
    ids = {c.candidate_id for c in result.included}
    assert not ({"c1", "c1_dup"} <= ids), "the same sale was counted twice"


def test_subject_cannot_be_its_own_comp():
    result = select_comps(subject(), [comp(i) for i in range(4)] +
                          [comp(9, property_id="prop_subject")], stage="FINAL", as_of=AS_OF)
    dropped = next(c for c in result.candidates if c.candidate_id == "c9")
    assert dropped.exclusion_reason_code == "COMP_DUPLICATE_OF_SUBJECT"


def test_high_dispersion_blocks():
    wild = [comp(0, sold_price=150_000), comp(1, sold_price=200_000),
            comp(2, sold_price=400_000), comp(3, sold_price=600_000),
            comp(4, sold_price=300_000)]
    result = select_comps(subject(), wild, stage="FINAL", as_of=AS_OF)
    assert not result.evidence_passed
    assert R.DISPERSION_EXCEEDED in result.reason_codes


def test_adjustment_ceiling_cannot_rescue_a_comp():
    from engine.underwriting.comps import Adjustment

    over = comp(9)
    over.adjustments = [Adjustment(kind="CONDITION", amount_usd=90_000, basis="test")]
    result = select_comps(subject(), [comp(i) for i in range(4)] + [over], stage="FINAL", as_of=AS_OF)
    dropped = next(c for c in result.candidates if c.candidate_id == "c9")
    assert dropped.exclusion_reason_code == "COMP_ADJUSTMENT_CEILING_EXCEEDED"


def test_unknown_concessions_reduce_confidence():
    known = select_comps(subject(), [comp(i) for i in range(5)], stage="FINAL", as_of=AS_OF)
    unknown = select_comps(subject(), [comp(i, concessions_known=False) for i in range(5)],
                           stage="FINAL", as_of=AS_OF)
    assert unknown.confidence < known.confidence


def test_comp_selection_is_deterministic():
    a = select_comps(subject(), [comp(i) for i in range(5)], stage="FINAL", as_of=AS_OF)
    b = select_comps(subject(), [comp(i) for i in range(5)], stage="FINAL", as_of=AS_OF)
    assert a.valuation_base == b.valuation_base
    assert a.comp_set_id == b.comp_set_id


def test_conservative_case_is_used_for_the_offer_ceiling():
    result = select_comps(subject(), [comp(i) for i in range(5)], stage="FINAL", as_of=AS_OF)
    assert result.valuation_conservative < result.valuation_base


# --- Repair -----------------------------------------------------------------

def test_screening_band_can_never_support_a_binding_offer():
    estimate = screening_band("prop_1", "MODERATE", 1500)
    assert estimate.estimate_kind == "SCREENING_BAND"
    assert estimate.binding_offer_eligible is False
    assert R.SCREENING_BAND_NOT_VALID_FOR_OFFER in estimate.reason_codes


def test_screening_band_scales_with_condition():
    cosmetic = screening_band("p", "COSMETIC", 1500).total_base
    gut = screening_band("p", "GUT", 1500).total_base
    assert gut > cosmetic * 3


def full_scope() -> list[ScopeItem]:
    return [
        ScopeItem("ROOF_REPLACE", 18, "INSPECTION_REPORT"),
        ScopeItem("KITCHEN_FULL", 1, "INSPECTION_REPORT"),
        ScopeItem("INTERIOR_PAINT", 1500, "INSPECTION_REPORT"),
        ScopeItem("FLOORING_LVP", 1500, "INSPECTION_REPORT"),
    ]


def test_component_scope_produces_a_range():
    estimate = estimate_repair("p", "MODERATE", full_scope())
    assert estimate.total_low < estimate.total_base < estimate.total_high
    assert estimate.estimate_kind == "COMPONENT_SCOPE"


def test_contingency_is_inversely_proportional_to_evidence():
    strong = estimate_repair("p", "MODERATE",
                             [ScopeItem("ROOF_REPLACE", 18, "CONTRACTOR_WRITTEN_BID")])
    weak = estimate_repair("p", "MODERATE",
                          [ScopeItem("ROOF_REPLACE", 18, "NO_EVIDENCE")])
    assert weak.markups["contingency_percent"] > strong.markups["contingency_percent"]
    assert weak.total_base > strong.total_base
    assert weak.confidence < strong.confidence


def test_evidence_tier_is_weighted_by_dollar_exposure():
    """An inspection covering the roof says nothing about the kitchen."""
    mixed = estimate_repair("p", "MODERATE", [
        ScopeItem("ROOF_REPLACE", 1, "INSPECTION_REPORT"),      # small exposure, strong evidence
        ScopeItem("KITCHEN_FULL", 2, "NO_EVIDENCE"),            # large exposure, no evidence
    ])
    assert mixed.overall_evidence_tier != "INSPECTION_REPORT"


def test_unknown_condition_blocks_a_binding_offer():
    estimate = estimate_repair("p", "UNKNOWN", full_scope())
    assert not estimate.binding_offer_eligible
    assert R.CONDITION_UNKNOWN in estimate.reason_codes


def test_structural_scope_requires_a_professional_opinion():
    without = estimate_repair("p", "STRUCTURAL",
                              [ScopeItem("FOUNDATION_REPAIR", 1, "INSPECTION_REPORT")])
    assert R.STRUCTURAL_OPINION_REQUIRED in without.reason_codes

    with_opinion = estimate_repair("p", "HEAVY",
                                   [ScopeItem("FOUNDATION_REPAIR", 1, "INSPECTION_REPORT")],
                                   professional_opinion_id="eng_001")
    assert R.STRUCTURAL_OPINION_REQUIRED not in with_opinion.reason_codes


def test_placeholder_costs_block_binding_offers():
    """The shipped cost book is uncalibrated and must not support an offer."""
    estimate = estimate_repair("p", "MODERATE", full_scope())
    assert not estimate.binding_offer_eligible
    assert R.PLACEHOLDER_COSTS_NOT_CALIBRATED in estimate.reason_codes


def test_calibrated_costs_allow_a_binding_offer():
    model = dict(config.repair_model())
    model["local_cost_index"] = {"value": 1.05, "source": "local bids", "approved_by": "ops"}
    estimate = estimate_repair("p", "MODERATE", full_scope(), model=model)
    assert estimate.binding_offer_eligible, estimate.binding_offer_block_reasons


def test_condition_factors_increase_cost():
    plain = estimate_repair("p", "MODERATE", full_scope())
    hard = estimate_repair("p", "MODERATE", full_scope(),
                           condition_factors=["NO_INTERIOR_ACCESS", "OCCUPIED_TENANT"])
    assert hard.total_base > plain.total_base


def test_missing_information_is_ranked():
    estimate = estimate_repair("p", "MODERATE",
                               [ScopeItem("KITCHEN_FULL", 1, "LISTING_REMARKS_ONLY")])
    assert estimate.missing_information
    assert any(m["impact"] == "DECISIVE" for m in estimate.missing_information)


# --- Repair: unpriceable scope and artifact identity ------------------------

def calibrated_model() -> dict:
    model = dict(config.repair_model())
    model["local_cost_index"] = {"value": 1.0, "source": "local bids", "approved_by": "ops"}
    return model


def test_an_unknown_component_is_not_priced_at_zero():
    """Dropping unpriceable work lowers the repair total, which raises the offer.

    Unknown scope is the one direction this model must never fail toward.
    """
    model = calibrated_model()
    clean = estimate_repair("p", "MODERATE",
                            [ScopeItem("ROOF_REPLACE", 300, "CONTRACTOR_WRITTEN_BID")],
                            model=model)
    with_unknown = estimate_repair(
        "p", "MODERATE",
        [ScopeItem("ROOF_REPLACE", 300, "CONTRACTOR_WRITTEN_BID"),
         ScopeItem("FOUNDATION_UNDERPINNING_MAJOR", 1, "NO_EVIDENCE")],
        model=model,
    )
    assert clean.binding_offer_eligible
    assert not with_unknown.binding_offer_eligible
    assert R.COMPONENT_NOT_IN_CATALOG in with_unknown.reason_codes
    assert "FOUNDATION_UNDERPINNING_MAJOR" in " ".join(with_unknown.binding_offer_block_reasons)


def test_an_unrecognized_evidence_tier_is_reported_not_silently_downgraded():
    """It ranks as NO_EVIDENCE, which is safe — but a typo should not read as a
    deliberate statement about how little is known."""
    estimate = estimate_repair("p", "MODERATE",
                               [ScopeItem("ROOF_REPLACE", 300, "CONTRACTOR_BID")],
                               model=calibrated_model())
    assert R.EVIDENCE_TIER_UNRECOGNIZED in estimate.reason_codes
    assert any("CONTRACTOR_BID" in w for w in estimate.warnings)


def test_repair_estimates_of_different_size_do_not_share_an_id():
    model = calibrated_model()
    small = estimate_repair("p", "MODERATE",
                            [ScopeItem("ROOF_REPLACE", 10, "CONTRACTOR_WRITTEN_BID")], model=model)
    large = estimate_repair("p", "MODERATE",
                            [ScopeItem("ROOF_REPLACE", 300, "CONTRACTOR_WRITTEN_BID")], model=model)
    assert large.total_base > small.total_base * 10
    assert small.estimate_id != large.estimate_id


def test_new_evidence_produces_a_new_estimate_id():
    """A contractor bid replacing a guess swings the total by tens of percent."""
    model = calibrated_model()
    guessed = estimate_repair("p", "MODERATE",
                              [ScopeItem("ROOF_REPLACE", 300, "NO_EVIDENCE")], model=model)
    bid = estimate_repair("p", "MODERATE",
                          [ScopeItem("ROOF_REPLACE", 300, "CONTRACTOR_WRITTEN_BID")], model=model)
    assert guessed.total_base != bid.total_base
    assert guessed.estimate_id != bid.estimate_id


def test_re_estimating_identical_scope_is_idempotent():
    model = calibrated_model()
    a = estimate_repair("p", "MODERATE",
                        [ScopeItem("ROOF_REPLACE", 300, "CONTRACTOR_WRITTEN_BID")], model=model)
    b = estimate_repair("p", "MODERATE",
                        [ScopeItem("ROOF_REPLACE", 300, "CONTRACTOR_WRITTEN_BID")], model=model)
    assert a.estimate_id == b.estimate_id


# --- Comp similarity --------------------------------------------------------
# Similarity only ranks; it never excludes. But ranking decides which comps carry
# the valuation, so a scoring quirk here reaches the offer.

def test_similarity_is_pinned_to_the_as_of_date():
    """An analysis given an as-of date must replay to the same numbers later.

    The hard filters already used `as_of`; the similarity term and the recorded
    sale age read the wall clock, so the same call drifted a little every day.
    """
    candidates = [comp(i) for i in range(5)]
    june = select_comps(subject(), candidates, as_of=date(2026, 6, 15)).to_dict()
    july = select_comps(subject(), [comp(i) for i in range(5)],
                        as_of=date(2026, 7, 15)).to_dict()
    assert june["candidates"][0]["sale_age_months"] != july["candidates"][0]["sale_age_months"]
    assert june["candidates"][0]["similarity_score"] != july["candidates"][0]["similarity_score"]


def test_recorded_sale_age_reflects_the_analysis_date_not_serialization_time():
    artifact = select_comps(subject(), [comp(i) for i in range(5)], as_of=AS_OF).to_dict()
    for entry in artifact["candidates"]:
        assert entry["sale_age_months"] == pytest.approx(2.46, abs=0.05)


def test_an_excluded_candidate_still_reports_the_age_that_excluded_it():
    stale = comp(0, sold_date=date(2020, 1, 1))
    artifact = select_comps(subject(), [stale] + [comp(i) for i in range(1, 5)],
                            as_of=AS_OF).to_dict()
    entry = next(c for c in artifact["candidates"] if c["candidate_id"] == "c0")
    assert entry["sale_age_months"] > 60
    assert entry["exclusion_reason_code"] == "COMP_SALE_TOO_OLD"


def test_a_thin_candidate_does_not_outrank_a_fully_described_one():
    """Averaging over known dimensions alone rewards ignorance.

    One attribute that happens to match exactly used to average to 1.0 and beat a
    comp that matched closely on six — the same trap the deal-score model refuses
    when it declines to impute a missing feature to a favourable value.
    """
    thin = comp(0, living_area_sqft=1500, lot_area_sqft=None, bedrooms=None,
                bathrooms=None, year_built=None, distance_miles=None)
    full = comp(1, living_area_sqft=1560, lot_area_sqft=7300, bedrooms=3,
                bathrooms=2, year_built=1972, distance_miles=0.4)
    result = select_comps(subject(), [thin, full] + [comp(i) for i in range(2, 6)],
                          as_of=AS_OF)
    scores = {c.candidate_id: c.similarity_score for c in result.candidates}
    assert scores["c1"] > scores["c0"]


def test_completeness_penalty_never_excludes_on_its_own():
    """Ranking low is not the same as being dropped; exclusion needs a reason code."""
    thin = comp(0, lot_area_sqft=None, bedrooms=None, bathrooms=None, year_built=None)
    result = select_comps(subject(), [thin] + [comp(i) for i in range(1, 5)], as_of=AS_OF)
    entry = next(c for c in result.candidates if c.candidate_id == "c0")
    assert entry.included
    assert entry.exclusion_reason_code is None


def test_more_complete_evidence_scores_at_least_as_well():
    """Adding a known attribute that matches must never lower the score."""
    sparse = comp(0, year_built=None)
    complete = comp(1, year_built=subject().year_built)
    result = select_comps(subject(), [sparse, complete] + [comp(i) for i in range(2, 6)],
                          as_of=AS_OF)
    scores = {c.candidate_id: c.similarity_score for c in result.candidates}
    assert scores["c1"] >= scores["c0"]


# --- Exit economics ---------------------------------------------------------

def base_inputs(**overrides) -> ExitInputs:
    data = dict(property_id="p", arv_low=290_000, arv_base=300_000, arv_high=315_000,
                rehab_low=35_000, rehab_base=45_000, rehab_high=60_000,
                verified_buyer_in_band=True, comp_confidence=0.8)
    data.update(overrides)
    return ExitInputs(**data)


def test_buyer_mao_is_computed_before_the_wholesaler_price():
    analysis = analyze_exits(base_inputs())
    for scenario in analysis.scenarios:
        assert scenario.max_contract_price < scenario.buyer_mao


def test_assignment_fee_is_a_residual_not_an_add_on():
    """Raising the target fee lowers the contract price; it never raises it."""
    models = config.exit_models()
    low_fee = dict(models)
    low_fee["wholesaler"] = {**models["wholesaler"],
                             "target_assignment_fee": {"method": "X", "percent_of_arv": 1.0,
                                                       "dollar_floor": 1000, "dollar_ceiling": None}}
    high_fee = dict(models)
    high_fee["wholesaler"] = {**models["wholesaler"],
                              "target_assignment_fee": {"method": "X", "percent_of_arv": 8.0,
                                                        "dollar_floor": 1000, "dollar_ceiling": None}}
    a = analyze_exits(base_inputs(), models=low_fee)
    b = analyze_exits(base_inputs(), models=high_fee)
    assert b.offer_ceiling < a.offer_ceiling


def shipped_cost_model():
    return cost_model.build_cost_model(config.exit_models(), config.transaction_costs())


def test_financing_is_sized_on_the_resulting_price():
    """The loan is sized on the price being solved for, not a fixed share of ARV."""
    models = config.exit_models()
    cm = shipped_cost_model()
    cheap = _flip_buyer_mao(300_000, 10_000, models=models, cost_model=cm, holding_months=6)
    heavy = _flip_buyer_mao(300_000, 120_000, models=models, cost_model=cm, holding_months=6)
    assert heavy["financing_cost"] > 0 and cheap["financing_cost"] > 0
    assert heavy["buyer_mao"] < cheap["buyer_mao"]


def _brute_force_mao(arv, rehab, models, cm, months, iterations=400):
    """Independent fixed-point solve of the same equation, for checking the closed form.

    Deliberately naive and slow. Its only job is to be obviously correct.
    """
    flip = models["flip_buyer"]
    financing = flip["financing"]
    ltc = financing["ltc_percent"] / 100
    rate = financing["annual_rate_percent"] / 100
    points = financing["points_percent"] / 100
    holding = arv * cm.holding_monthly_percent_of_arv / 100 * months
    resale = arv * cm.resale_percent_of_arv / 100
    profit = max(arv * flip["target_profit"]["percent_of_arv"] / 100,
                 flip["target_profit"]["dollar_floor"])
    reserve = rehab * flip["uncertainty_reserve"]["percent_of_rehab"] / 100

    purchase = 0.0
    for _ in range(iterations):
        drawn = (purchase + rehab) * ltc
        financing_cost = drawn * rate * (months / 12) + drawn * points
        acquisition = purchase * cm.acquisition_percent_of_purchase / 100 + cm.acquisition_fixed_usd
        purchase = arv - rehab - holding - financing_cost - acquisition - resale - profit - reserve
    return purchase


@pytest.mark.parametrize("arv,rehab,months", [
    (300_000, 10_000, 6),
    (300_000, 120_000, 6),    # heavy rehab: where the old 0.7 x ARV seed went wrong
    (180_000, 65_000, 8),
    (450_000, 5_000, 4),
    (150_000, 200_000, 6),    # underwater: MAO is negative and must stay negative
])
def test_closed_form_mao_matches_an_independent_solve(arv, rehab, months):
    models = config.exit_models()
    cm = shipped_cost_model()
    result = _flip_buyer_mao(arv, rehab, models=models, cost_model=cm, holding_months=months)
    assert abs(result["buyer_mao"] - _brute_force_mao(arv, rehab, models, cm, months)) < 1.0


def test_reported_components_reconstruct_the_mao():
    """A reviewer recomputing the artifact's own numbers must land back on the MAO."""
    models = config.exit_models()
    cm = shipped_cost_model()
    arv, rehab = 300_000, 45_000
    r = _flip_buyer_mao(arv, rehab, models=models, cost_model=cm, holding_months=6)
    rebuilt = (arv - rehab - r["holding_cost"] - r["financing_cost"]
               - r["buyer_acquisition_cost"] - r["buyer_resale_cost"]
               - r["buyer_target_profit"] - r["uncertainty_reserve"])
    assert abs(rebuilt - r["buyer_mao"]) < 0.01


# --- Buyer cost model -------------------------------------------------------

def test_resale_itemization_reconciles_with_the_declared_percentage():
    line = next(l for l in shipped_cost_model().reconciliation
                if l.category == "buyer_resale_percent_of_arv")
    assert line.agrees, line.to_dict()


def test_holding_itemization_does_not_reconcile_and_says_so():
    """The shipped line items total less than the declared rate. That must be visible."""
    cm = shipped_cost_model()
    line = next(l for l in cm.reconciliation if l.category == "buyer_holding_monthly_percent_of_arv")
    assert not line.agrees
    assert line.basis == "DECLARED_HIGHER"
    assert R.COST_MODEL_UNRECONCILED in cm.binding_offer_block_reasons


def test_disagreement_resolves_to_the_more_conservative_figure():
    """The higher cost wins, so an unreconciled book never raises the offer."""
    for line in shipped_cost_model().reconciliation:
        assert line.resolved_percent == max(line.itemized_percent, line.declared_percent)


def test_origination_points_are_not_charged_twice():
    """Points are charged on the drawn loan; the acquisition roll-up must skip them."""
    costs = config.transaction_costs()
    acquisition = costs["buyer_acquisition"]
    assert acquisition["lender_origination_points_computed_separately"] is True
    rolled_up = cost_model.sum_percent_lines(acquisition)
    assert rolled_up == pytest.approx(
        sum(v for k, v in acquisition.items()
            if k.endswith("_percent") and k != "lender_origination_points_percent")
    )


def test_fixed_dollar_line_items_are_added_not_compared():
    """Junk fees, survey, and inspection have no counterpart in the rolled-up percent."""
    cm = shipped_cost_model()
    assert cm.acquisition_fixed_usd > 0
    with_fixed = _flip_buyer_mao(300_000, 45_000, models=config.exit_models(),
                                 cost_model=cm, holding_months=6)
    free = cost_model.build_cost_model(
        config.exit_models(),
        {**config.transaction_costs(), "buyer_acquisition": {"title_and_settlement_percent": 0.9}},
    )
    without_fixed = _flip_buyer_mao(300_000, 45_000, models=config.exit_models(),
                                    cost_model=free, holding_months=6)
    assert without_fixed["buyer_mao"] > with_fixed["buyer_mao"]


def test_shipped_cost_book_is_not_eligible_for_a_binding_offer():
    cm = shipped_cost_model()
    assert not cm.confirmed_by_title_partner
    assert not cm.binding_offer_eligible
    assert R.COSTS_NOT_CONFIRMED_BY_TITLE_PARTNER in cm.binding_offer_block_reasons


def test_a_confirmed_and_reconciled_book_is_eligible():
    """What a title partner's confirmed schedule would look like: totals that agree."""
    costs = dict(config.transaction_costs())
    costs["confirmed_by_title_partner"] = True
    costs["buyer_acquisition"] = {"title_and_settlement_percent": 2.0}
    costs["buyer_holding_monthly"] = {"property_tax_percent": 0.55}
    costs["buyer_resale"] = {"listing_commission_percent": 8.0}
    cm = cost_model.build_cost_model(config.exit_models(), costs)
    assert cm.binding_offer_eligible, cm.binding_offer_block_reasons


def test_unconfirmed_costs_block_a_final_underwriting():
    analysis = analyze_exits(base_inputs(), stage="FINAL")
    assert not analysis.gates_passed
    assert R.COSTS_NOT_CONFIRMED_BY_TITLE_PARTNER in analysis.reason_codes


def test_preliminary_underwriting_still_runs_on_an_unconfirmed_book():
    """Ranking may proceed on placeholder costs; only a binding offer may not."""
    analysis = analyze_exits(base_inputs(), stage="PRELIMINARY")
    assert R.COSTS_NOT_CONFIRMED_BY_TITLE_PARTNER not in analysis.reason_codes
    assert analysis.offer_ceiling > 0


def test_artifact_records_the_cost_file_it_actually_read():
    """Provenance names transaction_costs.yaml, so the engine must really consume it."""
    artifact = analyze_exits(base_inputs()).to_dict()
    recorded = artifact["inputs"]["transaction_costs"]
    assert recorded["transaction_costs_version"].startswith("_config/underwriting/transaction_costs.yaml@")
    assert artifact["inputs"]["transaction_costs_version"] == recorded["transaction_costs_version"]
    assert recorded["resolved"]["holding_monthly_percent_of_arv"] > 0
    assert any(line["basis"] != "AGREED" for line in recorded["reconciliation"])


def test_changing_a_line_item_changes_the_offer():
    """The itemization is load-bearing, not decoration."""
    costs = dict(config.transaction_costs())
    costs["buyer_resale"] = {**costs["buyer_resale"], "listing_commission_percent": 20.0}
    cheap = analyze_exits(base_inputs())
    dear = analyze_exits(base_inputs(), costs=costs)
    assert dear.offer_ceiling < cheap.offer_ceiling


def test_rental_model_takes_the_lowest_of_three_ceilings():
    result = _rental_buyer_mao(2_200, 40_000, models=config.exit_models())
    values = [result["rental_cap_rate_value"], result["rental_debt_capacity_value"],
              result["rental_target_return_value"]]
    assert result["buyer_mao"] == min(values)


def test_negative_economics_fail_the_gates():
    analysis = analyze_exits(base_inputs(rehab_base=250_000, rehab_low=240_000, rehab_high=280_000),
                             stage="FINAL")
    assert not analysis.gates_passed
    assert analysis.stop is not None


def test_no_verified_buyer_fails_the_gates():
    analysis = analyze_exits(base_inputs(verified_buyer_in_band=False), stage="FINAL")
    assert not analysis.gates_passed
    assert R.DRY_CELL in analysis.reason_codes


def test_low_comp_confidence_fails_the_gates():
    analysis = analyze_exits(base_inputs(comp_confidence=0.2), stage="FINAL")
    assert not analysis.gates_passed
    assert R.INSUFFICIENT_CORROBORATION in analysis.reason_codes


def test_ineligible_repair_estimate_blocks_a_final_underwriting():
    analysis = analyze_exits(base_inputs(rehab_binding_eligible=False), stage="FINAL")
    assert not analysis.gates_passed


def test_sensitivity_runs_every_configured_case():
    analysis = analyze_exits(base_inputs())
    configured = {c["name"] for c in config.exit_models()["sensitivity_cases"]}
    assert {s.case_name for s in analysis.sensitivity} == configured


def test_combined_downside_is_evaluated():
    analysis = analyze_exits(base_inputs())
    assert any(s.case_name == "COMBINED_DOWNSIDE" for s in analysis.sensitivity)


def test_controlling_exit_is_the_most_conservative():
    analysis = analyze_exits(base_inputs())
    prices = {}
    for scenario in analysis.scenarios:
        prices.setdefault(scenario.exit, []).append(scenario.max_contract_price)
    controlling_max = max(prices[analysis.controlling_exit])
    for exit_path, values in prices.items():
        if exit_path != analysis.controlling_exit:
            assert controlling_max <= max(values) + 1e-6


def test_offer_ceiling_is_rounded_to_policy():
    analysis = analyze_exits(base_inputs())
    nearest = config.exit_models()["global_rules"]["round_offer_to_nearest_usd"]
    assert analysis.offer_ceiling % nearest == 0


def test_analysis_is_deterministic():
    a = analyze_exits(base_inputs())
    b = analyze_exits(base_inputs())
    assert a.offer_ceiling == b.offer_ceiling
    assert a.analysis_id == b.analysis_id


# --- The declared base method is the arithmetic that runs -------------------
#
# comp_policy.yaml once labelled the base SIMILARITY_WEIGHTED_MEDIAN while the
# engine computed a similarity-weighted mean, and nothing read the label so
# nothing noticed. These assertions are what makes the label load-bearing.

def _weighted_base(prices: list[float], weights: list[float]) -> float:
    return sum(p * w for p, w in zip(prices, weights)) / sum(weights)


def test_the_declared_base_method_is_one_the_engine_implements():
    declared, fallback = resolve_base_method()
    assert declared in BASE_METHODS
    assert fallback in ZERO_WEIGHT_FALLBACKS
    assert declared == config.comp_policy()["valuation_output"]["base_method"]


def test_the_shipped_policy_declares_the_weighted_mean():
    assert config.comp_policy()["valuation_output"]["base_method"] == "SIMILARITY_WEIGHTED_MEAN"


def test_the_base_is_the_similarity_weighted_mean_of_the_included_comps():
    """Computed independently from the artifact, not read back out of it."""
    result = select_comps(subject(), [comp(i) for i in range(5)], stage="FINAL", as_of=AS_OF)
    included = result.included
    prices = [c.adjusted_price for c in included]
    weights = [c.similarity_score or 0.5 for c in included]
    rounding = int(config.comp_policy()["valuation_output"]["round_to_nearest_usd"])
    expected = round(_weighted_base(prices, weights) / rounding) * rounding
    assert result.valuation_base == pytest.approx(expected)


def test_the_artifact_records_the_base_method_it_used():
    """A past valuation can be replayed only if it says how it was combined."""
    artifact = select_comps(subject(), [comp(i) for i in range(5)],
                            stage="FINAL", as_of=AS_OF).to_dict()
    assert artifact["valuation"]["base_method"] == "SIMILARITY_WEIGHTED_MEAN"
    assert artifact["valuation"]["method"] == config.comp_policy()["valuation_output"]["method"]


def test_an_unimplemented_base_method_is_refused_rather_than_defaulted():
    """Silently falling back to the mean is how the label drifted in the first
    place. A policy naming an arithmetic this engine does not have is a defect."""
    policy = dict(config.comp_policy())
    policy["valuation_output"] = dict(policy["valuation_output"],
                                      base_method="TRIMMED_HARMONIC_WHATEVER")
    with pytest.raises(ConfigError) as caught:
        select_comps(subject(), [comp(i) for i in range(5)], stage="FINAL",
                     as_of=AS_OF, policy=policy)
    assert "TRIMMED_HARMONIC_WHATEVER" in str(caught.value)


def test_an_unimplemented_zero_weight_fallback_is_refused_too():
    policy = dict(config.comp_policy())
    policy["valuation_output"] = dict(policy["valuation_output"],
                                      base_method_fallback="FIRST_ONE_WE_SAW")
    with pytest.raises(ConfigError):
        select_comps(subject(), [comp(i) for i in range(5)], stage="FINAL",
                     as_of=AS_OF, policy=policy)


def test_the_weighted_median_is_a_policy_choice_not_a_code_change():
    """The stricter posture stays available to an operator who wants it."""
    policy = dict(config.comp_policy())
    policy["valuation_output"] = dict(policy["valuation_output"],
                                      base_method="SIMILARITY_WEIGHTED_MEDIAN")
    result = select_comps(subject(), [comp(i) for i in range(5)], stage="FINAL",
                          as_of=AS_OF, policy=policy)
    assert result.base_method == "SIMILARITY_WEIGHTED_MEDIAN"
    assert result.valuation_base is not None


def test_the_weighted_median_ignores_an_outlier_the_mean_absorbs():
    """The two methods are genuinely different arithmetic, which is why naming
    the wrong one was a defect rather than a typo."""
    prices = [100.0, 110.0, 120.0, 130.0, 1000.0]
    weights = [1.0, 1.0, 1.0, 1.0, 1.0]
    assert _weighted_median(prices, weights) == 120.0
    assert _weighted_mean(prices, weights) > 200.0


def test_the_weighted_median_follows_the_weight_not_the_count():
    prices = [100.0, 200.0, 300.0]
    assert _weighted_median(prices, [1.0, 1.0, 1.0]) == 200.0
    assert _weighted_median(prices, [10.0, 1.0, 1.0]) == 100.0


def test_a_zero_weight_set_falls_back_to_the_named_method():
    """Every comp scoring zero similarity leaves nothing to weight by."""
    prices = [100.0, 300.0, 200.0]
    fallback = ZERO_WEIGHT_FALLBACKS[resolve_base_method()[1]]
    assert fallback(prices) == 200.0


def test_doctor_reports_a_base_method_it_cannot_honour(monkeypatch, capsys):
    """The check exists so the defect surfaces at `doctor`, before a deal is
    priced -- not on the first valuation that happens to run."""
    import json as _json
    from argparse import Namespace

    from engine import cli

    broken = dict(config.comp_policy())
    broken["valuation_output"] = dict(broken["valuation_output"], base_method="NOT_A_METHOD")
    monkeypatch.setattr(config, "comp_policy", lambda: broken)

    assert cli.cmd_doctor(Namespace()) != 0
    report = _json.loads(capsys.readouterr().out)
    assert report["ok"] is False
    failed = [f for f in report["findings"] if f["check"] == "comp_base_method"]
    assert failed and failed[0]["severity"] == "ERROR"
    assert "NOT_A_METHOD" in failed[0]["detail"]
