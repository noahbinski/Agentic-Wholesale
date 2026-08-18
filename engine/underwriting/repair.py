"""Repair estimation.

Three modes, structurally separated so they cannot be confused:

  screening_band()          per-square-foot triage. Backs no offer at all.
  strategy_offer_estimate() the practitioner per-sqft rule. Backs an INITIAL
                            offer made under an inspection contingency, never a
                            binding commitment.
  estimate_repair()         component scope with evidence-sized contingency.

The distinction between the first two is the whole reason both exist. A
screening band ranks a property; it never leaves the building. The strategy
multiplier is what an acquisitions rep actually offers off, and what makes that
defensible is not the precision of $25 or $50 per square foot -- it is the
inspection window the offer is made under. The estimate is allowed to be rough
because the contract is cancellable while it gets corrected.

Contingency is inversely proportional to evidence. A 50% reserve on a
no-evidence property is not pessimism; it is an accurate statement about what
is unknown. Reducing it requires producing evidence, not adjusting an assumption.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Sequence

from .. import config
from ..errors import R, Stop

CALCULATION_VERSION = "repair-model@1.2.0"

EVIDENCE_ORDER = (
    "NO_EVIDENCE",
    "LISTING_REMARKS_ONLY",
    "EXTERIOR_PHOTOS_ONLY",
    "INTERIOR_PHOTOS_RECENT",
    "INSPECTION_REPORT",
    "CONTRACTOR_WRITTEN_BID",
)

STRUCTURAL_COMPONENTS = {"FOUNDATION_REPAIR", "FRAMING_REPAIR"}


@dataclass
class ScopeItem:
    component_id: str
    quantity: float
    evidence_tier: str = "NO_EVIDENCE"
    evidence_pointer: str | None = None
    note: str | None = None

    # computed
    unit: str = ""
    unit_cost_low: float | None = None
    unit_cost_base: float | None = None
    unit_cost_high: float | None = None
    low: float = 0.0
    base: float = 0.0
    high: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "component_id": self.component_id,
            "quantity": self.quantity,
            "unit": self.unit,
            "unit_cost_low": self.unit_cost_low,
            "unit_cost_base": self.unit_cost_base,
            "unit_cost_high": self.unit_cost_high,
            "low": round(self.low, 2),
            "base": round(self.base, 2),
            "high": round(self.high, 2),
            "evidence_tier": self.evidence_tier,
            "evidence_pointer": self.evidence_pointer,
            "note": self.note,
        }


@dataclass
class RepairEstimate:
    estimate_id: str
    property_id: str
    estimate_kind: str
    condition_profile: str
    total_low: float
    total_base: float
    total_high: float
    overall_evidence_tier: str
    binding_offer_eligible: bool
    binding_offer_block_reasons: list[str] = field(default_factory=list)
    # An initial offer and a binding commitment are different acts with different
    # evidence bars. Thin evidence blocks the second and not the first, because
    # the inspection contingency is what carries the risk in between. A data
    # defect -- an uncatalogued component, an implausible total -- blocks both,
    # since no contingency length fixes a number that is simply wrong.
    initial_offer_eligible: bool = False
    initial_offer_block_reasons: list[str] = field(default_factory=list)
    required_inspection_contingency_days: int | None = None
    components: list[ScopeItem] = field(default_factory=list)
    condition_factors_applied: list[dict[str, Any]] = field(default_factory=list)
    markups: dict[str, Any] = field(default_factory=dict)
    subtotals: dict[str, float] = field(default_factory=dict)
    missing_information: list[dict[str, Any]] = field(default_factory=list)
    confidence: float | None = None
    warnings: list[str] = field(default_factory=list)
    reason_codes: list[str] = field(default_factory=list)
    model_version: str = CALCULATION_VERSION
    local_cost_index: float | None = None
    local_cost_index_approved: bool = False
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def stop(self) -> Stop | None:
        if self.binding_offer_eligible or not self.reason_codes:
            return None
        return Stop(
            status="blocked",
            primary_reason_code=self.reason_codes[0],
            contributing_reason_codes=tuple(self.reason_codes[1:]),
            detail="; ".join(self.binding_offer_block_reasons),
            missing_evidence=tuple(m["item"] for m in self.missing_information),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "estimate_id": self.estimate_id,
            "property_id": self.property_id,
            "model_version": self.model_version,
            "local_cost_index": self.local_cost_index,
            "local_cost_index_approved": self.local_cost_index_approved,
            "estimate_kind": self.estimate_kind,
            "binding_offer_eligible": self.binding_offer_eligible,
            "binding_offer_block_reasons": list(self.binding_offer_block_reasons),
            "initial_offer_eligible": self.initial_offer_eligible,
            "initial_offer_block_reasons": list(self.initial_offer_block_reasons),
            "required_inspection_contingency_days": self.required_inspection_contingency_days,
            "condition_profile": self.condition_profile,
            "components": [c.to_dict() for c in self.components],
            "condition_factors_applied": self.condition_factors_applied,
            "markups": self.markups,
            "totals": {
                **{k: round(v, 2) for k, v in self.subtotals.items()},
                "low": round(self.total_low, 2),
                "base": round(self.total_base, 2),
                "high": round(self.total_high, 2),
            },
            "evidence": {"overall_tier": self.overall_evidence_tier},
            "missing_information": self.missing_information,
            "confidence": self.confidence,
            "warnings": list(self.warnings),
            "reason_codes": list(self.reason_codes),
            "created_at": self.created_at,
        }


# --- Screening --------------------------------------------------------------

def screening_band(
    property_id: str,
    condition_profile: str,
    living_area_sqft: float,
    *,
    model: Mapping[str, Any] | None = None,
) -> RepairEstimate:
    """Per-square-foot triage band. Structurally barred from binding offers."""
    model = model if model is not None else config.repair_model()
    bands = (model.get("screening_bands") or {}).get("usd_per_sqft") or {}
    index = float(((model.get("local_cost_index") or {}).get("value")) or 1.0)
    approved = bool((model.get("local_cost_index") or {}).get("approved_by"))

    band = bands.get(condition_profile)
    if band is None or living_area_sqft <= 0:
        return RepairEstimate(
            estimate_id=f"rep_{config.sha256_of([property_id, condition_profile, 'screen'])[:20]}",
            property_id=property_id,
            estimate_kind="SCREENING_BAND",
            condition_profile=condition_profile or "UNKNOWN",
            total_low=0.0, total_base=0.0, total_high=0.0,
            overall_evidence_tier="NO_EVIDENCE",
            binding_offer_eligible=False,
            binding_offer_block_reasons=["no screening band for this condition profile"],
            reason_codes=[R.CONDITION_UNKNOWN],
            local_cost_index=index,
            local_cost_index_approved=approved,
        )

    return RepairEstimate(
        estimate_id=f"rep_{config.sha256_of([property_id, condition_profile, living_area_sqft, 'screen'])[:20]}",
        property_id=property_id,
        estimate_kind="SCREENING_BAND",
        condition_profile=condition_profile,
        total_low=round(float(band["low"]) * living_area_sqft * index, 2),
        total_base=round(float(band["base"]) * living_area_sqft * index, 2),
        total_high=round(float(band["high"]) * living_area_sqft * index, 2),
        overall_evidence_tier="LISTING_REMARKS_ONLY",
        binding_offer_eligible=False,
        binding_offer_block_reasons=["SCREENING_ESTIMATE_NOT_A_SCOPE"],
        reason_codes=[R.SCREENING_BAND_NOT_VALID_FOR_OFFER],
        confidence=0.25,
        warnings=["SCREENING_ESTIMATE_NOT_A_SCOPE"],
        local_cost_index=index,
        local_cost_index_approved=approved,
    )


# --- Strategy per-square-foot rule ------------------------------------------

def strategy_offer_estimate(
    property_id: str,
    condition_profile: str,
    living_area_sqft: float | None,
    *,
    model: Mapping[str, Any] | None = None,
) -> RepairEstimate:
    """The practitioner rule: square footage x a standardized multiplier.

    Two multipliers, cosmetic and structural, and everything above cosmetic maps
    to the structural one. That coarseness is intentional: the rule exists so an
    offer can be made on the first call, and rounding an ambiguous property
    toward the more expensive multiplier is the only rounding direction that
    cannot inflate an offer.

    Backs an initial offer under an inspection contingency. Never a binding one.
    """
    model = model if model is not None else config.repair_model()
    rules = model.get("strategy_multipliers") or {}
    index_block = model.get("local_cost_index") or {}
    index = float(index_block.get("value") or 1.0)
    index_approved = bool(index_block.get("approved_by"))
    contingency_days = rules.get("requires_inspection_contingency_days")
    contingency_days = int(contingency_days) if contingency_days is not None else None

    def blocked(reason: str, code: str) -> RepairEstimate:
        return RepairEstimate(
            estimate_id="rep_" + config.sha256_of([property_id, condition_profile, "sqft_rule"])[:20],
            property_id=property_id,
            estimate_kind="STRATEGY_SQFT_MULTIPLIER",
            condition_profile=condition_profile or "UNKNOWN",
            total_low=0.0, total_base=0.0, total_high=0.0,
            overall_evidence_tier="NO_EVIDENCE",
            binding_offer_eligible=False,
            binding_offer_block_reasons=[reason],
            initial_offer_eligible=False,
            initial_offer_block_reasons=[reason],
            reason_codes=[code],
            local_cost_index=index,
            local_cost_index_approved=index_approved,
        )

    if not rules.get("enabled", False):
        return blocked("the per-sqft offer rule is disabled in policy", R.NO_REPAIR_BASIS)
    if not living_area_sqft or living_area_sqft <= 0:
        # Living area is the rule's only input. Without it there is no rule
        # answer -- which is a missing basis, not a missing property. The caller
        # falls back to a component scope; offer_model.py owns that decision.
        return blocked("living area is unknown, so the per-sqft rule has no input",
                       R.NO_REPAIR_BASIS)

    mapping = rules.get("condition_profile_to_multiplier") or {}
    rates = rules.get("usd_per_sqft") or {}
    key = mapping.get(condition_profile or "UNKNOWN") or mapping.get("UNKNOWN")
    rate = rates.get(key) if key else None
    if rate is None:
        return blocked(
            f"no multiplier maps to condition profile {condition_profile!r}",
            R.CONDITION_UNKNOWN,
        )

    base = float(rate) * float(living_area_sqft) * index
    spread = float(rules.get("range_spread_percent", 0)) / 100

    warnings = [str(rules.get("label_required", "SQFT_MULTIPLIER_ESTIMATE"))]
    reason_codes: list[str] = []
    if not index_approved:
        warnings.append("PLACEHOLDER_COSTS")
        reason_codes.append(R.PLACEHOLDER_COSTS_NOT_CALIBRATED)

    return RepairEstimate(
        estimate_id="rep_" + config.sha256_of([
            property_id, condition_profile or "UNKNOWN", key,
            round(float(living_area_sqft), 2), round(base, 2),
        ])[:20],
        property_id=property_id,
        estimate_kind="STRATEGY_SQFT_MULTIPLIER",
        condition_profile=condition_profile or "UNKNOWN",
        total_low=round(base * (1 - spread), 2),
        total_base=round(base, 2),
        total_high=round(base * (1 + spread), 2),
        overall_evidence_tier="LISTING_REMARKS_ONLY",
        binding_offer_eligible=False,
        binding_offer_block_reasons=[
            "a per-sqft multiplier cannot support a binding commitment; "
            "release of the inspection contingency requires a component scope"
        ],
        initial_offer_eligible=bool(rules.get("initial_offer_allowed", False)),
        initial_offer_block_reasons=[],
        required_inspection_contingency_days=contingency_days,
        markups={"multiplier_usd_per_sqft": float(rate), "multiplier_key": key,
                 "range_spread_percent": rules.get("range_spread_percent")},
        subtotals={"living_area_sqft": float(living_area_sqft)},
        missing_information=[{
            "item": "Interior access with recent photographs, or a component scope",
            "impact": "DECISIVE",
            "estimated_range_narrowing_usd": round(base * spread * 2, 2),
        }],
        confidence=float(rules.get("confidence", 0.4)),
        warnings=warnings,
        reason_codes=reason_codes,
        local_cost_index=index,
        local_cost_index_approved=index_approved,
    )


# --- Component scope --------------------------------------------------------

def estimate_repair(
    property_id: str,
    condition_profile: str,
    scope: Sequence[ScopeItem],
    *,
    condition_factors: Iterable[str] = (),
    contract_price: float | None = None,
    arv: float | None = None,
    professional_opinion_id: str | None = None,
    model: Mapping[str, Any] | None = None,
) -> RepairEstimate:
    """Component scope with evidence-sized contingency.

    Order is fixed: components → condition factors → general conditions →
    permits → overhead and profit → contingency. Applying contingency earlier
    understates the reserve.
    """
    model = model if model is not None else config.repair_model()
    components_catalog = model.get("components") or {}
    factors_catalog = model.get("condition_factors") or {}
    markups = model.get("markups") or {}
    contingency_table = model.get("contingency_percent_by_evidence") or {}
    evidence_rules = model.get("evidence_requirements") or {}
    index_block = model.get("local_cost_index") or {}
    index = float(index_block.get("value") or 1.0)
    index_approved = bool(index_block.get("approved_by"))

    warnings: list[str] = []
    reason_codes: list[str] = []
    blocks: list[str] = []
    # Blocks an initial offer as well as a binding one. Reserved for defects a
    # longer inspection window cannot fix: a component priced at zero because it
    # is not in the catalog, or a total that fails the plausibility ceiling.
    initial_blocks: list[str] = []

    if not index_approved:
        warnings.append("PLACEHOLDER_COSTS")
        reason_codes.append(R.PLACEHOLDER_COSTS_NOT_CALIBRATED)
        blocks.append("local cost index is not approved for this market")

    priced: list[ScopeItem] = []
    unpriced: list[str] = []
    for item in scope:
        if item.evidence_tier not in EVIDENCE_ORDER:
            # Ranks as NO_EVIDENCE, which is safe, but a typo should not look like
            # a deliberate statement about how little is known.
            warnings.append(f"UNRECOGNIZED_EVIDENCE_TIER:{item.evidence_tier}")
            if R.EVIDENCE_TIER_UNRECOGNIZED not in reason_codes:
                reason_codes.append(R.EVIDENCE_TIER_UNRECOGNIZED)

        catalog = components_catalog.get(item.component_id)
        if catalog is None:
            # Dropping it silently prices real work at zero, which lowers the
            # repair total, raises the MAO, and raises the offer. Unknown scope is
            # the one direction this model must never fail toward.
            warnings.append(f"UNKNOWN_COMPONENT:{item.component_id}")
            unpriced.append(item.component_id)
            continue
        item.unit = str(catalog.get("unit", ""))
        item.unit_cost_low = float(catalog["low"]) * index
        item.unit_cost_base = float(catalog["base"]) * index
        item.unit_cost_high = float(catalog["high"]) * index
        item.low = item.unit_cost_low * item.quantity
        item.base = item.unit_cost_base * item.quantity
        item.high = item.unit_cost_high * item.quantity
        priced.append(item)

    subtotal_low = sum(i.low for i in priced)
    subtotal_base = sum(i.base for i in priced)
    subtotal_high = sum(i.high for i in priced)

    applied_factors: list[dict[str, Any]] = []
    multiplier = 1.0
    for factor in condition_factors:
        value = factors_catalog.get(factor)
        if value is None:
            warnings.append(f"UNKNOWN_CONDITION_FACTOR:{factor}")
            continue
        multiplier *= float(value)
        applied_factors.append({"factor": factor, "multiplier": float(value)})

    after_factors_low = subtotal_low * multiplier
    after_factors_base = subtotal_base * multiplier
    after_factors_high = subtotal_high * multiplier

    def apply_markups(value: float) -> float:
        value *= 1 + float(markups.get("general_conditions_percent", 0)) / 100
        value *= 1 + float(markups.get("permits_and_professional_fees_percent", 0)) / 100
        value *= 1 + float(markups.get("contractor_overhead_and_profit_percent", 0)) / 100
        return value

    after_markups_low = apply_markups(after_factors_low)
    after_markups_base = apply_markups(after_factors_base)
    after_markups_high = apply_markups(after_factors_high)

    overall_tier = _weakest_weighted_tier(priced)
    contingency_percent = float(contingency_table.get(overall_tier, 50))

    total_low = after_markups_low * (1 + contingency_percent / 100)
    total_base = after_markups_base * (1 + contingency_percent / 100)
    total_high = after_markups_high * (1 + contingency_percent / 100)

    # --- Binding-offer eligibility -----------------------------------------

    if condition_profile == "UNKNOWN" or not condition_profile:
        reason_codes.append(R.CONDITION_UNKNOWN)
        blocks.append("condition profile is UNKNOWN")

    minimum_tier = str(evidence_rules.get("binding_offer_minimum_evidence", "INTERIOR_PHOTOS_RECENT"))
    threshold = evidence_rules.get("risk_threshold_contract_price_usd")
    if threshold is not None and contract_price is not None and contract_price >= float(threshold):
        minimum_tier = str(evidence_rules.get("binding_offer_minimum_evidence_above_risk_threshold", minimum_tier))

    if _tier_rank(overall_tier) < _tier_rank(minimum_tier):
        reason_codes.append(R.EVIDENCE_BELOW_MINIMUM)
        blocks.append(f"evidence tier {overall_tier} is below the required {minimum_tier}")

    needs_professional = (
        condition_profile == "STRUCTURAL"
        or any(i.component_id in STRUCTURAL_COMPONENTS for i in priced)
    )
    if needs_professional and evidence_rules.get("structural_requires_professional_opinion", True):
        if not professional_opinion_id:
            reason_codes.append(R.STRUCTURAL_OPINION_REQUIRED)
            blocks.append("structural scope requires a professional opinion")

    plausibility = model.get("plausibility") or {}
    share_ceiling = plausibility.get("max_repair_share_of_arv")
    if share_ceiling is not None and arv and arv > 0:
        share = total_base / arv
        if share > float(share_ceiling):
            # Caught here rather than downstream because by the time an absurd
            # rehab reaches the exit model it just looks like a deal that does
            # not work, and the unit error goes unnoticed.
            warnings.append(f"IMPLAUSIBLE_REPAIR_SHARE_OF_ARV:{share:.2f}")
            reason_codes.append(R.IMPLAUSIBLE_VALUE)
            detail = (
                f"repair total is {share:.1%} of ARV, above the {float(share_ceiling):.0%} "
                "plausibility ceiling; check scope quantities against their catalog units"
            )
            blocks.append(detail)
            initial_blocks.append(detail)

    if unpriced:
        reason_codes.append(R.COMPONENT_NOT_IN_CATALOG)
        detail = (
            f"{len(unpriced)} scope item(s) have no catalog entry and were priced at "
            f"zero: {', '.join(sorted(set(unpriced)))}"
        )
        blocks.append(detail)
        initial_blocks.append(detail)

    if not priced:
        reason_codes.append(R.EVIDENCE_BELOW_MINIMUM)
        blocks.append("no priced components")
        initial_blocks.append("no priced components")

    missing = _missing_information(priced, overall_tier, needs_professional, professional_opinion_id)
    confidence = round(max(0.05, 1.0 - contingency_percent / 100), 4)

    return RepairEstimate(
        # Identified by what it contains. An earlier version hashed only the
        # property, the component names, and the condition profile, so a 10-unit
        # scope and a 300-unit scope of the same components were one artifact —
        # as were the same scope before and after a contractor bid replaced a
        # guess, which is a 40% swing in the total.
        estimate_id="rep_" + config.sha256_of([
            property_id,
            condition_profile or "UNKNOWN",
            [i.to_dict() for i in priced],
            sorted(set(unpriced)),
            applied_factors,
            round(total_base, 2),
        ])[:20],
        property_id=property_id,
        estimate_kind="COMPONENT_SCOPE",
        condition_profile=condition_profile or "UNKNOWN",
        total_low=total_low,
        total_base=total_base,
        total_high=total_high,
        overall_evidence_tier=overall_tier,
        binding_offer_eligible=not blocks,
        binding_offer_block_reasons=blocks,
        initial_offer_eligible=not initial_blocks,
        initial_offer_block_reasons=initial_blocks,
        # A scope that clears the binding bar needs no contingency to carry it.
        # One that only clears the initial bar does, and the length is policy.
        required_inspection_contingency_days=None if not blocks else _contingency_days(model),
        components=priced,
        condition_factors_applied=applied_factors,
        markups={
            "general_conditions_percent": markups.get("general_conditions_percent"),
            "permits_percent": markups.get("permits_and_professional_fees_percent"),
            "overhead_profit_percent": markups.get("contractor_overhead_and_profit_percent"),
            "contingency_percent": contingency_percent,
            "contingency_basis": overall_tier,
            "order_applied": list(markups.get("order_of_application") or []),
        },
        subtotals={
            "components_subtotal_base": subtotal_base,
            "after_condition_factors_base": after_factors_base,
            "after_markups_base": after_markups_base,
        },
        missing_information=missing,
        confidence=confidence,
        warnings=warnings,
        reason_codes=reason_codes,
        local_cost_index=index,
        local_cost_index_approved=index_approved,
    )


def _contingency_days(model: Mapping[str, Any]) -> int | None:
    value = (model.get("strategy_multipliers") or {}).get("requires_inspection_contingency_days")
    return int(value) if value is not None else None


def _tier_rank(tier: str) -> int:
    try:
        return EVIDENCE_ORDER.index(tier)
    except ValueError:
        return 0


def _weakest_weighted_tier(items: Sequence[ScopeItem]) -> str:
    """Evidence tier weighted by dollar exposure.

    Not the best available tier across the scope: an inspection covering the
    roof says nothing about the foundation, and the contingency must reflect
    where the money actually is.
    """
    if not items:
        return "NO_EVIDENCE"
    total = sum(i.base for i in items)
    if total <= 0:
        return min((i.evidence_tier for i in items), key=_tier_rank)

    weighted = sum(_tier_rank(i.evidence_tier) * i.base for i in items) / total
    # Round down: partial evidence does not earn the next tier up.
    return EVIDENCE_ORDER[max(0, min(len(EVIDENCE_ORDER) - 1, int(weighted)))]


def _missing_information(
    items: Sequence[ScopeItem],
    overall_tier: str,
    needs_professional: bool,
    professional_opinion_id: str | None,
) -> list[dict[str, Any]]:
    missing: list[dict[str, Any]] = []
    if _tier_rank(overall_tier) < _tier_rank("INTERIOR_PHOTOS_RECENT"):
        missing.append({
            "item": "Interior access with recent photographs",
            "impact": "DECISIVE",
            "estimated_range_narrowing_usd": None,
        })
    if _tier_rank(overall_tier) < _tier_rank("INSPECTION_REPORT"):
        missing.append({"item": "Professional inspection report", "impact": "MATERIAL",
                        "estimated_range_narrowing_usd": None})
    if needs_professional and not professional_opinion_id:
        missing.append({"item": "Structural engineer opinion", "impact": "DECISIVE",
                        "estimated_range_narrowing_usd": None})

    weak = sorted(
        (i for i in items if _tier_rank(i.evidence_tier) <= _tier_rank("EXTERIOR_PHOTOS_ONLY")),
        key=lambda i: i.base, reverse=True,
    )[:3]
    for item in weak:
        missing.append({
            "item": f"Direct evidence for {item.component_id} (${item.base:,.0f} exposure)",
            "impact": "MATERIAL" if item.base > 5000 else "MINOR",
            "estimated_range_narrowing_usd": round(item.high - item.low, 2),
        })
    return missing
