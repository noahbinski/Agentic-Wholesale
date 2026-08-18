"""The practitioner offer rule.

    MAO = (ARV x discount_factor) - estimated_repair_costs - desired_wholesale_fee

Five steps, in the order an acquisitions rep works them: derive ARV from comps,
pick the discount factor from the market regime, deduct repairs, deduct the
target fee, then pressure-test the result against what the end buyer actually
clears.

This module does not replace `exits.py`. It answers a different question and the
two are combined by taking the lower price:

    offer_model   what a wholesaler may offer   (uniform rule, computable on a call)
    exits         what a buyer can pay          (full cost stack, per exit path)

The rule is fast and portable, which is exactly why it can outrun the buyer's
arithmetic in a sub-market where the cost stack is heavier than average. A rule
price that no buyer will meet is not a better offer; it is a contract that dies
in disposition after the earnest money is committed. Step 5 exists to catch that
before it is presented, and its remedy is a lower price rather than a rejection.

Every step is recorded. An operator reading the artifact sees the ARV used, the
regime that set the factor, which repair basis controlled, the rule ceiling, the
buyer ceiling, and which of the two won -- not a single number to take on faith.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping

from .. import config
from ..errors import ConfigError, R, Stop
from . import exits as exit_engine
from .repair import RepairEstimate

CALCULATION_VERSION = "offer-model@1.0.0"

# The steps the engine emits. Their names are the method's, so they live in
# offer_model.yaml:sequence rather than here.
SEQUENCE_STEPS = (1, 2, 3, 4, 5)
STAGES = ("PRELIMINARY", "FINAL")


@dataclass
class OfferStep:
    """One line of the underwriting sequence, as computed."""

    step: int
    action: str
    inputs: dict[str, Any]
    output_label: str
    output_value: float | None
    basis: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "action": self.action,
            "inputs": self.inputs,
            "output": {
                "label": self.output_label,
                "value": round(self.output_value, 2) if self.output_value is not None else None,
            },
            "basis": self.basis,
        }


@dataclass
class PressureTest:
    """Step 5. What the end buyer clears at the rule price."""

    required_profit_usd: float
    buyer_net_profit_at_rule_price: float | None
    price_satisfying_floor: float | None
    passed: bool
    adjustment_required_usd: float | None = None
    holding_months: float | None = None
    components: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "required_profit_usd": self.required_profit_usd,
            "buyer_net_profit_at_rule_price": (
                round(self.buyer_net_profit_at_rule_price, 2)
                if self.buyer_net_profit_at_rule_price is not None else None
            ),
            "price_satisfying_floor": (
                round(self.price_satisfying_floor, 2)
                if self.price_satisfying_floor is not None else None
            ),
            "passed": self.passed,
            "adjustment_required_usd": (
                round(self.adjustment_required_usd, 2)
                if self.adjustment_required_usd is not None else None
            ),
            "holding_months": self.holding_months,
            "components": {k: round(v, 2) for k, v in self.components.items()},
        }


# --- Offer discrepancy control ----------------------------------------------
# offer_model.yaml:offer_discrepancy_control. A rule price is arithmetic; it says
# nothing about whether a buyer exists at that number in this cell. The control
# is the named human check against the actual buyer pool before an offer goes
# out, and it FAILS CLOSED: an unestablished fact is not a satisfied one. That is
# the difference between this and exit_models.yaml:approval_gates, which rejects
# only on an explicit negative.


@dataclass(frozen=True)
class BuyerPoolEvidence:
    """What is actually known about the buyer pool for this offer's cell.

    Every field defaults to None, meaning NOT ESTABLISHED rather than false.
    Callers build this from a buyer-liquidity snapshot; this module takes
    primitives so it stays unaware of `engine.scoring.buyer_liquidity`, the same
    way `exits.py` stays unaware of this module.
    """

    verified_buyer_in_price_band: bool | None = None
    verified_buyer_ids: tuple[str, ...] = ()
    cell_id: str | None = None
    cell_level: str | None = None
    cell_contracting_allowed: bool | None = None
    comp_review_approval_id: str | None = None
    comp_review_role: str | None = None


@dataclass
class DiscrepancyControl:
    """The control as evaluated, check by check.

    `status` separates two failures an operator must not confuse:
      BLOCKED        the pool was checked and the answer was no
      NOT_EVALUATED  nobody checked
    Both stop a final offer. Only the first is a fact about the market.
    """

    status: str
    checks: list[dict[str, Any]] = field(default_factory=list)
    blocks: list[str] = field(default_factory=list)
    reason_codes: list[str] = field(default_factory=list)
    manual_comp_review_required: bool = False
    manual_comp_review_role: str | None = None
    cell_id: str | None = None
    cell_level: str | None = None

    @property
    def passed(self) -> bool:
        return self.status == "PASSED"

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "checks": [dict(check) for check in self.checks],
            "blocks": list(self.blocks),
            "reason_codes": list(self.reason_codes),
            "manual_comp_review_required": self.manual_comp_review_required,
            "manual_comp_review_role": self.manual_comp_review_role,
            "cell_id": self.cell_id,
            "cell_level": self.cell_level,
        }


def _dry_cell_level(model: Mapping[str, Any] | None = None) -> tuple[str, bool]:
    """The level name that means "no buyers", and whether it blocks.

    Both are owned by buyer_liquidity_model.yaml, which is what
    offer_discrepancy_control.cell_basis points at. Read rather than restated.
    """
    model = model if model is not None else config.buyer_liquidity_model()
    heat = model.get("heat_map") or {}
    levels = [lvl for lvl in (heat.get("levels") or []) if lvl.get("name")]
    dry = min(levels, key=lambda lvl: int(lvl.get("min_verified_buyers", 0)), default=None)
    name = str(dry["name"]) if dry else "DRY"
    return name, "BLOCK" in str(heat.get("dry_cell_behavior", ""))


def evaluate_offer_discrepancy_control(
    *,
    offer_price: float | None,
    evidence: BuyerPoolEvidence | None = None,
    model: Mapping[str, Any] | None = None,
    liquidity_model: Mapping[str, Any] | None = None,
) -> DiscrepancyControl:
    """Run the three controls in offer_model.yaml:offer_discrepancy_control."""
    model = model if model is not None else config.offer_model()
    rules = model.get("offer_discrepancy_control") or {}
    code = str(rules.get("reason_code_when_unverified", R.DRY_CELL))
    known = evidence if evidence is not None else BuyerPoolEvidence()

    checks: list[dict[str, Any]] = []
    blocks: list[str] = []
    reason_codes: list[str] = []
    contradicted = False

    def record(
        control: str, required: bool, satisfied: bool, detail: str,
        *, evidence_present: bool, extra_code: str | None = None,
    ) -> None:
        nonlocal contradicted
        checks.append({
            "control": control,
            "required": required,
            "satisfied": satisfied,
            "evidence_present": evidence_present,
            "detail": detail,
        })
        if not required or satisfied:
            return
        blocks.append(detail)
        for candidate in (code, extra_code):
            if candidate and candidate not in reason_codes:
                reason_codes.append(candidate)
        if evidence_present:
            contradicted = True

    # 1. A verified buyer in the price band this offer lands in.
    required_buyer = bool(rules.get("require_verified_buyer_in_price_band", False))
    stated = known.verified_buyer_in_price_band
    record(
        "require_verified_buyer_in_price_band",
        required_buyer,
        stated is True,
        "no verified buyer is recorded in this offer's price band" if stated is False
        else "whether a verified buyer sits in this offer's price band was never established",
        evidence_present=stated is not None,
    )

    # 2. Liquidity in the buy-box cell, as buyer_liquidity_model.yaml defines it.
    required_cell = bool(rules.get("require_buy_box_cell_liquidity", False))
    dry_name, dry_blocks = _dry_cell_level(liquidity_model)
    level = known.cell_level
    is_dry = level == dry_name and dry_blocks
    cell_ok = level is not None and not is_dry and known.cell_contracting_allowed is not False
    if level is None:
        cell_detail = "the buy-box cell for this offer was never resolved to a liquidity level"
    elif is_dry:
        cell_detail = f"buy-box cell {known.cell_id or level} is {level}"
    else:
        cell_detail = f"buy-box cell {known.cell_id or level} does not permit contracting"
    record(
        "require_buy_box_cell_liquidity",
        required_cell,
        cell_ok,
        cell_detail,
        evidence_present=level is not None,
    )

    # 3. A named human comp review above the configured price.
    threshold = rules.get("manual_comp_review_required_above_usd")
    role = rules.get("manual_comp_review_role")
    review_applies = (
        threshold is not None and offer_price is not None
        and float(offer_price) > float(threshold)
    )
    reviewed = bool(known.comp_review_approval_id) and (
        role is None or known.comp_review_role == role
    )
    if not known.comp_review_approval_id:
        review_detail = (
            f"an offer above {float(threshold):,.0f} requires a recorded "
            f"{role or 'human'} comp review"
        ) if threshold is not None else "a recorded comp review is required"
    else:
        review_detail = (
            f"comp review {known.comp_review_approval_id} was recorded by "
            f"{known.comp_review_role!r}, not {role!r}"
        )
    record(
        "manual_comp_review_required_above_usd",
        review_applies,
        reviewed,
        review_detail,
        evidence_present=bool(known.comp_review_approval_id),
        extra_code=R.GATE_PENDING,
    )

    status = "PASSED" if not blocks else ("BLOCKED" if contradicted else "NOT_EVALUATED")

    return DiscrepancyControl(
        status=status,
        checks=checks,
        blocks=blocks,
        reason_codes=reason_codes,
        manual_comp_review_required=review_applies,
        manual_comp_review_role=str(role) if role else None,
        cell_id=known.cell_id,
        cell_level=known.cell_level,
    )


@dataclass
class RuleOffer:
    offer_id: str
    property_id: str
    arv_used: float | None
    arv_basis: str
    discount_factor: float | None
    regime: str | None
    regime_basis: str | None
    repair_used: float | None
    repair_basis: str | None
    desired_fee: float
    # What the END BUYER pays, before the fee is carved out. The seller-side
    # numbers below are this minus the fee. Recorded because an operator asked
    # "why is my offer this low" needs to see the buyer's side of the line.
    buyer_price_ceiling: float | None
    rule_mao: float | None
    pressure_test: PressureTest | None
    controlling_mao: float | None
    controlling_basis: str
    implied_fee_at_controlling: float | None
    viable: bool
    steps: list[OfferStep] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    reason_codes: list[str] = field(default_factory=list)
    blocks: list[str] = field(default_factory=list)
    discrepancy_control: DiscrepancyControl | None = None
    # Which stage's rules priced this. A preliminary offer can be perfectly
    # viable and still be one the final gates never ran against, and that is
    # not something the rest of the artifact can express.
    stage: str = "PRELIMINARY"
    model_version: str = CALCULATION_VERSION
    policy_version: str = "UNVERSIONED"
    # Read from offer_model.yaml:formula.expression rather than restated here.
    # An artifact that names the arithmetic in wording the engine invented is a
    # second home for the rule, and the two had already drifted apart.
    formula: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def stop(self) -> Stop | None:
        if self.viable:
            return None
        return Stop(
            status="blocked",
            primary_reason_code=self.reason_codes[0] if self.reason_codes else R.BELOW_MINIMUM_FEE,
            contributing_reason_codes=tuple(self.reason_codes[1:]),
            detail="; ".join(self.blocks),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "offer_id": self.offer_id,
            "property_id": self.property_id,
            "model_version": self.model_version,
            "policy_version": self.policy_version,
            "stage": self.stage,
            "formula": self.formula,
            "arv": {"value": self.arv_used, "basis": self.arv_basis},
            "discount_factor": {
                "value": self.discount_factor,
                "regime": self.regime,
                "basis": self.regime_basis,
            },
            "repairs": {"value": self.repair_used, "basis": self.repair_basis},
            "desired_fee_usd": self.desired_fee,
            "buyer_price_ceiling": (
                round(self.buyer_price_ceiling, 2)
                if self.buyer_price_ceiling is not None else None
            ),
            "rule_mao": round(self.rule_mao, 2) if self.rule_mao is not None else None,
            "buyer_pressure_test": self.pressure_test.to_dict() if self.pressure_test else None,
            "controlling": {
                "mao": round(self.controlling_mao, 2) if self.controlling_mao is not None else None,
                "basis": self.controlling_basis,
                "implied_fee_usd": (
                    round(self.implied_fee_at_controlling, 2)
                    if self.implied_fee_at_controlling is not None else None
                ),
            },
            "steps": [s.to_dict() for s in self.steps],
            "discrepancy_control": (
                self.discrepancy_control.to_dict() if self.discrepancy_control else None
            ),
            "viable": self.viable,
            "blocks": list(self.blocks),
            "warnings": list(self.warnings),
            "reason_codes": list(self.reason_codes),
            "created_at": self.created_at,
        }


def sequence_labels(model: Mapping[str, Any] | None = None) -> dict[int, tuple[str, str]]:
    """The action and output label for each step, from offer_model.yaml:sequence.

    The sequence belongs to the acquisition method, not to this module. Reading
    it here is what stops the drift that had already happened once: the engine
    had renamed step 3's output and nothing compared the two names.

    Raises rather than falling back to a built-in list, because an engine that
    can name the steps itself is a second home for them.
    """
    model = model if model is not None else config.offer_model()
    labels: dict[int, tuple[str, str]] = {}
    for entry in model.get("sequence") or []:
        number, action, output = entry.get("step"), entry.get("action"), entry.get("output")
        if number is None or not action or not output:
            raise ConfigError(
                R.POLICY_PACK_MISSING,
                "offer_model.yaml:sequence has an entry missing step, action, or "
                f"output: {entry!r}",
            )
        labels[int(number)] = (str(action), str(output))

    missing = [number for number in SEQUENCE_STEPS if number not in labels]
    if missing:
        raise ConfigError(
            R.POLICY_PACK_MISSING,
            f"offer_model.yaml:sequence does not declare step(s) {missing}, which "
            "the engine emits and will not name on its own",
        )
    return labels


def require_offer_deliverable(offer: RuleOffer) -> Stop | None:
    """The offer-side gate stage 12 runs before an offer leaves the building.

    Stricter than `RuleOffer.stop` in two ways the artifact could not previously
    express: the offer must have been priced under final-underwriting rules, and
    its buyer pool must have been checked and answered yes. A viable preliminary
    offer with an unchecked pool is precisely the artifact that must not be sent,
    and it satisfies `.stop` perfectly well.

    Returns None when the offer may be delivered, or a Stop saying why not.

    **This gate reads the offer and nothing else.** The human approval, the
    disclosure set, the counsel-approved template, and the recipient's authority
    are separate gates over separate artifacts. Passing here says nothing about
    them, and no caller should read it as clearance to send.
    """
    if offer.stage != "FINAL":
        return Stop(
            status="blocked",
            primary_reason_code=R.GATE_PENDING,
            detail=(
                f"this offer was priced under {offer.stage} rules; the final "
                "underwriting gates never ran against it"
            ),
            context={"stage": offer.stage},
        )

    control = offer.discrepancy_control
    control_blocks = set(control.blocks) if control else set()
    control_codes = set(control.reason_codes) if control else set()

    # Economics first. At FINAL the control's failures are already in `offer.blocks`,
    # so asking `offer.viable` here would report every unchecked buyer pool as a
    # dead deal and send someone to re-underwrite a deal that only needed a phone
    # call. Subtract the control's own blocks and see what is left.
    economic_blocks = [reason for reason in offer.blocks if reason not in control_blocks]
    if economic_blocks:
        codes = [code for code in offer.reason_codes if code not in control_codes]
        codes = codes or list(offer.reason_codes) or [R.BELOW_MINIMUM_FEE]
        return Stop(
            status="blocked",
            primary_reason_code=codes[0],
            contributing_reason_codes=tuple(codes[1:]),
            detail="; ".join(economic_blocks),
        )

    if control is None:
        return Stop(
            status="needs_human",
            primary_reason_code=R.DRY_CELL,
            detail="the offer discrepancy control was never evaluated on this offer",
        )
    if not control.passed:
        # Checked and answered no is a fact about the market. Never checked is an
        # unfinished task. They route to different people, so they get different
        # statuses rather than one shared refusal.
        return Stop(
            status="blocked" if control.status == "BLOCKED" else "needs_human",
            primary_reason_code=(control.reason_codes[0] if control.reason_codes
                                 else R.DRY_CELL),
            contributing_reason_codes=tuple(control.reason_codes[1:]),
            detail="; ".join(control.blocks),
            context={"discrepancy_control_status": control.status},
        )

    assert offer.viable, "an offer with no blocks must be viable"
    return None


# --- Step 2: discount factor ------------------------------------------------

def resolve_discount_factor(
    regime: str | None, *, model: Mapping[str, Any] | None = None
) -> tuple[float | None, str | None]:
    """The investor margin multiplier for an approved market regime.

    An unset regime returns `None`. It does not fall back to the baseline 0.70:
    an unstated market is not a normal market, and defaulting here would turn a
    missing approval into the friendliest available number.
    """
    model = model if model is not None else config.offer_model()
    regimes = (model.get("discount_factor") or {}).get("regimes") or {}
    if not regime:
        return None, None
    entry = regimes.get(regime)
    if entry is None:
        return None, None
    return float(entry.get("value")), entry.get("basis")


def approved_regime(market: Mapping[str, Any] | None = None) -> str | None:
    """The market's approved regime, or None. Reads the market record only."""
    market = market if market is not None else config.target_market()
    return (market.get("underwriting") or {}).get("market_regime") or None


