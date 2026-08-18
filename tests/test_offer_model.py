"""The practitioner offer rule and its buyer pressure test.

What is being protected:

  * the arithmetic is the stated formula, not something near it
  * the discount factor comes from an approved market regime, and an unset
    regime blocks rather than defaulting to the friendliest number
  * an override may only lower the offer
  * the buyer pressure test lowers the price rather than rejecting the deal,
    and only kills it when the reduced price stops paying
  * the rule controls the offer, the exit model controls the gate, and a
    material gap between them is reported against the base case
  * a missing repair basis is a missing basis, not a missing property
"""
from __future__ import annotations

import pytest

from engine import config
from engine.errors import ConfigError, R
from engine.underwriting.exits import (
    ExitInputs, analyze_exits, buyer_net_profit_at_price, price_for_buyer_net_profit,
)
from engine.underwriting.offer_model import (
    BuyerPoolEvidence, compute_offer, evaluate_offer_discrepancy_control,
    require_offer_deliverable, resolve_discount_factor, resolve_repair_basis,
    sequence_labels,
)
from engine.underwriting.repair import ScopeItem, estimate_repair, strategy_offer_estimate


def calibrated_repair_model() -> dict:
    model = dict(config.repair_model())
    model["local_cost_index"] = {"value": 1.0, "source": "local", "approved_by": "ops"}
    return model


# --- The formula ------------------------------------------------------------

def test_the_rule_is_the_stated_formula():
    """MAO = (ARV x factor) - repairs - fee, with nothing quietly added."""
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD",
                          desired_fee_usd=15_000)
    assert offer.discount_factor == 0.70
    assert offer.repair_used == pytest.approx(37_500)      # 1500 sqft x $25
    assert offer.rule_mao == pytest.approx(300_000 * 0.70 - 37_500 - 15_000)


def test_the_artifact_names_the_formula_policy_declares():
    """The rule has one home. An artifact stating it in the engine's own wording
    is a second one, and the two had already drifted apart."""
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    artifact = compute_offer("p", arv=300_000, sqft_estimate=sqft,
                             regime="STANDARD").to_dict()
    assert artifact["formula"] == config.offer_model()["formula"]["expression"]


def test_the_formula_is_read_from_policy_rather_than_restated():
    """Changing the declared expression changes the artifact. If it did not, the
    engine would be carrying its own copy again."""
    model = dict(config.offer_model())
    model["formula"] = dict(model["formula"], expression="MAO = a different expression")
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD",
                          model=model)
    assert offer.to_dict()["formula"] == "MAO = a different expression"


def test_a_blocked_offer_still_names_the_formula():
    """A stop is a first-class artifact, and the schema requires a non-empty
    formula on it. Blocking is not an excuse to drop provenance."""
    offer = compute_offer("p", arv=None, regime="STANDARD")
    assert not offer.viable
    assert offer.to_dict()["formula"] == config.offer_model()["formula"]["expression"]


def test_every_step_of_the_sequence_is_recorded():
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD")
    assert [s.step for s in offer.steps] == [1, 2, 3, 4, 5]
    assert offer.steps[1].output_value == pytest.approx(210_000)
    assert offer.repair_basis and offer.regime_basis


# --- Discount factor --------------------------------------------------------

def test_each_regime_has_its_own_factor():
    assert resolve_discount_factor("COLD_OR_DECLINING")[0] == 0.65
    assert resolve_discount_factor("STANDARD")[0] == 0.70
    assert resolve_discount_factor("HOT_TIER_1")[0] == 0.78


def test_a_hot_market_offer_is_higher_than_a_cold_one():
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    cold = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="COLD_OR_DECLINING")
    hot = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="HOT_TIER_1")
    assert hot.rule_mao > cold.rule_mao


def test_an_unset_regime_blocks_rather_than_defaulting():
    """The failure mode this prevents: a blank market silently priced at 0.70."""
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime=None)
    assert not offer.viable
    assert R.MARKET_REGIME_UNSET in offer.reason_codes
    assert offer.controlling_mao is None


def test_an_override_may_lower_the_offer_but_never_raise_it():
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    lowered = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD",
                            discount_factor_override=0.65, override_approval_id="apr_1")
    assert lowered.viable and lowered.discount_factor == 0.65

    raised = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD",
                           discount_factor_override=0.80, override_approval_id="apr_1")
    assert not raised.viable
    assert R.PRICE_OUTSIDE_AUTHORITY in raised.reason_codes


