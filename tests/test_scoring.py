"""Deal scoring and buyer liquidity.

The invariants: gates precede weights and have no override; a missing feature
scores at its worst; a rules-based score is never a probability; and depth is
measured per cell rather than per market.
"""
from __future__ import annotations

from datetime import date

import pytest

from engine import config
from engine.errors import R
from engine.scoring.buyer_liquidity import (
    BuyBoxCell,
    VerifiedBuyer,
    buyer_performance_score,
    cell_for_property,
    compute_liquidity,
    price_band,
)
from engine.errors import is_valid_reason_code
from engine.scoring.deal_score import assert_model_consistent, score_deal

TODAY = date(2026, 8, 15)


# --- Model consistency ------------------------------------------------------
# Each of these fails by producing a plausible number rather than an error, which
# is why they are asserted about the model rather than left to a ranking review.

def test_scoring_model_is_internally_consistent():
    problems = assert_model_consistent()
    assert not problems, problems


def test_every_gate_carries_a_full_reason_code():
    """A bare family name says which department to blame, not what went wrong."""
    for gate in config.deal_score_model()["hard_gates"]:
        code = gate["reason_code"]
        assert is_valid_reason_code(code), f"{gate['id']} carries {code!r}"
        assert "." in code


def test_gate_failures_emit_reason_codes_the_taxonomy_recognizes():
    result = score_deal("p", passing_context(in_approved_footprint=False))
    assert not result.gates_passed
    assert result.reason_codes
    for code in result.reason_codes:
        assert is_valid_reason_code(code), code


def test_feature_weights_total_the_declared_scale():
    """The bands are expressed on this scale; a rebalance that misses one weight
    moves every band without changing a single band definition."""
    model = config.deal_score_model()
    total = sum(f["weight"] for f in model["features"].values())
    assert total == model["weights_total"]


def test_a_perfect_deal_can_reach_the_top_band():
    """If the weights and bands disagree, the top band becomes unreachable."""
    model = config.deal_score_model()
    top = max(float(b["min_score"]) for b in model["bands"])
    assert top <= model["weights_total"]


# --- Artifact identity ------------------------------------------------------

def test_rescoring_the_same_deal_is_idempotent():
    a = score_deal("p", passing_context())
    b = score_deal("p", passing_context())
    assert a.score_id == b.score_id


def test_a_different_outcome_gets_a_different_score_id():
    """Stage 06 scores at UNDERWRITTEN_PRELIM and again at UNDERWRITTEN_FINAL.

    An ID derived from the shape of the context rather than its values made those
    two runs one artifact, so the second silently replaced the first.
    """
    strong = score_deal("p", passing_context())
    weak = score_deal("p", passing_context(
        expected_net_contribution=500, comp_confidence=0.1,
        downside_survival_ratio=0.1, verified_buyer_count=1))
    assert strong.score != weak.score
    assert strong.score_id != weak.score_id


def test_a_gate_failure_and_a_pass_do_not_share_an_id():
    passed = score_deal("p", passing_context())
    blocked = score_deal("p", passing_context(in_approved_footprint=False))
    assert passed.score_id != blocked.score_id


def test_two_properties_do_not_share_an_id():
    a = score_deal("prop_a", passing_context())
    b = score_deal("prop_b", passing_context())
    assert a.score_id != b.score_id


def passing_context(**overrides) -> dict:
    base = dict(
        market_active=True, configuration_hash_matches=True,
        source_permitted_use_decisions=["ALLOW", "ALLOW"],
        property_type_in_scope=True, in_approved_footprint=True,
        identity_confidence=0.95, comp_evidence_passed=True, exit_gates_passed=True,
        verified_buyer_count=4, intended_exit_supported=True,
        any_channel_eligible=True, disclosures_resolved=True,
        distress_overlay_active=False,
        expected_net_contribution=18_000, contract_price=210_000,
        downside_survival_ratio=0.85, comp_confidence=0.80, repair_confidence=0.85,
        buyer_close_performance=0.70, motivation_evidence_quality=0.60,
        open_risk_flag_count=1, evidence_age_days=3,
        extra_review_condition_count=1, required_human_minutes=25,
        # Strategy features. A fully evidenced deal states all four negotiation
        # pillars, rests on comps inside the strict bands, and leaves the end
        # buyer real headroom over the pressure-test floor.
        buyer_net_profit_at_offer=45_000,
        comps_within_strict_bands=4, comp_count=5,
        motivation_pillars_evidenced=4,
        market_regime_approved=True, offer_rule_viable=True,
    )
    base.update(overrides)
    return base


