"""Exit economics.

The buyer's MAO is computed first. The operator's maximum contract price is
derived from it, and the assignment fee is what remains. The fee is never an
input that raises the price.

There is no universal percentage rule here. Each exit has its own equation, and
the controlling value is the lowest defensible one across enabled exits.

Three prices come out of this module, and keeping them apart is the point:

  base_case_ceiling  what buyer economics support on today's estimate
  stress_ceiling     what survives the low-ARV, high-rehab, long-hold blend
  offer_ceiling      what may actually be offered

By default `offer_ceiling` is the practitioner rule's number from
offer_model.py when one was supplied, and the divergence check measures it
against `base_case_ceiling` — like against like. `stress_ceiling` is reported
for context and enforced separately through the sensitivity gate, because a
base-case price and a downside price are not two answers to one question.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

from .. import config
from ..errors import R, Stop
from .cost_model import BuyerCostModel, build_cost_model

CALCULATION_VERSION = "exit-models@1.2.0"


@dataclass
class ExitScenario:
    exit: str
    case: str
    buyer_mao: float
    max_contract_price: float
    wholesaler_fee: float
    viable: bool
    buyer_strategy: str | None = None
    arv_used: float | None = None
    rehab_used: float | None = None
    holding_months: float | None = None
    holding_cost: float | None = None
    financing_cost: float | None = None
    buyer_acquisition_cost: float | None = None
    buyer_resale_cost: float | None = None
    buyer_target_profit: float | None = None
    uncertainty_reserve: float | None = None
    rental_cap_rate_value: float | None = None
    rental_debt_capacity_value: float | None = None
    rental_target_return_value: float | None = None
    rental_controlling_basis: str | None = None
    target_fee: float | None = None
    wholesaler_reserve: float | None = None
    wholesaler_costs: float | None = None
    double_close_additional_costs: float | None = None
    net_contribution: float | None = None
    reason_codes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {k: (round(v, 2) if isinstance(v, float) else v)
                for k, v in self.__dict__.items()}


@dataclass
class SensitivityResult:
    case_name: str
    exit: str
    wholesaler_fee: float
    max_contract_price: float | None
    survives: bool
    arv_multiplier: float | None = None
    rehab_multiplier: float | None = None
    holding_months_delta: float | None = None
    buyer_profit_percent_delta: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in self.__dict__.items()}


@dataclass
class ExitAnalysis:
    analysis_id: str
    property_id: str
    market_id: str
    stage: str
    inputs_summary: dict[str, Any]
    scenarios: list[ExitScenario]
    sensitivity: list[SensitivityResult]
    controlling_exit: str
    max_contract_price: float
    offer_ceiling: float
    stress_ceiling: float
    base_case_ceiling: float | None
    base_case_divergence_percent: float | None
    expected_fee: float | None
    downside_survival_ratio: float | None
    fallback_exit: str | None
    fallback_credible: bool
    offer_ceiling_basis: str
    gates_passed: bool
    gate_failures: list[str] = field(default_factory=list)
    gate_notes: list[str] = field(default_factory=list)
    reason_codes: list[str] = field(default_factory=list)
    model_version: str = CALCULATION_VERSION
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def stop(self) -> Stop | None:
        if self.gates_passed:
            return None
        return Stop(
            status="blocked",
            primary_reason_code=self.reason_codes[0] if self.reason_codes else R.BELOW_MINIMUM_FEE,
            contributing_reason_codes=tuple(self.reason_codes[1:]),
            detail="; ".join(self.gate_failures),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "analysis_id": self.analysis_id,
            "property_id": self.property_id,
            "market_id": self.market_id,
            "stage": self.stage,
            "inputs": self.inputs_summary,
            "model_version": self.model_version,
            "calculation_version": CALCULATION_VERSION,
            "scenarios": [s.to_dict() for s in self.scenarios],
            "sensitivity": [s.to_dict() for s in self.sensitivity],
            "downside_survival_ratio": self.downside_survival_ratio,
            "controlling": {
                "exit": self.controlling_exit,
                "basis": "LOWEST_DEFENSIBLE_ACROSS_ENABLED_EXITS",
                "max_contract_price": round(self.max_contract_price, 2),
                "offer_ceiling": round(self.offer_ceiling, 2),
                "offer_ceiling_basis": self.offer_ceiling_basis,
                "stress_ceiling": round(self.stress_ceiling, 2),
                "base_case_ceiling": (
                    round(self.base_case_ceiling, 2)
                    if self.base_case_ceiling is not None else None
                ),
                "base_case_divergence_percent": self.base_case_divergence_percent,
                "expected_fee": round(self.expected_fee, 2) if self.expected_fee is not None else None,
                "fallback_exit": self.fallback_exit,
                "fallback_credible": self.fallback_credible,
            },
            "approval_gates": {
                "passed": self.gates_passed,
                "failures": list(self.gate_failures),
                "notes": list(self.gate_notes),
            },
            "reason_codes": list(self.reason_codes),
            "created_at": self.created_at,
        }


@dataclass
class ExitInputs:
    property_id: str
    arv_low: float
    arv_base: float
    arv_high: float
    rehab_low: float
    rehab_base: float
    rehab_high: float
    market_rent_base: float | None = None
    market_id: str = "UNSPECIFIED"
    comp_set_id: str | None = None
    repair_estimate_id: str | None = None
    enabled_exits: Sequence[str] = ("ASSIGNMENT", "DOUBLE_CLOSE")
    verified_buyer_in_band: bool | None = None
    comp_confidence: float | None = None
    rehab_binding_eligible: bool = True
    # The practitioner rule's ceiling, from engine/underwriting/offer_model.py.
    # Passed as a number rather than an object so this module stays unaware of
    # the offer model, which reads this one.
    #
    # How the two combine is policy, in
    # offer_model.yaml:reconciliation_with_exit_model. The shipped default lets
    # the rule control the price and records a warning when it sits materially
    # above the base-case buyer ceiling; the approval gates below reject the deal
    # either way. See _config/underwriting/offer_model.md for the argument.
    rule_offer_ceiling: float | None = None


# --- Flip buyer -------------------------------------------------------------

def _flip_buyer_mao(
    arv: float,
    rehab: float,
    *,
    models: Mapping[str, Any],
    cost_model: BuyerCostModel,
    holding_months: float,
    profit_percent_delta: float = 0.0,
) -> dict[str, float]:
    flip = models.get("flip_buyer") or {}
    profit_rules = flip.get("target_profit") or {}
    financing = flip.get("financing") or {}
    reserve_rules = flip.get("uncertainty_reserve") or {}

    monthly_percent = cost_model.holding_monthly_percent_of_arv / 100
    holding_cost = arv * monthly_percent * holding_months

    ltc = float(financing.get("ltc_percent", 85)) / 100
    rate = float(financing.get("annual_rate_percent", 11.5)) / 100
    points = float(financing.get("points_percent", 2.0)) / 100

    resale = arv * cost_model.resale_percent_of_arv / 100
    profit_percent = float(profit_rules.get("percent_of_arv", 15)) + profit_percent_delta
    profit = max(arv * profit_percent / 100, float(profit_rules.get("dollar_floor", 0)))
    reserve = rehab * float(reserve_rules.get("percent_of_rehab", 10)) / 100

    # Financing and acquisition costs scale with the purchase price, which is what
    # this equation solves for, so MAO appears on both sides. Solved directly
    # rather than iterated:
    #
    #   MAO = ARV - rehab - holding - (MAO + rehab)*f - (MAO*a + fixed)
    #             - resale - profit - reserve
    #   MAO * (1 + f + a) = C   where C is everything not proportional to MAO
    #
    # An earlier version seeded the purchase price at 0.7 x ARV and iterated; on a
    # heavy-rehab property that seed oversized the loan badly. The closed form is
    # exact for every input, which the same-answer test in tests/test_underwriting.py
    # pins against a brute-force solve.
    financing_factor = ltc * (rate * (holding_months / 12) + points)
    acquisition_factor = cost_model.acquisition_percent_of_purchase / 100
    acquisition_fixed = cost_model.acquisition_fixed_usd

    constant = (
        arv - rehab - holding_cost
        - rehab * financing_factor
        - acquisition_fixed
        - resale - profit - reserve
    )
    denominator = 1 + financing_factor + acquisition_factor
    mao = constant / denominator if denominator else constant

    # Deliberately unclamped. A negative MAO means the property is underwater at
    # any purchase price, and the derived components stay algebraically consistent
    # with it so a reviewer recomputing the artifact gets the same numbers back.
    # The approval gates below are what reject the deal.
    financing_cost = (mao + rehab) * financing_factor
    acquisition = mao * acquisition_factor + acquisition_fixed
    return {
        "buyer_mao": mao,
        "holding_cost": holding_cost,
        "financing_cost": financing_cost,
        "buyer_acquisition_cost": acquisition,
        "buyer_resale_cost": resale,
        "buyer_target_profit": profit,
        "uncertainty_reserve": reserve,
        "holding_months": holding_months,
    }


# --- Rental buyer -----------------------------------------------------------

def _rental_buyer_mao(
    monthly_rent: float, rehab: float, *, models: Mapping[str, Any]
) -> dict[str, float | str]:
    """Three independent ceilings. The lowest controls.

    Taking the highest is how a wholesaler contracts a property no rental buyer
    will actually close.
    """
    rental = models.get("rental_buyer") or {}
    gross_annual = monthly_rent * 12
    vacancy = gross_annual * float(rental.get("vacancy_and_credit_loss_percent", 8)) / 100
    effective = gross_annual - vacancy
    opex = effective * float(rental.get("operating_expense_ratio_percent", 42)) / 100
    capex = gross_annual * float(rental.get("capex_reserve_percent_of_gross_rent", 6)) / 100
    management = gross_annual * float(rental.get("management_percent_of_gross_rent", 8)) / 100
    noi = effective - opex - capex - management

    cap_rate = float(rental.get("target_cap_rate_percent", 7.0)) / 100
    cap_value = (noi / cap_rate) - rehab if cap_rate > 0 else 0.0

    debt = rental.get("debt") or {}
    ltv = float(debt.get("ltv_percent", 75)) / 100
    rate = float(debt.get("annual_rate_percent", 7.5)) / 100
    years = int(debt.get("amortization_years", 30))
    dscr = float(debt.get("minimum_dscr", 1.25))
    monthly_rate = rate / 12
    payments = years * 12
    if monthly_rate > 0:
        annuity = (1 - (1 + monthly_rate) ** -payments) / monthly_rate
    else:
        annuity = payments
    max_annual_debt_service = noi / dscr if dscr > 0 else 0.0
    supportable_loan = (max_annual_debt_service / 12) * annuity
    debt_value = (supportable_loan / ltv) - rehab if ltv > 0 else 0.0

    target_coc = float(rental.get("target_cash_on_cash_percent", 8.0)) / 100
    annual_debt_service = supportable_loan / annuity * 12 if annuity > 0 else 0.0
    cash_flow = noi - annual_debt_service
    required_equity = cash_flow / target_coc if target_coc > 0 else 0.0
    return_value = (supportable_loan + required_equity) - rehab

    values = {
        "CAP_RATE": cap_value,
        "DEBT_CAPACITY": debt_value,
        "TARGET_RETURN": return_value,
    }
    basis = min(values, key=lambda k: values[k])
    return {
        "buyer_mao": values[basis],
        "rental_cap_rate_value": cap_value,
        "rental_debt_capacity_value": debt_value,
        "rental_target_return_value": return_value,
        "rental_controlling_basis": basis,
        "noi": noi,
    }


# --- Wholesaler side --------------------------------------------------------

def _wholesaler_side(
    buyer_mao: float, arv: float, exit_path: str, *, models: Mapping[str, Any]
) -> dict[str, float]:
    wholesaler = models.get("wholesaler") or {}
    fee_rules = wholesaler.get("target_assignment_fee") or {}
    reserve_rules = wholesaler.get("contingency_reserve") or {}

    target_fee = max(
        arv * float(fee_rules.get("percent_of_arv", 3.0)) / 100,
        float(fee_rules.get("dollar_floor", 0)),
    )
    ceiling = fee_rules.get("dollar_ceiling")
    if ceiling is not None:
        target_fee = min(target_fee, float(ceiling))

    additional = 0.0
    if exit_path == "DOUBLE_CLOSE":
        dc = wholesaler.get("double_close_additional_costs") or {}
        # Percentage-of-purchase costs are computed on a non-negative base. An
        # underwater MAO otherwise produced *negative* transactional-funding and
        # closing costs — a credit — which pushed the contract price above the
        # buyer's MAO and inverted the residual-fee rule. The deal is rejected
        # either way, but a cost line reading -$9,500 is not a defensible artifact.
        cost_base = max(0.0, buyer_mao)
        additional = (
            cost_base * float(dc.get("transactional_funding_percent_of_purchase", 0)) / 100
            + cost_base * float(dc.get("second_closing_cost_percent_of_resale", 0)) / 100
        )
    else:
        additional = float((wholesaler.get("assignment_costs") or {}).get("assignment_fee_processing_usd", 0))

    # Reserve is a percentage of the resulting contract price; solve directly.
    reserve_percent = float(reserve_rules.get("percent_of_contract_price", 0)) / 100
    reserve_floor = float(reserve_rules.get("dollar_floor", 0))
    numerator = buyer_mao - target_fee - additional
    denominator = 1 + reserve_percent
    max_contract_price = numerator / denominator if denominator else numerator
    reserve = max(max(0.0, max_contract_price) * reserve_percent, reserve_floor)
    max_contract_price = buyer_mao - target_fee - additional - reserve

    return {
        "target_fee": target_fee,
        "wholesaler_reserve": reserve,
        "double_close_additional_costs": additional if exit_path == "DOUBLE_CLOSE" else 0.0,
        "wholesaler_costs": additional if exit_path != "DOUBLE_CLOSE" else 0.0,
        "max_contract_price": max_contract_price,
    }


def buyer_net_profit_at_price(
    price: float,
    arv: float,
    rehab: float,
    *,
    models: Mapping[str, Any] | None = None,
    cost_model: BuyerCostModel | None = None,
    holding_months: float | None = None,
) -> dict[str, float]:
    """What the end buyer clears at a given purchase price.

    The inverse of `_flip_buyer_mao`, which solves for the price that yields a
    target profit. Here the price is fixed and the profit is the unknown, which
    is the question the buyer pressure test in offer_model.yaml asks.

    The uncertainty reserve is deliberately absent. That reserve is the
    operator's buffer against a wrong ARV or a wrong scope; counting it as buyer
    profit would let one dollar satisfy two different requirements.
    """
    models = models if models is not None else config.exit_models()
    if cost_model is None:
        cost_model = build_cost_model(
            models, config.transaction_costs(),
            transaction_costs_version=config.config_version("_config/underwriting/transaction_costs.yaml"),
            exit_models_version=config.config_version("_config/underwriting/exit_models.yaml"),
        )
    flip = models.get("flip_buyer") or {}
    financing = flip.get("financing") or {}
    if holding_months is None:
        holding_months = float((flip.get("holding") or {}).get("months_base", 6))

    holding_cost = arv * (cost_model.holding_monthly_percent_of_arv / 100) * holding_months
    financing_factor = (
        float(financing.get("ltc_percent", 85)) / 100
        * (float(financing.get("annual_rate_percent", 11.5)) / 100 * (holding_months / 12)
           + float(financing.get("points_percent", 2.0)) / 100)
    )
    financing_cost = (price + rehab) * financing_factor
    acquisition = price * (cost_model.acquisition_percent_of_purchase / 100) + cost_model.acquisition_fixed_usd
    resale = arv * cost_model.resale_percent_of_arv / 100
    profit = arv - price - rehab - holding_cost - financing_cost - acquisition - resale
    return {
        "buyer_net_profit": profit,
        "holding_cost": holding_cost,
        "financing_cost": financing_cost,
        "buyer_acquisition_cost": acquisition,
        "buyer_resale_cost": resale,
        "holding_months": holding_months,
    }


def price_for_buyer_net_profit(
    target_profit: float,
    arv: float,
    rehab: float,
    *,
    models: Mapping[str, Any] | None = None,
    cost_model: BuyerCostModel | None = None,
    holding_months: float | None = None,
) -> float:
    """The highest purchase price at which the buyer still clears `target_profit`.

    Same closed form as `_flip_buyer_mao`: financing and acquisition costs scale
    with the price being solved for, so the price appears on both sides.
    """
    models = models if models is not None else config.exit_models()
    if cost_model is None:
        cost_model = build_cost_model(
            models, config.transaction_costs(),
            transaction_costs_version=config.config_version("_config/underwriting/transaction_costs.yaml"),
            exit_models_version=config.config_version("_config/underwriting/exit_models.yaml"),
        )
    flip = models.get("flip_buyer") or {}
    financing = flip.get("financing") or {}
    if holding_months is None:
        holding_months = float((flip.get("holding") or {}).get("months_base", 6))

    holding_cost = arv * (cost_model.holding_monthly_percent_of_arv / 100) * holding_months
    financing_factor = (
        float(financing.get("ltc_percent", 85)) / 100
        * (float(financing.get("annual_rate_percent", 11.5)) / 100 * (holding_months / 12)
           + float(financing.get("points_percent", 2.0)) / 100)
    )
    acquisition_factor = cost_model.acquisition_percent_of_purchase / 100
    resale = arv * cost_model.resale_percent_of_arv / 100
    constant = (
        arv - rehab - holding_cost - rehab * financing_factor
        - cost_model.acquisition_fixed_usd - resale - target_profit
    )
    denominator = 1 + financing_factor + acquisition_factor
    return constant / denominator if denominator else constant


def _round_to(value: float, nearest: int) -> float:
    return float(round(value / nearest) * nearest) if nearest else round(value, 2)


def _inputs_summary(inputs: "ExitInputs", cost_model: BuyerCostModel) -> dict[str, Any]:
    """The exact inputs this analysis consumed, so it can be recomputed."""
    summary: dict[str, Any] = {
        "comp_set_id": inputs.comp_set_id,
        "repair_estimate_id": inputs.repair_estimate_id,
        "arv": {
            "low": inputs.arv_low,
            "base": inputs.arv_base,
            "high": inputs.arv_high,
            "conservative": None,
            "confidence": inputs.comp_confidence,
        },
        "rehab": {
            "low": inputs.rehab_low,
            "base": inputs.rehab_base,
            "high": inputs.rehab_high,
            "confidence": None,
            "binding_offer_eligible": inputs.rehab_binding_eligible,
        },
        # The version string names a file this analysis actually consumed, and the
        # block beside it shows what was taken from it and where it disagreed with
        # exit_models.yaml. A provenance line for a file nothing reads is worse
        # than no provenance line at all.
        "transaction_costs_version": cost_model.transaction_costs_version,
        "transaction_costs": cost_model.to_dict(),
        "assumption_overrides": {},
    }
    if inputs.market_rent_base is not None:
        summary["market_rent"] = {
            "low": None, "base": inputs.market_rent_base, "high": None,
        }
    else:
        summary["market_rent"] = None
    return summary


# --- Analysis ---------------------------------------------------------------

def analyze_exits(
    inputs: ExitInputs,
    *,
    stage: str = "PRELIMINARY",
    models: Mapping[str, Any] | None = None,
    costs: Mapping[str, Any] | None = None,
) -> ExitAnalysis:
    """Full exit comparison with sensitivity and approval gates."""
    models = models if models is not None else config.exit_models()
    costs = costs if costs is not None else config.transaction_costs()
    cost_model = build_cost_model(
        models, costs,
        transaction_costs_version=config.config_version("_config/underwriting/transaction_costs.yaml"),
        exit_models_version=config.config_version("_config/underwriting/exit_models.yaml"),
    )

    global_rules = models.get("global_rules") or {}
    gates = models.get("approval_gates") or {}
    rounding = int(global_rules.get("round_offer_to_nearest_usd", 500))
    blend = global_rules.get("conservative_blend_weights") or {"low": 0.6, "base": 0.4, "high": 0.0}
    flip_holding = (models.get("flip_buyer") or {}).get("holding") or {}

    cases = {
        "LOW": (inputs.arv_low, inputs.rehab_high, float(flip_holding.get("months_low_case", 8))),
        "BASE": (inputs.arv_base, inputs.rehab_base, float(flip_holding.get("months_base", 6))),
        "HIGH": (inputs.arv_high, inputs.rehab_low, float(flip_holding.get("months_high_case", 4))),
    }

    scenarios: list[ExitScenario] = []
    always = list((models.get("exit_comparison") or {}).get("always_evaluate") or ["ASSIGNMENT", "DOUBLE_CLOSE", "NO_DEAL"])
    evaluate = [e for e in always if e != "NO_DEAL" and (e in inputs.enabled_exits or e in ("ASSIGNMENT", "DOUBLE_CLOSE"))]

    for exit_path in evaluate:
        for case_name, (arv, rehab, months) in cases.items():
            flip = _flip_buyer_mao(arv, rehab, models=models, cost_model=cost_model,
                                   holding_months=months)
            side = _wholesaler_side(flip["buyer_mao"], arv, exit_path, models=models)
            fee = side["target_fee"] if side["max_contract_price"] > 0 else side["max_contract_price"]
            scenarios.append(ExitScenario(
                exit=exit_path,
                case=case_name,
                buyer_strategy="FLIP",
                arv_used=arv,
                rehab_used=rehab,
                buyer_mao=flip["buyer_mao"],
                max_contract_price=side["max_contract_price"],
                wholesaler_fee=fee,
                net_contribution=fee - (side["wholesaler_costs"] or 0.0),
                viable=side["max_contract_price"] > 0 and fee > 0,
                holding_months=flip["holding_months"],
                holding_cost=flip["holding_cost"],
                financing_cost=flip["financing_cost"],
                buyer_acquisition_cost=flip["buyer_acquisition_cost"],
                buyer_resale_cost=flip["buyer_resale_cost"],
                buyer_target_profit=flip["buyer_target_profit"],
                uncertainty_reserve=flip["uncertainty_reserve"],
                target_fee=side["target_fee"],
                wholesaler_reserve=side["wholesaler_reserve"],
                wholesaler_costs=side["wholesaler_costs"],
                double_close_additional_costs=side["double_close_additional_costs"],
            ))

        if inputs.market_rent_base and (models.get("rental_buyer") or {}).get("enabled"):
            rental = _rental_buyer_mao(inputs.market_rent_base, inputs.rehab_base, models=models)
            side = _wholesaler_side(float(rental["buyer_mao"]), inputs.arv_base, exit_path, models=models)
            fee = side["target_fee"] if side["max_contract_price"] > 0 else side["max_contract_price"]
            scenarios.append(ExitScenario(
                exit=exit_path,
                case="BASE",
                buyer_strategy="RENTAL",
                arv_used=inputs.arv_base,
                rehab_used=inputs.rehab_base,
                buyer_mao=float(rental["buyer_mao"]),
                max_contract_price=side["max_contract_price"],
                wholesaler_fee=fee,
                net_contribution=fee,
                viable=side["max_contract_price"] > 0 and fee > 0,
                rental_cap_rate_value=float(rental["rental_cap_rate_value"]),
                rental_debt_capacity_value=float(rental["rental_debt_capacity_value"]),
                rental_target_return_value=float(rental["rental_target_return_value"]),
                rental_controlling_basis=str(rental["rental_controlling_basis"]),
                target_fee=side["target_fee"],
                wholesaler_reserve=side["wholesaler_reserve"],
            ))

    # --- Conservative case and controlling exit ----------------------------

    def conservative_price(exit_path: str) -> float:
        by_case = {s.case: s for s in scenarios if s.exit == exit_path and s.buyer_strategy == "FLIP"}
        if not by_case:
            return 0.0
        return sum(
            by_case[case].max_contract_price * float(blend.get(case.lower(), 0.0))
            for case in ("LOW", "BASE", "HIGH") if case in by_case
        )

    viable_exits = {s.exit for s in scenarios if s.viable}
    if not viable_exits:
        viable_exits = {s.exit for s in scenarios}

    # Lowest defensible: the most conservative price among viable exits controls.
    controlling_exit = min(viable_exits, key=conservative_price) if viable_exits else "NO_DEAL"
    max_contract_price = conservative_price(controlling_exit)
    # The stressed ceiling: low ARV against high rehab and a long hold, blended
    # toward the base case. What survives being wrong about the scope.
    stress_ceiling = _round_to(max(0.0, max_contract_price), rounding)
    offer_ceiling = stress_ceiling
    ceiling_basis = "BUYER_ECONOMICS"
    divergence_percent: float | None = None

    # The base case alone, not the downside blend. This is the number the rule
    # has to be measured against: both describe today's estimate under normal
    # assumptions, so a gap between them is a real disagreement about price.
    # Comparing the rule to `stress_ceiling` instead compares a base-case
    # estimate to a downside one and reports a triple-digit divergence on every
    # sound deal — a warning that always fires carries no information.
    base_case = next(
        (s.max_contract_price for s in scenarios
         if s.exit == controlling_exit and s.case == "BASE" and s.buyer_strategy == "FLIP"),
        None,
    )
    base_case_ceiling = _round_to(max(0.0, base_case), rounding) if base_case is not None else None

    if inputs.rule_offer_ceiling is not None:
        reconciliation = (config.offer_model().get("reconciliation_with_exit_model") or {})
        mode = str(reconciliation.get("mode", "LOWER_OF_BOTH"))
        rule_ceiling = float(inputs.rule_offer_ceiling)
        if mode == "LOWER_OF_BOTH":
            if rule_ceiling < offer_ceiling:
                offer_ceiling, ceiling_basis = rule_ceiling, "STRATEGY_RULE_MAO"
        else:
            # The rule prices what to offer on today's estimate under an
            # inspection contingency; the stressed blend prices what survives the
            # estimate being wrong. Capping one with the other answers neither
            # question — the gates below still reject the deal outright.
            offer_ceiling, ceiling_basis = rule_ceiling, "STRATEGY_RULE_MAO"
            threshold = reconciliation.get("warn_when_rule_exceeds_base_case_by_percent")
            if threshold is not None and base_case_ceiling:
                excess = (rule_ceiling - base_case_ceiling) / base_case_ceiling * 100
                if excess > float(threshold):
                    divergence_percent = round(excess, 1)

    conservative_fee = min(
        (s.wholesaler_fee for s in scenarios if s.exit == controlling_exit and s.case == "LOW"),
        default=0.0,
    )

    # --- Sensitivity --------------------------------------------------------

    sensitivity = _run_sensitivity(inputs, controlling_exit, models=models, cost_model=cost_model)
    survived = [s for s in sensitivity if s.survives]
    survival_ratio = round(len(survived) / len(sensitivity), 4) if sensitivity else None
    combined = next((s for s in sensitivity if s.case_name == "COMBINED_DOWNSIDE"), None)

    # --- Fallback -----------------------------------------------------------

    minimum_fee = float((models.get("wholesaler") or {}).get("minimum_acceptable_fee_usd", 0))
    fallback_exit = next(
        (e for e in sorted(viable_exits) if e != controlling_exit),
        None,
    )
    fallback_credible = False
    if fallback_exit:
        fallback_conservative = min(
            (s.wholesaler_fee for s in scenarios if s.exit == fallback_exit and s.case == "LOW"),
            default=0.0,
        )
        fallback_credible = fallback_conservative >= minimum_fee

    # --- Approval gates -----------------------------------------------------

    failures: list[str] = []
    reason_codes: list[str] = []
    # Notes recorded on a passing analysis. A gate failure goes in `failures`;
    # this is for what an approver should see even when nothing blocked.
    gate_notes: list[str] = []

    gate_minimum = float(gates.get("minimum_conservative_fee_usd", minimum_fee))
    if conservative_fee < gate_minimum:
        failures.append(f"conservative fee {conservative_fee:,.0f} is below the minimum {gate_minimum:,.0f}")
        reason_codes.append(R.BELOW_MINIMUM_FEE)
    if conservative_fee < 0:
        failures.append("conservative case is negative")
        reason_codes.append(R.NEGATIVE_CONSERVATIVE_CASE)
    if gates.get("reject_if_combined_downside_negative", True) and combined and combined.wholesaler_fee < 0:
        failures.append(f"combined downside fee is {combined.wholesaler_fee:,.0f}")
        reason_codes.append(R.NEGATIVE_COMBINED_DOWNSIDE)
    if gates.get("reject_if_no_verified_buyer_in_price_band", True) and inputs.verified_buyer_in_band is False:
        failures.append("no verified buyer in the resulting price band")
        reason_codes.append(R.DRY_CELL)
    threshold = gates.get("reject_if_comp_confidence_below")
    if threshold is not None and inputs.comp_confidence is not None and inputs.comp_confidence < float(threshold):
        failures.append(f"comp confidence {inputs.comp_confidence} is below {threshold}")
        reason_codes.append(R.INSUFFICIENT_CORROBORATION)
    if stage == "FINAL" and not inputs.rehab_binding_eligible:
        failures.append("repair estimate is not eligible to support a binding offer")
        reason_codes.append(R.EVIDENCE_BELOW_MINIMUM)
    if stage == "FINAL" and not cost_model.binding_offer_eligible:
        # Same posture as an uncalibrated repair cost book: a preliminary ranking
        # may run on unconfirmed costs, a binding offer may not.
        if not cost_model.confirmed_by_title_partner:
            failures.append(
                f"transaction cost book is {cost_model.status} and unconfirmed by a title partner"
            )
        for line in cost_model.unreconciled:
            failures.append(
                f"{line.category}: itemized {line.itemized_percent:.2f}% does not reconcile with "
                f"the declared {line.declared_percent:.2f}% (using {line.resolved_percent:.2f}%)"
            )
        reason_codes.extend(cost_model.binding_offer_block_reasons)
    if stage == "FINAL" and (models.get("exit_comparison") or {}).get("require_credible_fallback_before_contract", True):
        if not fallback_credible:
            failures.append("no credible fallback exit clears the minimum fee under the conservative case")
            reason_codes.append(R.NO_CREDIBLE_FALLBACK_EXIT)

    if divergence_percent is not None:
        # Appended last, so a real gate failure stays the primary reason code.
        # This is a warning: the offer works if the repair estimate holds and
        # stops working if it does not, which makes the inspection period
        # load-bearing on this deal rather than routine.
        failures_note = (
            f"offer ceiling is {divergence_percent}% above the base-case buyer ceiling "
            f"of {base_case_ceiling:,.0f}; the inspection contingency is what carries it"
        )
        reason_codes.append(R.OFFER_ABOVE_STRESS_CEILING)
        if stage == "FINAL":
            # Recorded on a final underwriting even when it passes, because that
            # is the artifact an approver reads before a price goes to a seller.
            gate_notes.append(failures_note)

    return ExitAnalysis(
        analysis_id=f"exa_{config.sha256_of([inputs.property_id, stage, inputs.arv_base, inputs.rehab_base])[:20]}",
        property_id=inputs.property_id,
        market_id=inputs.market_id,
        stage=stage,
        inputs_summary=_inputs_summary(inputs, cost_model),
        scenarios=scenarios,
        sensitivity=sensitivity,
        controlling_exit=controlling_exit,
        max_contract_price=max_contract_price,
        offer_ceiling=offer_ceiling,
        stress_ceiling=stress_ceiling,
        base_case_ceiling=base_case_ceiling,
        base_case_divergence_percent=divergence_percent,
        expected_fee=conservative_fee,
        downside_survival_ratio=survival_ratio,
        fallback_exit=fallback_exit,
        fallback_credible=fallback_credible,
        offer_ceiling_basis=ceiling_basis,
        gates_passed=not failures,
        gate_failures=failures,
        gate_notes=gate_notes,
        reason_codes=reason_codes,
    )


def _run_sensitivity(
    inputs: ExitInputs,
    exit_path: str,
    *,
    models: Mapping[str, Any],
    cost_model: BuyerCostModel,
) -> list[SensitivityResult]:
    """Every case in the policy. A deal that only works in the base case is not approved."""
    cases = models.get("sensitivity_cases") or []
    flip_holding = (models.get("flip_buyer") or {}).get("holding") or {}
    base_months = float(flip_holding.get("months_base", 6))
    results: list[SensitivityResult] = []

    for case in cases:
        arv = inputs.arv_base * float(case.get("arv_multiplier", 1.0))
        rehab = inputs.rehab_base * float(case.get("rehab_multiplier", 1.0))
        months = base_months + float(case.get("holding_months_delta", 0))
        profit_delta = float(case.get("buyer_profit_percent_delta", 0))

        flip = _flip_buyer_mao(arv, rehab, models=models, cost_model=cost_model,
                               holding_months=months, profit_percent_delta=profit_delta)
        side = _wholesaler_side(flip["buyer_mao"], arv, exit_path, models=models)
        fee = side["target_fee"] if side["max_contract_price"] > 0 else side["max_contract_price"]

        results.append(SensitivityResult(
            case_name=str(case.get("name", "UNNAMED")),
            exit=exit_path,
            wholesaler_fee=fee,
            max_contract_price=side["max_contract_price"],
            survives=fee >= 0 and side["max_contract_price"] > 0,
            arv_multiplier=case.get("arv_multiplier"),
            rehab_multiplier=case.get("rehab_multiplier"),
            holding_months_delta=case.get("holding_months_delta"),
            buyer_profit_percent_delta=case.get("buyer_profit_percent_delta"),
        ))
    return results