# --- Step 3: repair basis ---------------------------------------------------

def resolve_repair_basis(
    *,
    component_estimate: RepairEstimate | None,
    sqft_estimate: RepairEstimate | None,
    model: Mapping[str, Any] | None = None,
) -> tuple[float | None, str | None, list[str]]:
    """Pick the repair figure the offer deducts.

    A component scope built from evidence beats a multiplier, so it is preferred.
    When both exist and disagree, policy takes the higher: two independent
    estimates disagreeing is information about uncertainty, and splitting the
    difference discards it in the direction that raises the offer.
    """
    model = model if model is not None else config.offer_model()
    rules = model.get("repair_cost_basis") or {}
    warnings: list[str] = []

    def usable(estimate: RepairEstimate | None) -> bool:
        return estimate is not None and estimate.initial_offer_eligible and estimate.total_base > 0

    component_ok = usable(component_estimate)
    sqft_ok = usable(sqft_estimate)

    if component_ok and sqft_ok and rules.get("use_higher_of_both_when_available", True):
        assert component_estimate is not None and sqft_estimate is not None
        delta = component_estimate.total_base - sqft_estimate.total_base
        if abs(delta) > 0.005 * max(component_estimate.total_base, sqft_estimate.total_base):
            warnings.append(
                f"REPAIR_BASIS_DISAGREEMENT:component={component_estimate.total_base:,.0f}"
                f":sqft_rule={sqft_estimate.total_base:,.0f}"
            )
        if sqft_estimate.total_base > component_estimate.total_base:
            return sqft_estimate.total_base, "STRATEGY_SQFT_MULTIPLIER_HIGHER", warnings
        return component_estimate.total_base, "COMPONENT_SCOPE_HIGHER", warnings

    if component_ok:
        assert component_estimate is not None
        return component_estimate.total_base, "COMPONENT_SCOPE", warnings
    if sqft_ok:
        assert sqft_estimate is not None
        return sqft_estimate.total_base, "STRATEGY_SQFT_MULTIPLIER", warnings
    return None, None, warnings