# --- Gates ------------------------------------------------------------------

def test_all_gates_passing_produces_a_score():
    result = score_deal("p", passing_context())
    assert result.gates_passed
    assert 0 <= result.score <= 100
    assert result.band


@pytest.mark.parametrize("field,value,gate", [
    ("market_active", False, "MARKET_INACTIVE"),
    ("configuration_hash_matches", False, "MARKET_INACTIVE"),
    ("source_permitted_use_decisions", ["ALLOW", "DENY"], "SOURCE_RIGHTS_FAILURE"),
    ("source_permitted_use_decisions", [], "SOURCE_RIGHTS_FAILURE"),
    ("property_type_in_scope", False, "PROHIBITED_PROPERTY_TYPE"),
    ("in_approved_footprint", False, "OUT_OF_FOOTPRINT"),
    ("identity_confidence", 0.2, "IDENTITY_UNRESOLVED"),
    ("identity_confidence", None, "IDENTITY_UNRESOLVED"),
    ("comp_evidence_passed", False, "INSUFFICIENT_COMP_EVIDENCE"),
    ("exit_gates_passed", False, "NONVIABLE_ECONOMICS"),
    ("verified_buyer_count", 0, "NO_BUYER_LIQUIDITY"),
    ("verified_buyer_count", None, "NO_BUYER_LIQUIDITY"),
    ("intended_exit_supported", False, "NONASSIGNABLE_INTENDED_EXIT"),
    ("disclosures_resolved", False, "DISCLOSURE_OR_TEMPLATE_FAILURE"),
])
def test_each_gate_blocks_and_suppresses_the_score(field, value, gate):
    result = score_deal("p", passing_context(**{field: value}))
    assert not result.gates_passed
    assert result.score is None, "a gate failure must not produce a score"
    assert result.first_failed_gate == gate


def test_gate_failure_stops_evaluation_of_later_gates():
    result = score_deal("p", passing_context(market_active=False))
    unevaluated = [g for g in result.gates if not g.evaluated]
    assert unevaluated, "later gates should not be evaluated after a failure"


def test_a_gate_failure_is_not_a_low_score():
    """The compliance failure must be visible as a reason code, not buried in a number."""
    result = score_deal("p", passing_context(in_approved_footprint=False))
    assert result.score is None
    assert result.band is None
    assert result.reason_codes


def test_distress_without_a_policy_blocks():
    result = score_deal("p", passing_context(distress_overlay_active=True,
                                             distress_policy_present=False))
    assert not result.gates_passed
    assert result.first_failed_gate == "DISTRESS_OVERLAY_UNRESOLVED"


def test_no_contact_path_blocks():
    result = score_deal("p", passing_context(any_channel_eligible=False,
                                             agent_path_available=False))
    assert result.first_failed_gate == "CONTACT_PROHIBITED"


def test_agent_path_satisfies_the_contact_gate():
    result = score_deal("p", passing_context(any_channel_eligible=False,
                                             agent_path_available=True))
    assert result.gates_passed


def test_an_unimplemented_gate_blocks_rather_than_passing():
    model = config.deal_score_model()
    patched = dict(model)
    patched["hard_gates"] = [{"id": "NOT_IMPLEMENTED_GATE", "reason_code": "DATA_QUALITY.SCHEMA_DRIFT"}]
    result = score_deal("p", passing_context(), model=patched)
    assert not result.gates_passed


# --- Features ---------------------------------------------------------------

def test_missing_features_score_at_their_worst():
    """Imputing a median would systematically promote leads with thin data."""
    full = score_deal("p", passing_context())
    thin = score_deal("p", passing_context(comp_confidence=None, repair_confidence=None))
    assert thin.score < full.score
    assert thin.missing_feature_count == 2
    assert all(f.missing for f in thin.features if f.feature_id in ("comp_confidence", "repair_confidence"))


