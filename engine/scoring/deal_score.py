"""Deal scoring.

Hard gates first, in order, and the first failure stops evaluation. A gate is
not a heavily weighted feature — collapsing them is how a compliance failure
becomes a 61-point deal that someone calls anyway.

The score is a transparent weighted sum, not a probability. It stays that way
until enough closed and failed outcomes exist to fit something.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Sequence

from .. import config
from ..errors import R, is_valid_reason_code

CALCULATION_VERSION = "deal-score@1.2.0"


@dataclass
class GateResult:
    gate_id: str
    passed: bool
    reason_code: str | None = None
    detail: str | None = None
    evaluated: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "gate_id": self.gate_id,
            "passed": self.passed,
            "reason_code": self.reason_code,
            "detail": self.detail,
            "evaluated": self.evaluated,
        }


@dataclass
class FeatureValue:
    feature_id: str
    raw_value: Any
    normalized_value: float | None
    weight: float
    weighted_contribution: float
    direction: str
    source: str
    missing: bool = False
    missing_policy_applied: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "feature_id": self.feature_id,
            "raw_value": self.raw_value,
            "normalized_value": self.normalized_value,
            "weight": self.weight,
            "weighted_contribution": round(self.weighted_contribution, 4),
            "direction": self.direction,
            "source": self.source,
            "missing": self.missing,
            "missing_policy_applied": self.missing_policy_applied,
        }


@dataclass
class DealScore:
    score_id: str
    property_id: str
    market_id: str
    gates_passed: bool
    gates: list[GateResult]
    features: list[FeatureValue] = field(default_factory=list)
    score: float | None = None
    band: str | None = None
    queue_action: str | None = None
    missing_feature_count: int = 0
    reason_codes: list[str] = field(default_factory=list)
    model_version: str = CALCULATION_VERSION
    calibrated: bool = False
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def first_failed_gate(self) -> str | None:
        return next((g.gate_id for g in self.gates if not g.passed), None)

    def to_dict(self) -> dict[str, Any]:
        return {
            "score_id": self.score_id,
            "property_id": self.property_id,
            "market_id": self.market_id,
            "model_version": self.model_version,
            "calibrated": self.calibrated,
            "is_probability": False,
            "gates": {
                "passed": self.gates_passed,
                "first_failure_id": self.first_failed_gate,
                "results": [g.to_dict() for g in self.gates],
            },
            "features": [f.to_dict() for f in self.features],
            "score": self.score,
            "band": self.band,
            "queue_action": self.queue_action,
            "missing_feature_count": self.missing_feature_count,
            "reason_codes": list(self.reason_codes),
            "created_at": self.created_at,
        }


# --- Gate evaluation --------------------------------------------------------

# Each gate resolves to a callable taking the deal context and returning
# (passed, detail). Registered by the gate_id in deal_score_model.yaml.
GateCheck = Callable[[Mapping[str, Any]], "tuple[bool, str | None]"]


def _gate_market_inactive(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    if not ctx.get("market_active"):
        return False, "market status is not APPROVED"
    if ctx.get("configuration_hash_matches") is False:
        return False, "configuration hash does not match the activation record"
    return True, None


def _gate_source_rights(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    decisions = ctx.get("source_permitted_use_decisions") or []
    if not decisions:
        return False, "no contributing source carries a permitted-use decision"
    bad = [d for d in decisions if d != "ALLOW"]
    if bad:
        return False, f"{len(bad)} contributing source record(s) are not ALLOW"
    return True, None


def _gate_prohibited_property_type(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    if ctx.get("property_type_in_scope") is not True:
        return False, f"property type {ctx.get('property_type')!r} is outside the approved asset scope"
    return True, None


def _gate_out_of_footprint(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    if ctx.get("in_approved_footprint") is not True:
        return False, "property is outside the approved footprint"
    return True, None


def _gate_identity(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    confidence = ctx.get("identity_confidence")
    threshold = float(ctx.get("identity_threshold", 0.70))
    if confidence is None:
        return False, "identity confidence is unknown"
    if float(confidence) < threshold:
        return False, f"identity confidence {confidence} is below {threshold}"
    return True, None


def _gate_comps(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    if ctx.get("comp_evidence_passed") is not True:
        return False, "comp set failed its minimum-evidence check"
    return True, None


def _gate_economics(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    if ctx.get("exit_gates_passed") is not True:
        return False, "exit analysis failed its approval gates"
    return True, None


def _gate_buyer_liquidity(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    count = ctx.get("verified_buyer_count")
    if count is None:
        return False, "buyer depth is unknown"
    if int(count) <= 0:
        return False, "zero verified buyers in the matching cell"
    return True, None


def _gate_assignability(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    supported = ctx.get("intended_exit_supported")
    if supported is False:
        return False, "the intended exit is not supported by contract, policy, or the title partner"
    return True, None


def _gate_contact(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    if ctx.get("any_channel_eligible") is False and ctx.get("agent_path_available") is not True:
        return False, "no eligible contact channel and no agent path"
    return True, None


def _gate_disclosure(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    if ctx.get("disclosures_resolved") is False:
        return False, "a required disclosure or template is missing or expired"
    return True, None


def _gate_distress(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    if ctx.get("distress_overlay_active") and ctx.get("distress_policy_present") is not True:
        return False, "distress overlay is active and the market policy is absent"
    return True, None


def _gate_market_regime(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    """Mirrors the offer rule's regime block.

    Passes when the key is absent. Deal scoring runs before final underwriting,
    so an unevaluated offer rule is not a failed one — and the stage that owns
    the decision is the stage that stops. Only an explicit false blocks here.
    """
    if ctx.get("market_regime_approved") is False:
        return False, "no approved market regime, so no discount factor can be selected"
    return True, None


def _gate_rule_offer(ctx: Mapping[str, Any]) -> tuple[bool, str | None]:
    if ctx.get("offer_rule_viable") is False:
        detail = ctx.get("offer_rule_block_detail")
        return False, str(detail) if detail else (
            "the offer rule yields no price that clears the minimum fee after the buyer pressure test"
        )
    return True, None


GATE_CHECKS: dict[str, GateCheck] = {
    "MARKET_INACTIVE": _gate_market_inactive,
    "SOURCE_RIGHTS_FAILURE": _gate_source_rights,
    "PROHIBITED_PROPERTY_TYPE": _gate_prohibited_property_type,
    "OUT_OF_FOOTPRINT": _gate_out_of_footprint,
    "IDENTITY_UNRESOLVED": _gate_identity,
    "INSUFFICIENT_COMP_EVIDENCE": _gate_comps,
    "NONVIABLE_ECONOMICS": _gate_economics,
    "NO_BUYER_LIQUIDITY": _gate_buyer_liquidity,
    "NONASSIGNABLE_INTENDED_EXIT": _gate_assignability,
    "CONTACT_PROHIBITED": _gate_contact,
    "DISCLOSURE_OR_TEMPLATE_FAILURE": _gate_disclosure,
    "DISTRESS_OVERLAY_UNRESOLVED": _gate_distress,
    "MARKET_REGIME_UNSET": _gate_market_regime,
    "RULE_OFFER_NONVIABLE": _gate_rule_offer,
}


# --- Feature extraction -----------------------------------------------------

FEATURE_EXTRACTORS: dict[str, Callable[[Mapping[str, Any]], Any]] = {
    "expected_net_contribution": lambda c: c.get("expected_net_contribution"),
    "conservative_margin_ratio": lambda c: (
        (c["expected_net_contribution"] / c["contract_price"])
        if c.get("expected_net_contribution") is not None and c.get("contract_price")
        else None
    ),
    "buyer_profit_headroom": lambda c: c.get("buyer_net_profit_at_offer"),
    "downside_survival": lambda c: c.get("downside_survival_ratio"),
    "comp_confidence": lambda c: c.get("comp_confidence"),
    "comp_strict_band_compliance": lambda c: (
        (c["comps_within_strict_bands"] / c["comp_count"])
        if c.get("comps_within_strict_bands") is not None and c.get("comp_count")
        else None
    ),
    "repair_confidence": lambda c: c.get("repair_confidence"),
    "seller_motivation_pillars": lambda c: c.get("motivation_pillars_evidenced"),
    "buyer_match_depth": lambda c: c.get("verified_buyer_count"),
    "buyer_close_performance": lambda c: c.get("buyer_close_performance"),
    "motivation_evidence_quality": lambda c: c.get("motivation_evidence_quality"),
    "title_authority_occupancy_risk": lambda c: c.get("open_risk_flag_count"),
    "data_freshness": lambda c: c.get("evidence_age_days"),
    "legal_and_contract_friction": lambda c: c.get("extra_review_condition_count"),
    "required_human_minutes": lambda c: c.get("required_human_minutes"),
}


def _normalize(value: Any, spec: Mapping[str, Any], direction: str) -> float | None:
    """Map a raw value into [0, 1] where 1 is always better."""
    if value is None:
        return None
    method = spec.get("method", "PASSTHROUGH_0_1")
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None

    if method == "PASSTHROUGH_0_1":
        normalized = max(0.0, min(1.0, numeric))
    elif method == "LINEAR_CLAMP":
        low = float(spec.get("min", 0))
        high = float(spec.get("max", 1))
        if high == low:
            normalized = 0.0
        else:
            normalized = max(0.0, min(1.0, (numeric - low) / (high - low)))
    elif method == "LINEAR_CLAMP_INVERTED_DAYS":
        low = float(spec.get("min", 0))
        high = float(spec.get("max", 30))
        if high == low:
            normalized = 0.0
        else:
            normalized = max(0.0, min(1.0, 1.0 - (numeric - low) / (high - low)))
        # The method inverts on its own, so a second inversion here would cancel
        # it out. Pairing it with LOWER_IS_BETTER is a configuration error rather
        # than a request, and assert_model_consistent rejects it at load.
        return normalized
    else:
        return None

    return 1.0 - normalized if direction == "LOWER_IS_BETTER" else normalized


# --- Model consistency ------------------------------------------------------

# Normalization methods `_normalize` implements. A feature naming anything else
# silently scores as missing, which reads as thin data rather than a typo.
NORMALIZATION_METHODS = frozenset({
    "PASSTHROUGH_0_1", "LINEAR_CLAMP", "LINEAR_CLAMP_INVERTED_DAYS",
})

SELF_INVERTING_METHODS = frozenset({"LINEAR_CLAMP_INVERTED_DAYS"})

DIRECTIONS = frozenset({"HIGHER_IS_BETTER", "LOWER_IS_BETTER"})


def assert_model_consistent(model: Mapping[str, Any] | None = None) -> list[str]:
    """Ways the scoring model can be wrong without anything failing at runtime.

    Every one of these produces a plausible number rather than an error, which is
    the reason they are checked here instead of being left to surface in a queue
    ranking nobody can explain.
    """
    model = model if model is not None else config.deal_score_model()
    problems: list[str] = []

    for spec in model.get("hard_gates") or []:
        gate_id = str(spec.get("id"))
        code = str(spec.get("reason_code", ""))
        if not is_valid_reason_code(code):
            problems.append(
                f"gate {gate_id} carries {code!r}, which is not a FAMILY.SPECIFIC reason code"
            )
        if gate_id not in GATE_CHECKS:
            problems.append(f"gate {gate_id} has no registered implementation")

    for gate_id in GATE_CHECKS:
        if gate_id not in {str(s.get("id")) for s in (model.get("hard_gates") or [])}:
            problems.append(f"gate implementation {gate_id} is not declared in the model")

    features = model.get("features") or {}
    for feature_id, spec in features.items():
        if feature_id not in FEATURE_EXTRACTORS:
            problems.append(f"feature {feature_id} has no registered extractor")
        direction = str(spec.get("direction", ""))
        if direction not in DIRECTIONS:
            problems.append(f"feature {feature_id} has unknown direction {direction!r}")
        method = str((spec.get("normalization") or {}).get("method", ""))
        if method not in NORMALIZATION_METHODS:
            problems.append(f"feature {feature_id} uses unknown normalization {method!r}")
        if method in SELF_INVERTING_METHODS and direction == "LOWER_IS_BETTER":
            problems.append(
                f"feature {feature_id} pairs self-inverting {method} with LOWER_IS_BETTER; "
                "the two cancel and the feature scores backwards"
            )

    for feature_id in FEATURE_EXTRACTORS:
        if feature_id not in features:
            problems.append(f"feature extractor {feature_id} is not declared in the model")

    expected_total = model.get("weights_total")
    if expected_total is not None:
        actual = sum(float(s.get("weight", 0)) for s in features.values())
        if abs(actual - float(expected_total)) > 1e-9:
            problems.append(
                f"feature weights total {actual:g}, not the declared {expected_total}; "
                "the bands are on that scale and would silently shift"
            )

    flag_code = str((model.get("missing_feature_policy") or {}).get("flag_reason_code", ""))
    if flag_code and not is_valid_reason_code(flag_code):
        problems.append(f"missing_feature_policy.flag_reason_code {flag_code!r} is not a valid code")

    bands = model.get("bands") or []
    if bands and not any(float(b.get("min_score", 0)) <= 0 for b in bands):
        problems.append("no band covers a zero score; a passing deal could land with no queue action")

    return problems


def score_deal(
    property_id: str,
    context: Mapping[str, Any],
    *,
    market_id: str = "UNSPECIFIED",
    model: Mapping[str, Any] | None = None,
) -> DealScore:
    """Evaluate gates, then features. A gate failure yields no score at all."""
    model = model if model is not None else config.deal_score_model()
    gates_spec = model.get("hard_gates") or []
    features_spec = model.get("features") or {}
    missing_policy = model.get("missing_feature_policy") or {}
    bands = model.get("bands") or []

    # --- Gates, in order, stopping at the first failure ---------------------
    gate_results: list[GateResult] = []
    reason_codes: list[str] = []
    failed = False

    for spec in gates_spec:
        gate_id = str(spec.get("id"))
        if failed:
            gate_results.append(GateResult(gate_id=gate_id, passed=False, evaluated=False))
            continue
        check = GATE_CHECKS.get(gate_id)
        if check is None:
            # An unimplemented gate blocks. A gate that cannot be evaluated is
            # not a gate that passes.
            gate_results.append(GateResult(
                gate_id=gate_id, passed=False,
                reason_code=str(spec.get("reason_code")),
                detail="no implementation registered for this gate",
            ))
            reason_codes.append(str(spec.get("reason_code")))
            failed = True
            continue
        passed, detail = check(context)
        gate_results.append(GateResult(
            gate_id=gate_id,
            passed=passed,
            reason_code=None if passed else str(spec.get("reason_code")),
            detail=detail,
        ))
        if not passed:
            reason_codes.append(str(spec.get("reason_code")))
            failed = True

    if failed:
        return DealScore(
            score_id=_score_id(property_id, market_id, CALCULATION_VERSION,
                               gate_results, [], None),
            property_id=property_id,
            market_id=market_id,
            gates_passed=False,
            gates=gate_results,
            reason_codes=reason_codes,
        )

    # --- Features -----------------------------------------------------------
    features: list[FeatureValue] = []
    missing_count = 0
    total = 0.0

    for feature_id, spec in features_spec.items():
        weight = float(spec.get("weight", 0))
        direction = str(spec.get("direction", "HIGHER_IS_BETTER"))
        extractor = FEATURE_EXTRACTORS.get(feature_id)
        raw = extractor(context) if extractor else None
        normalized = _normalize(raw, spec.get("normalization") or {}, direction)

        if normalized is None:
            # Missing scores at its worst value. Imputing a median would
            # systematically promote leads whose data is thin.
            missing_count += 1
            normalized = 0.0
            features.append(FeatureValue(
                feature_id=feature_id,
                raw_value=raw,
                normalized_value=0.0,
                weight=weight,
                weighted_contribution=0.0,
                direction=direction,
                source=str(spec.get("source", "")),
                missing=True,
                missing_policy_applied=str(missing_policy.get("action", "SCORE_AS_WORST_AND_FLAG")),
            ))
            continue

        contribution = normalized * weight
        total += contribution
        features.append(FeatureValue(
            feature_id=feature_id,
            raw_value=raw,
            normalized_value=round(normalized, 4),
            weight=weight,
            weighted_contribution=contribution,
            direction=direction,
            source=str(spec.get("source", "")),
        ))

    max_missing = missing_policy.get("max_missing_features_before_block")
    if max_missing is not None and missing_count > int(max_missing):
        reason_codes.append(R.MISSING_FEATURE_LIMIT)
        return DealScore(
            score_id=_score_id(property_id, market_id, CALCULATION_VERSION,
                               gate_results, features, None),
            property_id=property_id,
            market_id=market_id,
            gates_passed=False,
            gates=gate_results,
            features=features,
            missing_feature_count=missing_count,
            reason_codes=reason_codes,
        )

    if missing_count:
        reason_codes.append(str(missing_policy.get("flag_reason_code", R.MISSING_FEATURE_LIMIT)))

    score = round(total, 2)
    band_name, action = _band_for(score, bands)

    return DealScore(
        score_id=_score_id(property_id, market_id, CALCULATION_VERSION,
                           gate_results, features, score),
        property_id=property_id,
        market_id=market_id,
        gates_passed=True,
        gates=gate_results,
        features=features,
        score=score,
        band=band_name,
        queue_action=action,
        missing_feature_count=missing_count,
        reason_codes=reason_codes,
        calibrated=bool((model.get("calibration") or {}).get("learned_model_enabled")),
    )


def _score_id(
    property_id: str,
    market_id: str,
    model_version: str,
    gates: Sequence[GateResult],
    features: Sequence[FeatureValue],
    score: float | None,
) -> str:
    """Identify the artifact by what it contains, not by the shape of its input.

    An earlier version hashed `sorted(context.keys())`, so every rescore of a
    property produced the same ID: the same deal at 27 and at 65 was one artifact
    as far as the ledger was concerned. Stage 06 scores at UNDERWRITTEN_PRELIM and
    again at UNDERWRITTEN_FINAL, so that collision was guaranteed, not theoretical.

    Hashing the outcome keeps rescoring idempotent — identical inputs still land on
    one ID — while a genuinely different result gets its own.
    """
    return "scr_" + config.sha256_of([
        property_id,
        market_id,
        model_version,
        [g.to_dict() for g in gates],
        [f.to_dict() for f in features],
        score,
    ])[:20]


def _band_for(score: float, bands: Sequence[Mapping[str, Any]]) -> tuple[str | None, str | None]:
    for band in sorted(bands, key=lambda b: -float(b.get("min_score", 0))):
        if score >= float(band.get("min_score", 0)):
            return str(band.get("name")), str(band.get("action"))
    return None, None