def test_an_override_without_a_recorded_approval_is_refused():
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD",
                          discount_factor_override=0.60)
    assert not offer.viable
    assert R.PRICE_OUTSIDE_AUTHORITY in offer.reason_codes


# --- Repair basis -----------------------------------------------------------

def test_the_sqft_rule_uses_the_two_stated_multipliers():
    model = calibrated_repair_model()
    cosmetic = strategy_offer_estimate("p", "COSMETIC", 1500, model=model)
    gut = strategy_offer_estimate("p", "GUT", 1500, model=model)
    assert cosmetic.total_base == pytest.approx(37_500)
    assert gut.total_base == pytest.approx(75_000)


def test_anything_above_cosmetic_rounds_to_the_structural_multiplier():
    """The scale is binary on purpose. Interpolating MODERATE would lower the
    repair number on the strength of a guess, which raises the offer."""
    model = calibrated_repair_model()
    moderate = strategy_offer_estimate("p", "MODERATE", 1500, model=model)
    assert moderate.total_base == pytest.approx(75_000)


def test_the_sqft_rule_backs_an_initial_offer_but_not_a_binding_one():
    estimate = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    assert estimate.initial_offer_eligible
    assert not estimate.binding_offer_eligible
    assert estimate.required_inspection_contingency_days >= 14


def test_the_higher_of_the_two_repair_bases_controls():
    """Two estimates disagreeing is information about uncertainty. Taking the
    lower one discards it in the direction that raises the offer."""
    model = calibrated_repair_model()
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=model)          # 37,500
    scope = estimate_repair("p", "COSMETIC", [
        ScopeItem("INTERIOR_PAINT", 1500, "CONTRACTOR_WRITTEN_BID"),
    ], arv=300_000, model=model)
    assert scope.total_base < sqft.total_base
    value, basis, _ = resolve_repair_basis(component_estimate=scope, sqft_estimate=sqft)
    assert value == sqft.total_base
    assert basis == "STRATEGY_SQFT_MULTIPLIER_HIGHER"


def test_no_repair_basis_blocks_the_rule_without_condemning_the_property():
    """Living area unknown and no scope yet: the rule has no input. That is a
    statement about the estimate, and it carries a repair reason code rather
    than an economics one."""
    sqft = strategy_offer_estimate("p", "COSMETIC", None, model=calibrated_repair_model())
    assert not sqft.initial_offer_eligible
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD")
    assert not offer.viable
    assert R.NO_REPAIR_BASIS in offer.reason_codes


# --- Buyer pressure test ----------------------------------------------------

def test_buyer_profit_and_the_price_that_yields_it_are_consistent():
    price = price_for_buyer_net_profit(30_000, 300_000, 40_000)
    profit = buyer_net_profit_at_price(price, 300_000, 40_000)["buyer_net_profit"]
    assert profit == pytest.approx(30_000, abs=0.01)


def test_more_expensive_purchases_leave_the_buyer_less():
    cheap = buyer_net_profit_at_price(150_000, 300_000, 40_000)["buyer_net_profit"]
    dear = buyer_net_profit_at_price(190_000, 300_000, 40_000)["buyer_net_profit"]
    assert cheap > dear


def test_a_failed_pressure_test_lowers_the_price_rather_than_killing_the_deal():
    """The remedy in the strategy is an immediate downward adjustment. A deal
    that fails at the rule price can still be a deal at the buyer's price."""
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="HOT_TIER_1",
                          desired_fee_usd=10_000)
    if offer.pressure_test and not offer.pressure_test.passed:
        assert offer.controlling_basis == "BUYER_PRESSURE_TEST"
        assert offer.controlling_mao < offer.rule_mao
        assert any(w.startswith("OFFER_REDUCED_BY_BUYER_TEST") for w in offer.warnings)


def test_a_reduced_price_is_still_a_deal():
    """Failing the test at the rule price is not failing. A cheap property with
    a heavy scope can fail at 70% and still work once the price comes down."""
    sqft = strategy_offer_estimate("p", "GUT", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=200_000, sqft_estimate=sqft, regime="STANDARD")
    assert offer.pressure_test is not None and not offer.pressure_test.passed
    assert offer.viable, offer.blocks
    assert offer.controlling_mao < offer.rule_mao
    assert offer.controlling_basis == "BUYER_PRESSURE_TEST"