def test_too_many_missing_features_blocks():
    """The ceiling is policy, so the test reads it rather than hard-coding a count.

    A fixed list of keys silently stops testing the ceiling the moment the
    feature set grows — which is exactly what happened when the strategy
    features were added and this test kept passing five nulls at a ceiling of
    five.
    """
    ceiling = int(config.deal_score_model()["missing_feature_policy"]
                  ["max_missing_features_before_block"])
    nullable = [
        "comp_confidence", "repair_confidence", "buyer_close_performance",
        "motivation_evidence_quality", "downside_survival_ratio",
        "buyer_net_profit_at_offer", "motivation_pillars_evidenced",
        "expected_net_contribution", "evidence_age_days",
    ]
    assert len(nullable) > ceiling, "not enough nullable features to exceed the ceiling"

    context = passing_context()
    for key in nullable[:ceiling]:
        context[key] = None
    assert score_deal("p", context).gates_passed, "at the ceiling must still score"

    context[nullable[ceiling]] = None
    result = score_deal("p", context)
    assert not result.gates_passed
    assert R.MISSING_FEATURE_LIMIT in result.reason_codes


def test_lower_is_better_features_are_inverted():
    fast = score_deal("p", passing_context(required_human_minutes=5))
    slow = score_deal("p", passing_context(required_human_minutes=120))
    assert fast.score > slow.score


def test_fresher_evidence_scores_higher():
    fresh = score_deal("p", passing_context(evidence_age_days=1))
    stale = score_deal("p", passing_context(evidence_age_days=29))
    assert fresh.score > stale.score


def test_every_feature_names_a_deterministic_source():
    result = score_deal("p", passing_context())
    for feature in result.features:
        assert feature.source, f"{feature.feature_id} has no source path"


def test_score_is_decomposable_into_named_features():
    result = score_deal("p", passing_context())
    total = sum(f.weighted_contribution for f in result.features)
    assert abs(total - result.score) < 0.01


def test_score_is_never_presented_as_a_probability():
    result = score_deal("p", passing_context())
    assert result.to_dict()["is_probability"] is False
    assert result.calibrated is False


def test_scoring_is_deterministic():
    a = score_deal("p", passing_context())
    b = score_deal("p", passing_context())
    assert a.score == b.score and a.score_id == b.score_id


def test_bands_are_ordered():
    high = score_deal("p", passing_context(expected_net_contribution=40_000,
                                           downside_survival_ratio=1.0,
                                           comp_confidence=1.0, repair_confidence=1.0,
                                           verified_buyer_count=8, buyer_close_performance=1.0,
                                           motivation_evidence_quality=1.0, open_risk_flag_count=0,
                                           evidence_age_days=0, extra_review_condition_count=0,
                                           required_human_minutes=5))
    low = score_deal("p", passing_context(expected_net_contribution=1_000,
                                          downside_survival_ratio=0.1,
                                          comp_confidence=0.1, repair_confidence=0.1,
                                          verified_buyer_count=1, buyer_close_performance=0.1,
                                          motivation_evidence_quality=0.1, open_risk_flag_count=5,
                                          evidence_age_days=30, extra_review_condition_count=6,
                                          required_human_minutes=120))
    assert high.score > low.score
    assert high.band == "PRIORITY"


# --- Buyer liquidity --------------------------------------------------------

CELL = BuyBoxCell("75201", "SFR_DETACHED", 200_000, 250_000, "MODERATE", "FLIP")


def buyer(i: int, **overrides) -> VerifiedBuyer:
    base = dict(
        buyer_id=f"b{i}", identity_verified=True, contact_permission_recorded=True,
        buy_box_captured_at=date(2026, 7, 20), buy_box_capture_method="INTERVIEW",
        proof_of_funds_expires_at=date(2026, 9, 1), assignment_posture="ACCEPTS_ASSIGNMENT",
        suspended=False, cells=[CELL], recent_acquisitions_90d=2,
        bid_rate=0.5, offer_to_close_rate=0.8, median_days_to_close=14, deposit_reliability=0.9,
    )
    base.update(overrides)
    return VerifiedBuyer(**base)


# --- Concentration ----------------------------------------------------------
# The limit exists to catch a cell whose depth is really one buyer. Deriving the
# percentage from buyer count alone measures nothing and clears the limit exactly
# when it should fire.

def test_concentration_is_measured_from_observed_acquisitions():
    """One buyer taking most of the volume must read as concentrated."""
    buyers = [buyer(0, recent_acquisitions_90d=20), buyer(1, recent_acquisitions_90d=1),
              buyer(2, recent_acquisitions_90d=1), buyer(3, recent_acquisitions_90d=0)]
    cell = compute_liquidity("m", buyers, cells=[CELL], as_of=TODAY).cells[0]
    assert cell.concentration_basis == "OBSERVED_ACQUISITIONS"
    assert cell.concentration_top_buyer_percent > 90
    assert R.CONCENTRATION_LIMIT in cell.block_reason_codes