# --- The rule ---------------------------------------------------------------

def compute_offer(
    property_id: str,
    *,
    arv: float | None,
    component_estimate: RepairEstimate | None = None,
    sqft_estimate: RepairEstimate | None = None,
    regime: str | None = None,
    arv_basis: str = "COMP_CONSERVATIVE_CASE",
    desired_fee_usd: float | None = None,
    stage: str = "PRELIMINARY",
    buyer_pool: BuyerPoolEvidence | None = None,
    discount_factor_override: float | None = None,
    override_approval_id: str | None = None,
    model: Mapping[str, Any] | None = None,
    exit_models: Mapping[str, Any] | None = None,
) -> RuleOffer:
    """Run the five-step sequence and return every step, not just the answer.

    `stage` decides what the offer discrepancy control does with a failure.
    Preliminary underwriting ranks and queues, so an unchecked buyer pool is
    recorded as a warning. Final underwriting prices, so it blocks -- the
    control exists precisely because a rule price can outrun the bids in a
    hyper-local cell, and an unasked question is not a satisfied control.
    """
    if stage not in STAGES:
        # Siblings treat an unrecognised stage as preliminary. This one refuses,
        # because preliminary is the permissive branch here and a typo must not
        # be the thing that turns a fail-closed control into a warning.
        raise ValueError(f"unknown underwriting stage {stage!r}; expected one of {STAGES}")
    model = model if model is not None else config.offer_model()
    exit_models = exit_models if exit_models is not None else config.exit_models()
    fee_rules = model.get("desired_wholesale_fee") or {}
    test_rules = model.get("buyer_pressure_test") or {}
    rounding = int((model.get("formula") or {}).get("round_offer_to_nearest_usd", 500))
    formula = str((model.get("formula") or {}).get("expression", ""))
    labels = sequence_labels(model)

    def step(number: int, inputs: dict[str, Any], value: float | None,
             basis: str | None = None) -> OfferStep:
        action, output_label = labels[number]
        return OfferStep(number, action, inputs, output_label, value, basis=basis)

    steps: list[OfferStep] = []
    warnings: list[str] = []
    reason_codes: list[str] = []
    blocks: list[str] = []

    desired_fee = float(desired_fee_usd if desired_fee_usd is not None
                        else fee_rules.get("target_usd", 0))
    minimum_fee = float(fee_rules.get("minimum_usd", 0))
    maximum_fee = fee_rules.get("maximum_usd")
    if maximum_fee is not None and desired_fee > float(maximum_fee):
        warnings.append(f"DESIRED_FEE_ABOVE_POLICY_BAND:{desired_fee:,.0f}")

    def unusable(reason: str, code: str) -> RuleOffer:
        blocks.append(reason)
        if code not in reason_codes:
            reason_codes.append(code)
        return RuleOffer(
            offer_id="ofr_" + config.sha256_of([property_id, arv, regime, desired_fee])[:20],
            property_id=property_id,
            arv_used=arv, arv_basis=arv_basis,
            discount_factor=None, regime=regime, regime_basis=None,
            repair_used=None, repair_basis=None,
            desired_fee=desired_fee, buyer_price_ceiling=None, rule_mao=None,
            pressure_test=None,
            controlling_mao=None, controlling_basis="NONE",
            implied_fee_at_controlling=None, viable=False,
            steps=steps, warnings=warnings, reason_codes=reason_codes, blocks=blocks,
            stage=stage,
            formula=formula,
            policy_version=str(model.get("version", "UNVERSIONED")),
        )

    # --- Step 1: ARV --------------------------------------------------------
    if not arv or arv <= 0:
        return unusable("no ARV, so the offer rule has no starting value",
                        R.INSUFFICIENT_COUNT)
    steps.append(step(1, {"arv_basis": arv_basis}, float(arv), basis=arv_basis))

    # --- Step 2: discount factor -------------------------------------------
    factor, regime_basis = resolve_discount_factor(regime, model=model)
    if discount_factor_override is not None:
        override_rules = (model.get("discount_factor") or {}).get("per_deal_override") or {}
        if not override_rules.get("allowed", False):
            return unusable("a per-deal discount override is not permitted by policy",
                            R.PRICE_OUTSIDE_AUTHORITY)
        if not override_approval_id:
            return unusable("a per-deal discount override requires a recorded approval",
                            R.PRICE_OUTSIDE_AUTHORITY)
        if factor is not None and override_rules.get("direction_allowed") == "LOWER_ONLY":
            if float(discount_factor_override) > factor:
                return unusable(
                    f"override {discount_factor_override} raises the factor above the "
                    f"regime value {factor}; overrides may only lower the offer",
                    R.PRICE_OUTSIDE_AUTHORITY,
                )
        factor = float(discount_factor_override)
        regime_basis = f"PER_DEAL_OVERRIDE:{override_approval_id}"

    if factor is None:
        action = str((model.get("discount_factor") or {}).get("unset_regime_action", "BLOCK"))
        if action == "BLOCK":
            return unusable(
                f"market regime {regime!r} has no approved discount factor; "
                "an unstated market does not default to the baseline",
                R.MARKET_REGIME_UNSET,
            )
    assert factor is not None
    gross_base = float(arv) * factor
    steps.append(step(2, {"regime": regime, "discount_factor": factor},
                      gross_base, basis=regime_basis))

    # --- Step 3: repairs ----------------------------------------------------
    repairs, repair_basis, basis_warnings = resolve_repair_basis(
        component_estimate=component_estimate, sqft_estimate=sqft_estimate, model=model,
    )
    warnings.extend(basis_warnings)
    if repairs is None:
        return unusable(
            "no usable repair basis: neither a component scope nor a per-sqft "
            "estimate is eligible to support an offer",
            R.NO_REPAIR_BASIS,
        )
    # ARV x factor - repairs is the END BUYER's price, not ours. Our offer is
    # that number minus the fee, which is why step 4 exists at all. Getting this
    # boundary wrong is not cosmetic: testing buyer profit at the seller price
    # credits the buyer with the assignment fee as if it were margin, and every
    # thin deal passes a test it should fail.
    buyer_price_rule = gross_base - repairs
    steps.append(step(3, {"estimated_repair_costs": round(repairs, 2)},
                      buyer_price_rule, basis=repair_basis))

    # --- Step 4: fee --------------------------------------------------------
    rule_mao = buyer_price_rule - desired_fee
    steps.append(step(4, {"desired_wholesale_fee": desired_fee}, rule_mao,
                      basis="TARGET_FEE_IS_AN_INPUT_TO_THE_RULE"))

    # --- Step 5: buyer pressure test ---------------------------------------
    pressure: PressureTest | None = None
    buyer_price = buyer_price_rule
    controlling = rule_mao
    controlling_basis = "RULE_MAO"

    if test_rules.get("enabled", True):
        required = float(test_rules.get("minimum_buyer_net_profit_usd", 0))
        at_rule = exit_engine.buyer_net_profit_at_price(
            buyer_price_rule, float(arv), repairs, models=exit_models,
        )
        ceiling_price = exit_engine.price_for_buyer_net_profit(
            required, float(arv), repairs, models=exit_models,
        )
        profit = at_rule["buyer_net_profit"]
        passed = profit >= required
        pressure = PressureTest(
            required_profit_usd=required,
            buyer_net_profit_at_rule_price=profit,
            price_satisfying_floor=ceiling_price,
            passed=passed,
            adjustment_required_usd=None if passed else buyer_price_rule - ceiling_price,
            holding_months=at_rule["holding_months"],
            components={
                "buyer_price_tested": buyer_price_rule,
                "holding_cost": at_rule["holding_cost"],
                "financing_cost": at_rule["financing_cost"],
                "buyer_acquisition_cost": at_rule["buyer_acquisition_cost"],
                "buyer_resale_cost": at_rule["buyer_resale_cost"],
            },
        )
        if not passed:
            # The remedy is a lower price, not a rejection. The buyer's ceiling
            # comes down and our offer comes down with it, one for one, because
            # the fee sits between them.
            buyer_price = min(buyer_price_rule, ceiling_price)
            controlling = buyer_price - desired_fee
            controlling_basis = "BUYER_PRESSURE_TEST"
            warnings.append(
                f"OFFER_REDUCED_BY_BUYER_TEST:{buyer_price_rule - ceiling_price:,.0f}"
            )
        steps.append(step(5, {"minimum_buyer_net_profit_usd": required,
                              "buyer_net_profit_at_rule_price": round(profit, 2),
                              "buyer_price_ceiling": round(buyer_price, 2)},
                          controlling, basis=controlling_basis))

    # --- Viability ----------------------------------------------------------
    # The fee is an input, so it survives at its stated value or the offer goes
    # negative -- there is no middle where the rule quietly earns less. What can
    # fail is the offer itself: a property whose repairs eat the whole discount
    # supports no price at which both the buyer and the fee are paid.
    implied_fee = buyer_price - controlling if controlling is not None else None

    if controlling is None or controlling <= 0:
        blocks.append(
            f"after repairs of {repairs:,.0f} and a {desired_fee:,.0f} fee, the buyer's "
            f"price of {buyer_price:,.0f} leaves nothing for the seller"
        )
        reason_codes.append(
            R.BUYER_PROFIT_BELOW_FLOOR if controlling_basis == "BUYER_PRESSURE_TEST"
            else R.NEGATIVE_CONSERVATIVE_CASE
        )
    elif implied_fee is not None and implied_fee < minimum_fee:
        blocks.append(
            f"the offer leaves {implied_fee:,.0f}, below the minimum acceptable fee "
            f"of {minimum_fee:,.0f}"
        )
        reason_codes.append(R.BELOW_MINIMUM_FEE)

    rounded = (
        float(int(max(0.0, controlling) / rounding) * rounding)
        if rounding and controlling is not None else controlling
    )
    # Rounded DOWN, not to nearest. Rounding a ceiling up by $250 raises the
    # maximum an operator may offer above the maximum the arithmetic supports.

    control = evaluate_offer_discrepancy_control(
        offer_price=rounded, evidence=buyer_pool, model=model,
    )
    if not control.passed:
        if stage == "FINAL":
            blocks.extend(control.blocks)
            for control_code in control.reason_codes:
                if control_code not in reason_codes:
                    reason_codes.append(control_code)
        else:
            # Preliminary queues rather than prices, so this is information an
            # operator carries into stage 11 rather than a reason to stop.
            for check in control.checks:
                if check["required"] and not check["satisfied"]:
                    warnings.append(
                        f"OFFER_DISCREPANCY_CONTROL_{control.status}:{check['control']}"
                    )

    return RuleOffer(
        offer_id="ofr_" + config.sha256_of([
            property_id, round(float(arv), 2), regime, factor,
            round(repairs, 2), desired_fee, round(controlling or 0.0, 2),
        ])[:20],
        property_id=property_id,
        arv_used=float(arv),
        arv_basis=arv_basis,
        discount_factor=factor,
        regime=regime,
        regime_basis=regime_basis,
        repair_used=round(repairs, 2),
        repair_basis=repair_basis,
        desired_fee=desired_fee,
        buyer_price_ceiling=buyer_price,
        rule_mao=rule_mao,
        pressure_test=pressure,
        controlling_mao=rounded,
        controlling_basis=controlling_basis,
        implied_fee_at_controlling=implied_fee,
        viable=not blocks,
        steps=steps,
        warnings=warnings,
        reason_codes=reason_codes,
        blocks=blocks,
        discrepancy_control=control,
        stage=stage,
        formula=formula,
        policy_version=str(model.get("version", "UNVERSIONED")),
    )