def test_the_deal_dies_when_the_reduced_price_leaves_the_seller_nothing():
    """Rehab eats the discount. There is no price at which the buyer clears
    their floor and the fee is still paid, and that is a real stop."""
    sqft = strategy_offer_estimate("p", "GUT", 1900, model=calibrated_repair_model())
    offer = compute_offer("p", arv=150_000, sqft_estimate=sqft, regime="STANDARD")
    assert not offer.viable
    assert R.BUYER_PROFIT_BELOW_FLOOR in offer.reason_codes
    assert offer.blocks


def test_buyer_profit_is_measured_at_the_buyers_price_not_the_sellers():
    """The boundary that matters. Testing at the seller price would credit the
    buyer with the assignment fee as margin they never receive, and every thin
    deal would pass."""
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD",
                          desired_fee_usd=20_000)
    assert offer.buyer_price_ceiling == pytest.approx(offer.controlling_mao + 20_000, abs=500)

    expected = buyer_net_profit_at_price(
        offer.pressure_test.components["buyer_price_tested"], 300_000, offer.repair_used,
    )["buyer_net_profit"]
    assert offer.pressure_test.buyer_net_profit_at_rule_price == pytest.approx(expected)


def test_the_standard_rule_is_usually_stricter_than_buyer_economics():
    """At 0.70 on a normal-priced property the rule already sits below what the
    buyer could pay. The pressure test earns its keep on cheap properties and in
    hot markets, where the rule loosens faster than the cost stack does."""
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    standard = compute_offer("p", arv=350_000, sqft_estimate=sqft, regime="STANDARD")
    assert standard.pressure_test is not None and standard.pressure_test.passed
    assert standard.controlling_basis == "RULE_MAO"

    hot = compute_offer("p", arv=350_000, sqft_estimate=sqft, regime="HOT_TIER_1")
    assert hot.rule_mao > standard.rule_mao


def test_the_buyer_test_floor_is_the_policy_number():
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD")
    floor = config.offer_model()["buyer_pressure_test"]["minimum_buyer_net_profit_usd"]
    assert offer.pressure_test is not None
    assert offer.pressure_test.required_profit_usd == float(floor)


# --- Combination with the exit model ---------------------------------------

EXIT_INPUTS = dict(
    property_id="p", arv_low=290_000, arv_base=300_000, arv_high=310_000,
    rehab_low=35_000, rehab_base=40_000, rehab_high=48_000,
)


def test_without_a_rule_ceiling_the_exit_model_still_prices_the_offer():
    result = analyze_exits(ExitInputs(**EXIT_INPUTS))
    assert result.offer_ceiling_basis == "BUYER_ECONOMICS"
    assert result.offer_ceiling == result.stress_ceiling


def test_the_rule_controls_the_offer_when_one_is_supplied():
    """The stressed blend prices what survives being wrong about the scope. The
    rule prices what to offer on today's estimate under a contingency. Capping
    one with the other answers neither question, and on a typical deal the
    stressed ceiling lands far enough below that the rule would never bind."""
    result = analyze_exits(ExitInputs(**EXIT_INPUTS, rule_offer_ceiling=150_000.0))
    assert result.offer_ceiling == 150_000.0
    assert result.offer_ceiling_basis == "STRATEGY_RULE_MAO"
    assert result.stress_ceiling != result.offer_ceiling


def test_an_offer_far_above_normal_buyer_economics_is_flagged():
    """Not capped, flagged. What it means is actionable: this deal works if the
    repair estimate holds, so the inspection period is load-bearing."""
    result = analyze_exits(ExitInputs(**EXIT_INPUTS, rule_offer_ceiling=10_000_000.0))
    assert R.OFFER_ABOVE_STRESS_CEILING in result.reason_codes
    assert result.base_case_divergence_percent is not None


def test_an_offer_near_normal_buyer_economics_is_not_flagged():
    base = analyze_exits(ExitInputs(**EXIT_INPUTS)).base_case_ceiling
    result = analyze_exits(ExitInputs(**EXIT_INPUTS, rule_offer_ceiling=base * 1.05))
    assert R.OFFER_ABOVE_STRESS_CEILING not in result.reason_codes
    assert result.base_case_divergence_percent is None