def test_an_evenly_spread_cell_is_not_flagged():
    buyers = [buyer(i, recent_acquisitions_90d=5) for i in range(4)]
    cell = compute_liquidity("m", buyers, cells=[CELL], as_of=TODAY).cells[0]
    assert cell.concentration_top_buyer_percent == pytest.approx(25.0)
    assert R.CONCENTRATION_LIMIT not in cell.block_reason_codes


def test_skew_and_evenness_do_not_report_the_same_concentration():
    """The defect this replaced: both shapes reported 100/count and looked alike."""
    skewed = compute_liquidity("m", [buyer(0, recent_acquisitions_90d=20)] +
                               [buyer(i, recent_acquisitions_90d=1) for i in range(1, 4)],
                               cells=[CELL], as_of=TODAY).cells[0]
    even = compute_liquidity("m", [buyer(i, recent_acquisitions_90d=5) for i in range(4)],
                             cells=[CELL], as_of=TODAY).cells[0]
    assert skewed.verified_buyer_count == even.verified_buyer_count
    assert skewed.concentration_top_buyer_percent > even.concentration_top_buyer_percent


def test_an_assumed_concentration_says_so():
    """With nothing observed the uniform split is all there is — and it is labelled."""
    buyers = [buyer(i, recent_acquisitions_90d=0, offer_to_close_rate=None) for i in range(4)]
    cell = compute_liquidity("m", buyers, cells=[CELL], as_of=TODAY).cells[0]
    assert cell.concentration_basis == "ASSUMED_UNIFORM_NO_OBSERVED_ACQUISITIONS"


def test_a_single_buyer_cell_is_always_concentrated():
    cell = compute_liquidity("m", [buyer(0)], cells=[CELL], as_of=TODAY).cells[0]
    assert cell.concentration_top_buyer_percent == pytest.approx(100.0)
    assert R.CONCENTRATION_LIMIT in cell.block_reason_codes


def test_an_empty_cell_reports_no_concentration():
    cell = compute_liquidity("m", [buyer(0, suspended=True)], cells=[CELL], as_of=TODAY).cells[0]
    assert cell.concentration_top_buyer_percent is None
    assert cell.concentration_basis == "NO_VERIFIED_BUYERS"


def test_deep_cell_permits_sourcing_and_contracting():
    snapshot = compute_liquidity("m", [buyer(i) for i in range(5)], as_of=TODAY)
    cell = snapshot.cells[0]
    assert cell.level == "DEEP"
    assert cell.sourcing_allowed and cell.contracting_allowed and cell.high_volume_allowed


def test_dry_cell_blocks_sourcing_entirely():
    snapshot = compute_liquidity("m", [buyer(0, suspended=True)], cells=[CELL], as_of=TODAY)
    cell = snapshot.cells[0]
    assert cell.level == "DRY"
    assert not cell.sourcing_allowed and not cell.contracting_allowed
    assert R.DRY_CELL in cell.block_reason_codes


def test_thin_cell_permits_sourcing_but_not_contracting():
    snapshot = compute_liquidity("m", [buyer(i) for i in range(2)], as_of=TODAY)
    cell = snapshot.cells[0]
    assert cell.level == "THIN"
    assert cell.sourcing_allowed and not cell.contracting_allowed
    assert R.BELOW_CONTRACT_THRESHOLD in cell.block_reason_codes


@pytest.mark.parametrize("override", [
    {"suspended": True},
    {"identity_verified": False},
    {"contact_permission_recorded": False},
    {"assignment_posture": "REFUSES_BOTH"},
    {"proof_of_funds_expires_at": None},
    {"proof_of_funds_expires_at": date(2026, 1, 1)},
    {"buy_box_captured_at": date(2026, 1, 1)},
])
def test_each_verification_failure_removes_a_buyer_from_depth(override):
    good = [buyer(i) for i in range(3)]
    bad = good + [buyer(9, **override)]
    with_bad = compute_liquidity("m", bad, cells=[CELL], as_of=TODAY).cells[0]
    assert with_bad.verified_buyer_count == 3
    assert with_bad.unverified_buyer_count == 1


def test_inferred_buy_box_never_counts_toward_depth():
    """An inferred box is a hypothesis about a buyer, not a commitment."""
    snapshot = compute_liquidity(
        "m", [buyer(0, buy_box_capture_method="INFERRED_FROM_PAST_PURCHASES")],
        cells=[CELL], as_of=TODAY)
    assert snapshot.cells[0].verified_buyer_count == 0


def test_stated_only_depth_cannot_earn_a_deep_rating():
    """Buyers describe wider boxes than they buy."""
    stated = [buyer(i, recent_acquisitions_90d=0, offer_to_close_rate=None,
                    bid_rate=None, deposit_reliability=None, median_days_to_close=None)
              for i in range(6)]
    cell = compute_liquidity("m", stated, cells=[CELL], as_of=TODAY).cells[0]
    assert cell.stated_only
    assert cell.level != "DEEP"


def test_observed_behaviour_raises_the_demand_score():
    quiet = compute_liquidity(
        "m", [buyer(i, recent_acquisitions_90d=0, offer_to_close_rate=None) for i in range(4)],
        cells=[CELL], as_of=TODAY).cells[0]
    active = compute_liquidity("m", [buyer(i) for i in range(4)], cells=[CELL], as_of=TODAY).cells[0]
    assert active.demand_score > quiet.demand_score


def test_concentration_is_flagged_when_depth_is_thin():
    cell = compute_liquidity("m", [buyer(0), buyer(1)], cells=[CELL], as_of=TODAY).cells[0]
    assert cell.concentration_top_buyer_percent == 50.0
    assert R.CONCENTRATION_LIMIT in cell.block_reason_codes


def test_liquidity_is_per_cell_not_per_market():
    other = BuyBoxCell("75299", "SFR_DETACHED", 90_000, 140_000, "GUT", "RENTAL")
    snapshot = compute_liquidity("m", [buyer(i) for i in range(5)], cells=[CELL, other], as_of=TODAY)
    assert snapshot.cell_for(CELL.cell_id).level == "DEEP"
    assert snapshot.cell_for(other.cell_id).level == "DRY"


def test_price_band_bucketing_is_stable():
    assert price_band(212_500, 50_000) == (200_000, 250_000)
    assert price_band(250_000, 50_000) == (250_000, 300_000)


def test_cell_for_property_uses_the_configured_band_width():
    cell = cell_for_property(submarket="75201", property_type="SFR_DETACHED",
                             contract_price=212_500, condition_profile="MODERATE", strategy="FLIP")
    assert (cell.price_band_low, cell.price_band_high) == (200_000, 250_000)


def test_snapshot_expires():
    snapshot = compute_liquidity("m", [buyer(0)], cells=[CELL], as_of=TODAY)
    assert snapshot.expires_at and snapshot.expires_at > snapshot.computed_at


# --- Buyer performance ------------------------------------------------------

def test_new_buyer_is_provisional_and_needs_a_backup():
    result = buyer_performance_score({})
    assert result["provisional"]
    assert result["label"] == "UNPROVEN_REQUIRES_BACKUP"
    assert "BACKUP_BUYER_REQUIRED" in result["actions"]


def test_strong_history_scores_above_a_weak_one():
    strong = buyer_performance_score({
        "DEAL_PRESENTED": 20, "RESPONSE_RECEIVED": 18, "OFFER_ACCEPTED": 10,
        "CLOSED": 10, "RETRADE_REQUESTED": 0, "DEPOSIT_FAILED": 0})
    weak = buyer_performance_score({
        "DEAL_PRESENTED": 20, "RESPONSE_RECEIVED": 4, "OFFER_ACCEPTED": 10,
        "CLOSED": 4, "RETRADE_REQUESTED": 6, "DEPOSIT_FAILED": 4})
    assert strong["score"] > weak["score"]


def test_high_deposit_failure_triggers_an_action():
    result = buyer_performance_score({
        "DEAL_PRESENTED": 12, "RESPONSE_RECEIVED": 10, "OFFER_ACCEPTED": 8,
        "CLOSED": 4, "DEPOSIT_FAILED": 4, "RETRADE_REQUESTED": 1})
    assert "REQUIRE_VERIFIED_DEPOSIT_BEFORE_EXCLUSIVITY" in result["actions"]