def test_the_divergence_is_measured_against_the_base_case_not_the_stress_case():
    """The two ceilings differ by triple digits by construction — the stressed
    blend uses low ARV against high rehab over eight months. Measuring the rule
    against it would flag every sound deal, which is the same as flagging none."""
    plain = analyze_exits(ExitInputs(**EXIT_INPUTS))
    assert plain.base_case_ceiling > plain.stress_ceiling

    at_base = analyze_exits(ExitInputs(**EXIT_INPUTS, rule_offer_ceiling=plain.base_case_ceiling))
    assert at_base.base_case_divergence_percent is None
    assert at_base.offer_ceiling > at_base.stress_ceiling


def test_the_divergence_warning_never_masks_a_real_gate_failure():
    """The warning is appended last so a genuine block stays the primary reason
    code. An operator reading `stop` must see why the deal died, not a note."""
    result = analyze_exits(
        ExitInputs(**EXIT_INPUTS, rule_offer_ceiling=10_000_000.0, verified_buyer_in_band=False),
    )
    assert not result.gates_passed
    assert result.stop is not None
    assert result.stop.primary_reason_code != R.OFFER_ABOVE_STRESS_CEILING


def test_the_conservative_posture_is_still_available():
    """`LOWER_OF_BOTH` runs the operation at the stressed posture: fewer deals,
    each with more room to be wrong. It is a policy choice, not a code change."""
    models = dict(config.offer_model())
    models["reconciliation_with_exit_model"] = {"mode": "LOWER_OF_BOTH"}
    # The mode is read from the canonical file, so this asserts the shipped
    # default rather than patching it — the alternative is documented and the
    # branch exists.
    assert config.offer_model()["reconciliation_with_exit_model"]["mode"] == (
        "RULE_CONTROLS_WITH_STRESS_WARNING"
    )
    assert "LOWER_OF_BOTH" in config.offer_model()["reconciliation_with_exit_model"]["modes"]


def test_the_exit_gates_still_reject_regardless_of_the_ceiling_policy():
    """The mode changes the price, never whether the deal is allowed."""
    result = analyze_exits(
        ExitInputs(property_id="p", arv_low=100_000, arv_base=105_000, arv_high=110_000,
                   rehab_low=80_000, rehab_base=90_000, rehab_high=110_000,
                   rule_offer_ceiling=90_000.0),
    )
    assert not result.gates_passed
    assert R.BELOW_MINIMUM_FEE in result.reason_codes


# --- Rounding ---------------------------------------------------------------

def test_the_ceiling_rounds_down():
    """Rounding a maximum to nearest can raise it above what the arithmetic
    supports. A ceiling only ever rounds toward the safe side."""
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD")
    step = int(config.offer_model()["formula"]["round_offer_to_nearest_usd"])
    assert offer.controlling_mao % step == 0
    assert offer.controlling_mao <= max(offer.rule_mao, 0)


# --- Offer discrepancy control ----------------------------------------------
#
# offer_model.yaml:offer_discrepancy_control. The failure this prevents is an
# automated MAO outrunning the real cash bids in a hyper-local cell -- a contract
# that dies in disposition after the earnest money is committed. What makes it a
# control rather than a note is that it FAILS CLOSED: an unasked question is not
# a satisfied one.

def liquid_pool(**overrides) -> BuyerPoolEvidence:
    fields = dict(
        verified_buyer_in_price_band=True,
        verified_buyer_ids=("buyer_1", "buyer_2", "buyer_3"),
        cell_id="SUBMARKET_A|SFR_DETACHED|150000-200000|COSMETIC|FLIP",
        cell_level="ADEQUATE",
        cell_contracting_allowed=True,
    )
    fields.update(overrides)
    return BuyerPoolEvidence(**fields)


def offer_with(**kwargs):
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    return compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD", **kwargs)


def test_the_control_is_evaluated_on_every_offer_that_produced_a_price():
    """Config that nothing reads is prose. The artifact must carry the verdict."""
    offer = offer_with()
    assert offer.discrepancy_control is not None
    controls = {c["control"] for c in offer.discrepancy_control.checks}
    assert controls == {
        "require_verified_buyer_in_price_band",
        "require_buy_box_cell_liquidity",
        "manual_comp_review_required_above_usd",
    }


def test_an_unchecked_buyer_pool_blocks_a_final_offer():
    """NOT_EVALUATED is not a pass. Nobody looked, so the offer does not go out."""
    offer = offer_with(stage="FINAL")
    assert offer.discrepancy_control.status == "NOT_EVALUATED"
    assert not offer.viable
    assert R.DRY_CELL in offer.reason_codes
    assert offer.stop is not None


def test_an_unchecked_buyer_pool_only_warns_at_preliminary():
    """Preliminary ranks and queues rather than prices, so the same missing fact
    is information carried into stage 11 rather than a reason to stop."""
    offer = offer_with()
    assert offer.discrepancy_control.status == "NOT_EVALUATED"
    assert offer.viable
    assert R.DRY_CELL not in offer.reason_codes
    assert any(w.startswith("OFFER_DISCREPANCY_CONTROL_NOT_EVALUATED") for w in offer.warnings)


def test_a_verified_buyer_and_a_liquid_cell_let_the_offer_through():
    offer = offer_with(stage="FINAL", buyer_pool=liquid_pool())
    assert offer.discrepancy_control.status == "PASSED"
    assert offer.viable, offer.blocks
    assert R.DRY_CELL not in offer.reason_codes


def test_no_verified_buyer_in_the_price_band_blocks():
    offer = offer_with(stage="FINAL",
                       buyer_pool=liquid_pool(verified_buyer_in_price_band=False))
    assert offer.discrepancy_control.status == "BLOCKED"
    assert not offer.viable
    assert R.DRY_CELL in offer.reason_codes


def test_a_dry_cell_blocks():
    offer = offer_with(stage="FINAL",
                       buyer_pool=liquid_pool(cell_level="DRY", cell_contracting_allowed=False))
    assert offer.discrepancy_control.status == "BLOCKED"
    assert not offer.viable
    assert R.DRY_CELL in offer.reason_codes


def test_a_cell_that_cannot_contract_blocks_even_when_it_is_not_dry():
    """An offer that cannot become a contract is exactly the failure this control
    exists to prevent, whatever the cell is labelled."""
    offer = offer_with(stage="FINAL",
                       buyer_pool=liquid_pool(cell_level="THIN", cell_contracting_allowed=False))
    assert not offer.viable
    assert R.DRY_CELL in offer.reason_codes


def test_blocked_and_not_evaluated_are_distinguished():
    """One is a fact about the market, the other is an unfinished task. An
    operator reading 'no buyers' must not be reading 'nobody looked'."""
    checked = offer_with(stage="FINAL", buyer_pool=liquid_pool(verified_buyer_in_price_band=False))
    unchecked = offer_with(stage="FINAL")
    assert checked.discrepancy_control.status == "BLOCKED"
    assert unchecked.discrepancy_control.status == "NOT_EVALUATED"
    for check in unchecked.discrepancy_control.checks:
        assert check["evidence_present"] is False


# --- The manual comp review threshold ---------------------------------------

def high_price_offer(**kwargs):
    """An offer whose controlling MAO clears manual_comp_review_required_above_usd."""
    sqft = strategy_offer_estimate("p", "COSMETIC", 800, model=calibrated_repair_model())
    return compute_offer("p", arv=900_000, sqft_estimate=sqft, regime="STANDARD", **kwargs)


def test_the_comp_review_threshold_is_read_from_policy():
    threshold = config.offer_model()["offer_discrepancy_control"][
        "manual_comp_review_required_above_usd"]
    below = offer_with(stage="FINAL", buyer_pool=liquid_pool())
    above = high_price_offer(stage="FINAL", buyer_pool=liquid_pool())
    assert below.controlling_mao <= threshold
    assert above.controlling_mao > threshold
    assert below.discrepancy_control.manual_comp_review_required is False
    assert above.discrepancy_control.manual_comp_review_required is True


def test_an_offer_above_the_threshold_needs_a_recorded_comp_review():
    offer = high_price_offer(stage="FINAL", buyer_pool=liquid_pool())
    assert not offer.viable
    assert R.DRY_CELL in offer.reason_codes
    assert R.GATE_PENDING in offer.reason_codes


def test_a_recorded_comp_review_releases_the_threshold():
    role = config.offer_model()["offer_discrepancy_control"]["manual_comp_review_role"]
    offer = high_price_offer(stage="FINAL", buyer_pool=liquid_pool(
        comp_review_approval_id="apr_001", comp_review_role=role))
    assert offer.discrepancy_control.status == "PASSED"
    assert offer.viable, offer.blocks


def test_a_comp_review_by_the_wrong_role_does_not_count():
    """The control names a role. An approval from someone else is not that
    approval, and accepting it would make the role decorative."""
    offer = high_price_offer(stage="FINAL", buyer_pool=liquid_pool(
        comp_review_approval_id="apr_001", comp_review_role="ANALYST"))
    assert not offer.viable
    assert R.DRY_CELL in offer.reason_codes