def test_high_retrade_rate_requires_a_backup_buyer():
    result = buyer_performance_score({
        "DEAL_PRESENTED": 12, "RESPONSE_RECEIVED": 10, "OFFER_ACCEPTED": 8,
        "CLOSED": 6, "RETRADE_REQUESTED": 5, "DEPOSIT_FAILED": 0})
    assert "FLAG_RETRADE_RISK_AND_REQUIRE_BACKUP_BUYER" in result["actions"]


def test_metrics_report_their_denominators():
    result = buyer_performance_score({
        "DEAL_PRESENTED": 10, "RESPONSE_RECEIVED": 5, "OFFER_ACCEPTED": 4, "CLOSED": 2})
    assert result["metrics"]["close_rate"] == 0.5
    assert result["metrics"]["response_rate"] == 0.5


# --- Handoff to the offer discrepancy control -------------------------------
#
# The control fails closed, so a call site that hand-maps these fields wrongly
# produces a blocked offer rather than a bad one. Safe, but it reads as a market
# problem when it is a wiring problem. The adapter is what removes the footgun.

def liquidity_for(count: int):
    return compute_liquidity("mkt", [buyer(i) for i in range(count)],
                             cells=[CELL], as_of=TODAY)


def test_a_deep_cell_becomes_evidence_the_control_accepts():
    from engine.scoring.buyer_liquidity import buyer_pool_for_offer

    evidence = buyer_pool_for_offer(liquidity_for(4), CELL)
    assert evidence.cell_id == CELL.cell_id
    assert evidence.verified_buyer_in_price_band is True
    assert evidence.cell_contracting_allowed is True
    assert len(evidence.verified_buyer_ids) == 4


def test_a_cell_missing_from_the_snapshot_establishes_nothing():
    """Not a degenerate case. A missing cell means the liquidity model never
    looked at this price band, which is exactly what 'nobody checked' means."""
    from engine.scoring.buyer_liquidity import buyer_pool_for_offer

    evidence = buyer_pool_for_offer(liquidity_for(4), "SUB_Z|SFR_DETACHED|900000-950000|GUT|FLIP")
    assert evidence.verified_buyer_in_price_band is None
    assert evidence.cell_level is None
    assert evidence.cell_contracting_allowed is None


def test_a_cell_with_a_buyer_but_no_depth_reports_both_facts():
    """One verified buyer is a buyer in the band and still not a cell you can
    contract in. Collapsing the two into one flag loses the second."""
    from engine.scoring.buyer_liquidity import buyer_pool_for_offer

    evidence = buyer_pool_for_offer(liquidity_for(1), CELL)
    assert evidence.verified_buyer_in_price_band is True
    assert evidence.cell_contracting_allowed is False


def test_the_comp_review_approval_passes_through():
    from engine.scoring.buyer_liquidity import buyer_pool_for_offer

    evidence = buyer_pool_for_offer(liquidity_for(4), CELL,
                                    comp_review_approval_id="apr_1",
                                    comp_review_role="ACQUISITIONS_LEAD")
    assert evidence.comp_review_approval_id == "apr_1"
    assert evidence.comp_review_role == "ACQUISITIONS_LEAD"


def test_the_snapshot_the_gate_and_the_offer_compose():
    """End to end: liquidity snapshot -> evidence -> priced offer -> deliverable.
    Each piece is tested alone; this is the wiring between them."""
    from engine.scoring.buyer_liquidity import buyer_pool_for_offer
    from engine.underwriting.offer_model import compute_offer, require_offer_deliverable
    from engine.underwriting.repair import strategy_offer_estimate

    repair_model = dict(config.repair_model())
    repair_model["local_cost_index"] = {"value": 1.0, "source": "local", "approved_by": "ops"}
    estimate = strategy_offer_estimate("p", "COSMETIC", 1500, model=repair_model)

    deep = compute_offer("p", arv=300_000, sqft_estimate=estimate, regime="STANDARD",
                         stage="FINAL", buyer_pool=buyer_pool_for_offer(liquidity_for(4), CELL))
    assert deep.discrepancy_control.status == "PASSED"
    assert require_offer_deliverable(deep) is None

    dry = compute_offer("p", arv=300_000, sqft_estimate=estimate, regime="STANDARD",
                        stage="FINAL", buyer_pool=buyer_pool_for_offer(liquidity_for(0), CELL))
    assert dry.discrepancy_control.status == "BLOCKED"
    assert R.DRY_CELL in dry.reason_codes
    assert require_offer_deliverable(dry).status == "blocked"