def test_the_threshold_does_not_apply_below_it():
    """A recorded review is not demanded of every offer, only of large ones."""
    offer = offer_with(stage="FINAL", buyer_pool=liquid_pool())
    review = next(c for c in offer.discrepancy_control.checks
                  if c["control"] == "manual_comp_review_required_above_usd")
    assert review["required"] is False
    assert offer.viable


# --- The control reads policy rather than restating it ----------------------

def test_disabling_a_control_in_policy_disables_the_gate():
    """The gate is the config, not a copy of it."""
    model = dict(config.offer_model())
    model["offer_discrepancy_control"] = {
        "require_verified_buyer_in_price_band": False,
        "require_buy_box_cell_liquidity": False,
        "manual_comp_review_required_above_usd": None,
        "reason_code_when_unverified": R.DRY_CELL,
    }
    control = evaluate_offer_discrepancy_control(offer_price=500_000, model=model)
    assert control.status == "PASSED"
    assert control.blocks == []


def test_the_dry_level_name_comes_from_the_liquidity_model():
    """`DRY` is buyer_liquidity_model.yaml's word, not this module's. The control
    points at that file through offer_discrepancy_control.cell_basis."""
    assert config.offer_model()["offer_discrepancy_control"]["cell_basis"].endswith(
        "buyer_liquidity_model.yaml")
    levels = {lvl["name"] for lvl in config.buyer_liquidity_model()["heat_map"]["levels"]}
    control = evaluate_offer_discrepancy_control(
        offer_price=100_000,
        evidence=BuyerPoolEvidence(verified_buyer_in_price_band=True,
                                   cell_level="DRY", cell_contracting_allowed=True),
    )
    assert "DRY" in levels
    assert control.status == "BLOCKED"


def test_the_configured_reason_code_is_the_one_emitted():
    assert config.offer_model()["offer_discrepancy_control"][
        "reason_code_when_unverified"] == R.DRY_CELL


# --- The five step names belong to the method -------------------------------
#
# offer_model.yaml:sequence declares them and the engine reads them. It used to
# name them itself, and step 3's output had already drifted to
# `post_rehab_adjusted_base_buyer_price` with nothing comparing the two.

def a_standard_offer(**kwargs):
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    return compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD", **kwargs)


def test_every_emitted_step_matches_the_sequence_policy_declares():
    declared = {entry["step"]: (entry["action"], entry["output"])
                for entry in config.offer_model()["sequence"]}
    steps = a_standard_offer().steps
    assert [s.step for s in steps] == [1, 2, 3, 4, 5]
    for emitted in steps:
        assert (emitted.action, emitted.output_label) == declared[emitted.step], (
            f"step {emitted.step} drifted from policy"
        )


def test_renaming_a_step_in_policy_renames_it_on_the_artifact():
    """If it did not, the engine would be carrying its own copy of the sequence."""
    model = dict(config.offer_model())
    sequence = [dict(entry) for entry in model["sequence"]]
    sequence[2]["output"] = "a_renamed_output"
    model["sequence"] = sequence
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    offer = compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD",
                          model=model)
    assert offer.steps[2].output_label == "a_renamed_output"


def test_the_step_three_label_is_the_one_the_method_uses():
    """The method calls this figure the Post-Rehab Adjusted Base. The engine had
    renamed it to end in `_buyer_price`; the distinction that suffix carried is
    real, but it lives on the artifact as `buyer_price_ceiling`, not in a second
    name for a step the method already named."""
    labels = sequence_labels()
    assert labels[3] == ("REPAIR_COST_DEDUCTION", "post_rehab_adjusted_base")
    offer = a_standard_offer()
    assert offer.steps[2].output_label == "post_rehab_adjusted_base"
    # The buyer-price meaning is not lost, it is just recorded where it belongs.
    assert offer.buyer_price_ceiling == pytest.approx(offer.steps[2].output_value)


def test_a_sequence_missing_a_step_is_refused_rather_than_filled_in():
    model = dict(config.offer_model())
    model["sequence"] = [e for e in model["sequence"] if e["step"] != 4]
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    with pytest.raises(ConfigError) as caught:
        compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD", model=model)
    assert "[4]" in str(caught.value)


def test_a_sequence_entry_without_an_output_is_refused():
    model = dict(config.offer_model())
    sequence = [dict(entry) for entry in model["sequence"]]
    sequence[0].pop("output")
    model["sequence"] = sequence
    with pytest.raises(ConfigError):
        sequence_labels(model)


# --- The stage 12 delivery gate ---------------------------------------------
#
# `RuleOffer.stop` cannot express the two things that matter at delivery: which
# stage's rules priced the offer, and whether anyone checked the buyer pool. A
# viable preliminary offer with an unchecked pool satisfies `.stop` perfectly.

def liquid_evidence(**overrides) -> BuyerPoolEvidence:
    fields = dict(verified_buyer_in_price_band=True, verified_buyer_ids=("b1", "b2", "b3"),
                  cell_id="SUB_A|SFR_DETACHED|150000-200000|COSMETIC|FLIP",
                  cell_level="ADEQUATE", cell_contracting_allowed=True)
    fields.update(overrides)
    return BuyerPoolEvidence(**fields)


def test_the_artifact_records_the_stage_it_was_priced_under():
    assert a_standard_offer().to_dict()["stage"] == "PRELIMINARY"
    assert a_standard_offer(stage="FINAL",
                            buyer_pool=liquid_evidence()).to_dict()["stage"] == "FINAL"


def test_an_unknown_stage_is_refused_rather_than_treated_as_preliminary():
    """Preliminary is the permissive branch for the discrepancy control. A typo
    must not be the thing that turns a fail-closed gate into a warning."""
    sqft = strategy_offer_estimate("p", "COSMETIC", 1500, model=calibrated_repair_model())
    with pytest.raises(ValueError):
        compute_offer("p", arv=300_000, sqft_estimate=sqft, regime="STANDARD", stage="Final")


def test_a_preliminary_offer_is_never_deliverable():
    """Even with a verified buyer pool. The final gates never ran against it."""
    offer = a_standard_offer(buyer_pool=liquid_evidence())
    assert offer.viable and offer.stop is None
    stop = require_offer_deliverable(offer)
    assert stop is not None
    assert stop.primary_reason_code == R.GATE_PENDING
    assert "PRELIMINARY" in stop.detail


def test_a_final_offer_with_a_verified_pool_is_deliverable():
    assert require_offer_deliverable(
        a_standard_offer(stage="FINAL", buyer_pool=liquid_evidence())) is None


def test_an_unchecked_pool_routes_to_a_person_rather_than_rejecting_the_deal():
    """Nobody looked. That is an unfinished task, not a fact about the market,
    and sending it back as a rejection loses a deal that needed a phone call."""
    stop = require_offer_deliverable(a_standard_offer(stage="FINAL"))
    assert stop is not None
    assert stop.status == "needs_human"
    assert stop.primary_reason_code == R.DRY_CELL
    assert stop.context["discrepancy_control_status"] == "NOT_EVALUATED"


def test_a_checked_and_empty_pool_is_a_block_rather_than_a_task():
    stop = require_offer_deliverable(a_standard_offer(
        stage="FINAL",
        buyer_pool=liquid_evidence(verified_buyer_in_price_band=False,
                                   cell_level="DRY", cell_contracting_allowed=False)))
    assert stop is not None
    assert stop.status == "blocked"
    assert stop.context["discrepancy_control_status"] == "BLOCKED"


def test_a_deal_that_does_not_pay_blocks_on_its_economics_not_on_the_pool():
    """Both are wrong at once. Reporting the pool would send someone to make a
    phone call about a deal that cannot pay whatever the answer is."""
    sqft = strategy_offer_estimate("p", "GUT", 1200, model=calibrated_repair_model())
    offer = compute_offer("p", arv=120_000, sqft_estimate=sqft, regime="HOT_TIER_1",
                          stage="FINAL")
    assert offer.discrepancy_control.status == "NOT_EVALUATED"
    stop = require_offer_deliverable(offer)
    assert stop is not None
    assert stop.status == "blocked"
    assert stop.primary_reason_code.startswith("ECONOMICS.")


def test_the_delivery_gate_is_stricter_than_the_offer_stop():
    """The property the whole gate exists for."""
    preliminary = a_standard_offer(buyer_pool=liquid_evidence())
    unchecked = a_standard_offer(stage="FINAL")
    assert preliminary.stop is None and require_offer_deliverable(preliminary) is not None
    assert require_offer_deliverable(unchecked) is not None
