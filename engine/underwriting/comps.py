"""Comp selection and valuation.

Candidate generation is broad; selection is narrow, and every exclusion carries
a reason code. An unshown candidate is a defect — the artifact must show what was
considered and why each was dropped.

Failure is a valid output. When minimum evidence is unmet the result is blocked,
not a wider range.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from statistics import median, pstdev
from typing import Any, Iterable, Mapping, Sequence

from .. import config
from ..errors import ConfigError, R, Stop

CALCULATION_VERSION = "comp-selector@1.2.0"

NON_ARMS_LENGTH = {
    "FORECLOSURE_TRUSTEE_SALE", "SHERIFF_SALE", "TAX_DEED",
    "INTRAFAMILY_OR_RELATED_PARTY", "QUITCLAIM_NO_CONSIDERATION",
    "ESTATE_BULK_PORTFOLIO", "REO_BULK_PORTFOLIO",
}


@dataclass
class Adjustment:
    kind: str
    amount_usd: float
    basis: str
    percent_of_price: float | None = None
    evidence_pointer: str | None = None


@dataclass
class CompCandidate:
    candidate_id: str
    source_record_ids: list[str]
    sold_price: float | None = None
    sold_date: date | None = None
    property_type: str | None = None
    living_area_sqft: float | None = None
    lot_area_sqft: float | None = None
    bedrooms: float | None = None
    bathrooms: float | None = None
    year_built: int | None = None
    distance_miles: float | None = None
    condition_profile: str | None = None
    # How finished the property was when it sold. ARV is the renovated value, so
    # this decides whether the sale is evidence for the number being computed.
    # One of RENOVATED_FULL | UPDATED_PARTIAL | ORIGINAL_DATED |
    # DISTRESSED_OR_TEARDOWN | UNKNOWN.
    renovation_grade: str | None = None
    same_submarket: bool | None = None
    transaction_type: str | None = None
    arms_length: bool | None = None
    concessions_known: bool | None = None
    verification_state: str = "CANDIDATE_ONLY"
    corroborating_source_ids: list[str] = field(default_factory=list)
    address_display: str | None = None
    property_id: str | None = None

    # populated by selection
    similarity_score: float | None = None
    adjustments: list[Adjustment] = field(default_factory=list)
    adjusted_price: float | None = None
    net_adjustment_percent: float | None = None
    gross_adjustment_percent: float | None = None
    included: bool = False
    exclusion_reason_code: str | None = None
    exclusion_note: str | None = None
    exception_approval_id: str | None = None
    confidence: float | None = None
    # Resolved against the analysis's as-of date and recorded, so the artifact
    # reports the age the calculation actually used rather than the age at the
    # moment someone happens to serialize it.
    sale_age_months_at_analysis: float | None = None
    # Whether this comp satisfies the strict practitioner bands. Recorded per
    # candidate so the artifact shows which comps the valuation actually rests
    # on, alongside the ones that only widened it.
    within_strict_bands: bool | None = None
    strict_band_failures: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "property_id": self.property_id,
            "source_record_ids": list(self.source_record_ids),
            "address_display": self.address_display,
            "sold_price": self.sold_price,
            "sold_date": self.sold_date.isoformat() if self.sold_date else None,
            "property_type": self.property_type,
            "living_area_sqft": self.living_area_sqft,
            "lot_area_sqft": self.lot_area_sqft,
            "bedrooms": self.bedrooms,
            "bathrooms": self.bathrooms,
            "year_built": self.year_built,
            "distance_miles": self.distance_miles,
            "sale_age_months": (
                self.sale_age_months_at_analysis
                if self.sale_age_months_at_analysis is not None
                else self.sale_age_months()
            ),
            "condition_profile": self.condition_profile,
            "renovation_grade": self.renovation_grade,
            "same_submarket": self.same_submarket,
            "within_strict_bands": self.within_strict_bands,
            "strict_band_failures": list(self.strict_band_failures),
            "transaction_type": self.transaction_type,
            "arms_length": self.arms_length,
            "concessions_known": self.concessions_known,
            "verification_state": self.verification_state,
            "corroborating_source_ids": list(self.corroborating_source_ids),
            "similarity_score": self.similarity_score,
            "adjustments": [
                {
                    "kind": a.kind, "amount_usd": a.amount_usd, "basis": a.basis,
                    "percent_of_price": a.percent_of_price,
                    "evidence_pointer": a.evidence_pointer,
                }
                for a in self.adjustments
            ],
            "adjusted_price": self.adjusted_price,
            "net_adjustment_percent": self.net_adjustment_percent,
            "gross_adjustment_percent": self.gross_adjustment_percent,
            "included": self.included,
            "exclusion_reason_code": self.exclusion_reason_code,
            "exclusion_note": self.exclusion_note,
            "exception_approval_id": self.exception_approval_id,
            "confidence": self.confidence,
        }

    def sale_age_months(self, *, as_of: date | None = None) -> float | None:
        if self.sold_date is None:
            return None
        as_of = as_of or datetime.now(timezone.utc).date()
        return round((as_of - self.sold_date).days / 30.44, 2)


@dataclass
class Subject:
    property_id: str
    property_type: str | None = None
    living_area_sqft: float | None = None
    lot_area_sqft: float | None = None
    bedrooms: float | None = None
    bathrooms: float | None = None
    year_built: int | None = None
    condition_profile: str | None = None


@dataclass
class CompSet:
    comp_set_id: str
    property_id: str
    market_id: str
    stage: str
    candidates: list[CompCandidate]
    valuation_low: float | None
    valuation_base: float | None
    valuation_high: float | None
    valuation_conservative: float | None
    dispersion_cv: float | None
    evidence_passed: bool
    evidence_failures: list[str]
    confidence: float | None
    policy_version: str
    calculation_version: str = CALCULATION_VERSION
    valuation_method: str = "TRIMMED_RANGE_WITH_WEIGHTED_BASE"
    base_method: str = "SIMILARITY_WEIGHTED_MEAN"
    reason_codes: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def included(self) -> list[CompCandidate]:
        return [c for c in self.candidates if c.included]

    @property
    def stop(self) -> Stop | None:
        """A CompSet that failed its evidence check is a stop, not a value."""
        if self.evidence_passed:
            return None
        primary = self.reason_codes[0] if self.reason_codes else R.INSUFFICIENT_COUNT
        return Stop(
            status="blocked",
            primary_reason_code=primary,
            contributing_reason_codes=tuple(self.reason_codes[1:]),
            detail="; ".join(self.evidence_failures),
            missing_evidence=tuple(self.evidence_failures),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "comp_set_id": self.comp_set_id,
            "property_id": self.property_id,
            "market_id": self.market_id,
            "stage": self.stage,
            "policy_version": self.policy_version,
            "calculation_version": self.calculation_version,
            "valuation_basis": "ARV_RENOVATED",
            "candidates": [c.to_dict() for c in self.candidates],
            "included_comp_ids": [c.candidate_id for c in self.included],
            "valuation": {
                "low": self.valuation_low,
                "base": self.valuation_base,
                "high": self.valuation_high,
                "conservative_case": self.valuation_conservative,
                "method": self.valuation_method,
                "base_method": self.base_method,
                "dispersion_cv": self.dispersion_cv,
            },
            "evidence_check": {
                "passed": self.evidence_passed,
                "comp_count": len(self.included),
                "corroborated_count": sum(1 for c in self.included if c.verification_state == "CORROBORATED"),
                "within_strict_bands_count": sum(1 for c in self.included if c.within_strict_bands),
                "renovated_grade_count": sum(
                    1 for c in self.included if c.renovation_grade == "RENOVATED_FULL"
                ),
                "failures": list(self.evidence_failures),
            },
            "confidence": self.confidence,
            "reason_codes": list(self.reason_codes),
            "created_at": self.created_at,
        }


# --- Filtering --------------------------------------------------------------

def _exclude(candidate: CompCandidate, code: str, note: str) -> None:
    candidate.included = False
    candidate.exclusion_reason_code = code
    candidate.exclusion_note = note


def _apply_hard_filters(
    candidate: CompCandidate, subject: Subject, policy: Mapping[str, Any], as_of: date
) -> bool:
    """Return True when the candidate survives. Records a reason when it does not."""
    hard = policy.get("hard_filters") or {}
    ceilings = policy.get("tolerance_ceilings") or {}

    if hard.get("require_source_record_id", True) and not candidate.source_record_ids:
        _exclude(candidate, "COMP_MISSING_REQUIRED_FIELD", "no source record id")
        return False

    if candidate.sold_price is None or candidate.sold_price <= 0:
        _exclude(candidate, "COMP_MISSING_REQUIRED_FIELD", "no sold price")
        return False

    if candidate.sold_date is None:
        _exclude(candidate, "COMP_MISSING_REQUIRED_FIELD", "no sold date")
        return False

    if candidate.property_id and candidate.property_id == subject.property_id:
        _exclude(candidate, "COMP_DUPLICATE_OF_SUBJECT", "candidate is the subject property")
        return False

    if hard.get("same_property_type", True):
        if candidate.property_type is None or subject.property_type is None:
            _exclude(candidate, "COMP_PROPERTY_TYPE_MISMATCH", "property type unknown on one side")
            return False
        if candidate.property_type != subject.property_type:
            _exclude(candidate, "COMP_PROPERTY_TYPE_MISMATCH",
                     f"{candidate.property_type} vs subject {subject.property_type}")
            return False
        if candidate.property_type.endswith("_AMBIGUOUS"):
            _exclude(candidate, "COMP_PROPERTY_TYPE_MISMATCH", "ambiguous property type cannot be a comp")
            return False

    excluded_types = set(hard.get("exclude_transaction_types") or NON_ARMS_LENGTH)
    if candidate.transaction_type and candidate.transaction_type in excluded_types:
        _exclude(candidate, "COMP_NOT_ARMS_LENGTH", f"transaction type {candidate.transaction_type}")
        return False

    if hard.get("arms_length_required", True) and candidate.arms_length is False:
        _exclude(candidate, "COMP_NOT_ARMS_LENGTH", "recorded as not arms-length")
        return False

    age = candidate.sale_age_months(as_of=as_of)
    max_age = ceilings.get("sale_age_months")
    if max_age is not None and age is not None and age > float(max_age):
        _exclude(candidate, "COMP_SALE_TOO_OLD", f"{age} months old, ceiling {max_age}")
        return False

    max_radius = ceilings.get("radius_miles")
    if max_radius is not None and candidate.distance_miles is not None:
        if candidate.distance_miles > float(max_radius):
            _exclude(candidate, "COMP_OUTSIDE_RADIUS",
                     f"{candidate.distance_miles} mi, ceiling {max_radius} mi")
            return False

    if not _within_percent(candidate.living_area_sqft, subject.living_area_sqft,
                           ceilings.get("living_area_sqft_percent")):
        _exclude(candidate, "COMP_SIZE_OUT_OF_TOLERANCE", "living area outside the ceiling")
        return False

    if not _within_percent(candidate.lot_area_sqft, subject.lot_area_sqft,
                           ceilings.get("lot_area_sqft_percent")):
        _exclude(candidate, "COMP_LOT_OUT_OF_TOLERANCE", "lot area outside the ceiling")
        return False

    if not _within_absolute(candidate.year_built, subject.year_built, ceilings.get("year_built_years")):
        _exclude(candidate, "COMP_AGE_OUT_OF_TOLERANCE", "year built outside the ceiling")
        return False

    if not _within_absolute(candidate.bedrooms, subject.bedrooms, ceilings.get("bedrooms_delta")):
        _exclude(candidate, "COMP_BED_BATH_OUT_OF_TOLERANCE", "bedroom count outside the ceiling")
        return False

    if not _within_absolute(candidate.bathrooms, subject.bathrooms, ceilings.get("bathrooms_delta")):
        _exclude(candidate, "COMP_BED_BATH_OUT_OF_TOLERANCE", "bathroom count outside the ceiling")
        return False

    grade_rules = policy.get("renovation_grade") or {}
    if grade_rules.get("enabled", True):
        excluded = set(grade_rules.get("excluded_grades") or ())
        if candidate.renovation_grade in excluded:
            # A distressed sale is a comp for what the subject is worth today,
            # not for what it is worth renovated. Including one drags the ARV
            # toward the as-is value that the repair deduction then removes
            # again from the same number.
            _exclude(candidate,
                     str(grade_rules.get("exclusion_reason_code", "COMP_CONDITION_GRADE_EXCLUDED")),
                     f"renovation grade {candidate.renovation_grade} is not ARV evidence")
            return False

    return True


def _evaluate_strict_bands(
    candidate: CompCandidate,
    subject: Subject,
    policy: Mapping[str, Any],
    *,
    as_of: date,
    regime: str | None,
) -> None:
    """Record whether a comp meets the strict practitioner bands.

    Never excludes. A comp outside these is still usable evidence with a lower
    rank; what the bands drive is the count check in `select_comps`, which is
    what stops a valuation resting entirely on distant or stale sales.

    Unknowns are treated by which side they are on, and the asymmetry is the
    point:

      candidate side  a failure. The comp has not shown it belongs in the strict
                      set, and unproven is not the same as proven.
      subject side    unassessable, not a failure. One missing field on the
                      subject would otherwise fail this band for every candidate
                      at once and block the deal on a fact about our own record
                      rather than about any comp.

    Both are recorded, so an operator reading the artifact can tell "this comp is
    too far away" from "we never learned the subject's bathroom count".
    """
    strict = policy.get("strict_bands") or {}
    if not strict:
        candidate.within_strict_bands = None
        return

    failures: list[str] = []
    unassessable: list[str] = []

    radius = strict.get("radius_miles")
    if radius is not None:
        if candidate.distance_miles is None:
            failures.append("distance unknown")
        elif candidate.distance_miles > float(radius):
            failures.append(f"{candidate.distance_miles} mi beyond {radius} mi")

    max_days = _strict_sale_age_days(policy, regime)
    if max_days is not None:
        age_months = candidate.sale_age_months(as_of=as_of)
        if age_months is None:
            failures.append("sale date unknown")
        elif age_months * 30.44 > float(max_days):
            failures.append(f"{age_months:.1f} months beyond {max_days} days")

    size_percent = strict.get("living_area_sqft_percent")
    if size_percent is not None:
        if subject.living_area_sqft is None:
            unassessable.append("subject living area unknown")
        elif candidate.living_area_sqft is None:
            failures.append("living area unknown")
        elif not _within_percent(candidate.living_area_sqft, subject.living_area_sqft, size_percent):
            failures.append(f"living area beyond {size_percent}%")

    for label, value, reference, key in (
        ("bedrooms", candidate.bedrooms, subject.bedrooms, "bedrooms_delta"),
        ("bathrooms", candidate.bathrooms, subject.bathrooms, "bathrooms_delta"),
    ):
        delta = strict.get(key)
        if delta is None:
            continue
        if reference is None:
            unassessable.append(f"subject {label} unknown")
        elif value is None:
            failures.append(f"{label} unknown")
        elif not _within_absolute(value, reference, delta):
            failures.append(f"{label} differ by more than {delta}")

    if strict.get("require_same_submarket") and candidate.same_submarket is False:
        failures.append("different submarket")

    candidate.strict_band_failures = failures + [f"unassessable: {u}" for u in unassessable]
    candidate.within_strict_bands = not failures


def _strict_sale_age_days(policy: Mapping[str, Any], regime: str | None) -> float | None:
    """Recency window, tightened in a shifting-rate market.

    A comp does not age by the calendar alone. When rates are moving, a sale from
    four months ago describes a different buyer pool than today's.
    """
    strict = policy.get("strict_bands") or {}
    by_regime = strict.get("sale_age_days_by_regime") or {}
    if regime and regime in by_regime:
        return float(by_regime[regime])
    value = strict.get("sale_age_days")
    return float(value) if value is not None else None


def _within_percent(value: float | None, reference: float | None, ceiling_percent: Any) -> bool:
    if value is None or reference is None or ceiling_percent is None or reference == 0:
        return True
    return abs(value - reference) / abs(reference) * 100 <= float(ceiling_percent)


def _within_absolute(value: Any, reference: Any, ceiling: Any) -> bool:
    if value is None or reference is None or ceiling is None:
        return True
    return abs(float(value) - float(reference)) <= float(ceiling)


# --- Similarity and adjustment ---------------------------------------------

def _similarity(
    candidate: CompCandidate,
    subject: Subject,
    policy: Mapping[str, Any],
    *,
    as_of: date | None = None,
) -> float:
    """Similarity across the dimensions that can actually be compared.

    `as_of` is threaded through rather than defaulted to today. The sale-age term
    reads it, so the same call replays to the same number tomorrow — which is the
    whole point of passing an as-of date into an analysis.

    The completeness penalty is the other half. Averaging only over known
    dimensions rewards ignorance: a candidate with one attribute that happens to
    match exactly averages to 1.0 and outranks a fully described comp that differs
    slightly on six. The same trap `deal_score_model.yaml` names explicitly when it
    refuses to impute a missing feature to a favourable value.
    """
    preferred = policy.get("preferred_bands") or {}
    similarity_rules = policy.get("similarity") or {}
    scores: list[float] = []
    dimensions = 0

    def band_score(value: Any, reference: Any, band: Any, *, percent: bool) -> None:
        nonlocal dimensions
        if band is None:
            return          # the policy does not rank on this dimension at all
        dimensions += 1
        if value is None or reference is None:
            return          # comparable in principle, unknown in this candidate
        if percent:
            if reference == 0:
                return
            delta = abs(float(value) - float(reference)) / abs(float(reference)) * 100
        else:
            delta = abs(float(value) - float(reference))
        scores.append(max(0.0, 1.0 - delta / (float(band) * 2)))

    band_score(candidate.living_area_sqft, subject.living_area_sqft,
               preferred.get("living_area_sqft_percent"), percent=True)
    band_score(candidate.lot_area_sqft, subject.lot_area_sqft,
               preferred.get("lot_area_sqft_percent"), percent=True)
    band_score(candidate.year_built, subject.year_built, preferred.get("year_built_years"), percent=False)
    band_score(candidate.bedrooms, subject.bedrooms, preferred.get("bedrooms_delta"), percent=False)
    band_score(candidate.bathrooms, subject.bathrooms, preferred.get("bathrooms_delta"), percent=False)

    if preferred.get("radius_miles"):
        dimensions += 1
        if candidate.distance_miles is not None:
            scores.append(max(0.0, 1.0 - candidate.distance_miles / (float(preferred["radius_miles"]) * 2)))

    if preferred.get("sale_age_months"):
        dimensions += 1
        age = candidate.sale_age_months(as_of=as_of)
        if age is not None:
            scores.append(max(0.0, 1.0 - age / (float(preferred["sale_age_months"]) * 2)))

    grade_rules = policy.get("renovation_grade") or {}
    grade_weights = grade_rules.get("similarity_weight_by_grade") or {}
    if grade_rules.get("enabled", True) and grade_weights:
        # A renovated sale is the evidence ARV is defined against; a dated one
        # is evidence for a different number and ranks accordingly. Scored as a
        # dimension rather than a filter so a market with thin renovated stock
        # still produces a valuation, at visibly lower confidence.
        dimensions += 1
        weight = grade_weights.get(candidate.renovation_grade)
        if weight is not None:
            scores.append(float(weight))

    if not scores:
        return 0.0

    raw = sum(scores) / len(scores)

    if not similarity_rules.get("completeness_penalty_enabled", True) or dimensions == 0:
        return round(raw, 4)

    minimum = int(similarity_rules.get("minimum_evaluable_dimensions", 0))
    if len(scores) < minimum:
        # Too little to compare. Not an exclusion — the hard filters and the
        # minimum-evidence check own that — but it must not rank well.
        return 0.0

    floor = float(similarity_rules.get("completeness_floor", 0.5))
    completeness = max(floor, len(scores) / dimensions)
    return round(raw * completeness, 4)


def _apply_adjustments(
    candidate: CompCandidate, subject: Subject, policy: Mapping[str, Any]
) -> bool:
    """Apply bounded adjustments. Returns False when a ceiling is exceeded.

    Uncapped adjustment lets arithmetic rescue a comp set that should have
    failed. When the ceiling is hit, the honest answer is exclusion.
    """
    rules = policy.get("adjustments") or {}
    base_price = candidate.sold_price or 0.0
    if base_price <= 0:
        return False

    max_single = float(rules.get("max_single_adjustment_percent", 100))

    # Concessions: unknown is a confidence penalty, not a silent zero.
    concession = rules.get("concession_adjustment") or {}
    if concession.get("enabled") and candidate.concessions_known is False:
        candidate.confidence = min(candidate.confidence or 1.0, 0.6)

    net = sum(a.amount_usd for a in candidate.adjustments)
    gross = sum(abs(a.amount_usd) for a in candidate.adjustments)

    for adjustment in candidate.adjustments:
        percent = abs(adjustment.amount_usd) / base_price * 100
        adjustment.percent_of_price = round(percent, 3)
        if percent > max_single:
            _exclude(candidate, "COMP_ADJUSTMENT_CEILING_EXCEEDED",
                     f"{adjustment.kind} adjustment is {percent:.1f}% of price, ceiling {max_single}%")
            return False

    net_percent = net / base_price * 100
    gross_percent = gross / base_price * 100
    candidate.net_adjustment_percent = round(net_percent, 3)
    candidate.gross_adjustment_percent = round(gross_percent, 3)

    max_net = float(rules.get("max_total_net_adjustment_percent", 100))
    max_gross = float(rules.get("max_total_gross_adjustment_percent", 100))
    if abs(net_percent) > max_net:
        _exclude(candidate, "COMP_ADJUSTMENT_CEILING_EXCEEDED",
                 f"net adjustment {net_percent:.1f}% exceeds {max_net}%")
        return False
    if gross_percent > max_gross:
        _exclude(candidate, "COMP_ADJUSTMENT_CEILING_EXCEEDED",
                 f"gross adjustment {gross_percent:.1f}% exceeds {max_gross}%")
        return False

    candidate.adjusted_price = round(base_price + net, 2)
    return True


# --- Selection --------------------------------------------------------------

def select_comps(
    subject: Subject,
    candidates: Sequence[CompCandidate],
    *,
    stage: str = "PRELIMINARY",
    market_id: str = "UNSPECIFIED",
    policy: Mapping[str, Any] | None = None,
    as_of: date | None = None,
    exception_approvals: Mapping[str, str] | None = None,
    regime: str | None = None,
) -> CompSet:
    """Filter, adjust, and value. Every exclusion carries a reason code."""
    policy = policy if policy is not None else config.comp_policy()
    as_of = as_of or datetime.now(timezone.utc).date()
    exception_approvals = exception_approvals or {}
    stage_key = "final_underwriting" if stage == "FINAL" else "preliminary_underwriting"
    minimums = (policy.get("minimum_evidence") or {}).get(stage_key) or {}
    corroboration = policy.get("corroboration") or {}
    strict = policy.get("strict_bands") or {}
    grade_rules = policy.get("renovation_grade") or {}
    count_rules = policy.get("comp_count") or {}

    working = list(candidates)

    for candidate in working:
        candidate.included = True
        candidate.exclusion_reason_code = None
        # Pinned before any filtering, so an excluded candidate still reports the
        # age that excluded it.
        candidate.sale_age_months_at_analysis = candidate.sale_age_months(as_of=as_of)
        if candidate.candidate_id in exception_approvals:
            candidate.exception_approval_id = exception_approvals[candidate.candidate_id]

        if not _apply_hard_filters(candidate, subject, policy, as_of):
            continue

        # Sold evidence: a portal record is a candidate until corroborated.
        if corroboration.get("scraped_sold_is_candidate_only", True):
            if candidate.verification_state == "CONTRADICTED":
                _exclude(candidate, "COMP_SOURCE_CONFLICT_UNRESOLVED", "sold evidence contradicted")
                continue
            if stage == "FINAL" and candidate.verification_state != "CORROBORATED":
                if candidate.exception_approval_id is None:
                    _exclude(candidate, "COMP_UNCORROBORATED_SOLD_RECORD",
                             "final underwriting requires corroborated sale evidence")
                    continue

        _evaluate_strict_bands(candidate, subject, policy, as_of=as_of, regime=regime)
        candidate.similarity_score = _similarity(candidate, subject, policy, as_of=as_of)
        if candidate.confidence is None:
            candidate.confidence = (
                0.9 if candidate.verification_state == "CORROBORATED"
                else float(corroboration.get("uncorroborated_penalty_confidence", 0.35))
            )
        if grade_rules.get("enabled", True) and candidate.renovation_grade in (None, "UNKNOWN"):
            penalty = grade_rules.get("unknown_grade_confidence_penalty")
            if penalty is not None:
                candidate.confidence = round(candidate.confidence * float(penalty), 4)
        if not _apply_adjustments(candidate, subject, policy):
            continue
        candidate.included = True

    # Same sale from two sources is one comp.
    _drop_duplicate_sales(working)

    # Three to five comps. Past five, each additional one is further away or
    # older by construction — it is in the set because the close ones ran out.
    # Keeping the best five is selection, not truncation, so the surplus carries
    # its own reason code rather than vanishing.
    _cap_comp_count(working, count_rules)

    included = [c for c in working if c.included]
    prices = [c.adjusted_price for c in included if c.adjusted_price is not None]

    failures: list[str] = []
    reason_codes: list[str] = []

    required_count = int(minimums.get("min_comps", 0))
    if len(included) < required_count:
        failures.append(f"{len(included)} comps, {required_count} required")
        reason_codes.append(R.INSUFFICIENT_COUNT)

    corroborated = sum(1 for c in included if c.verification_state == "CORROBORATED")
    required_corroborated = int(minimums.get("min_corroborated_comps", 0))
    if corroborated < required_corroborated:
        failures.append(f"{corroborated} corroborated comps, {required_corroborated} required")
        reason_codes.append(R.INSUFFICIENT_CORROBORATION)

    strict_count = sum(1 for c in included if c.within_strict_bands)
    required_strict = int((strict.get("min_comps_within_strict_bands") or {}).get(stage_key, 0))
    if required_strict and strict_count < required_strict:
        # The count that matters. A set can clear min_comps on distant, stale
        # comps and still be a valuation nobody would defend on a call.
        failures.append(
            f"{strict_count} comps inside the strict bands "
            f"({_strict_band_summary(policy, regime)}), {required_strict} required"
        )
        reason_codes.append(R.STRICT_BAND_COMPLIANCE_FAILED)

    renovated = sum(1 for c in included if c.renovation_grade == "RENOVATED_FULL")
    required_renovated = int((grade_rules.get("min_renovated_grade_comps") or {}).get(stage_key, 0))
    if grade_rules.get("enabled", True) and required_renovated and renovated < required_renovated:
        failures.append(
            f"{renovated} fully renovated comps, {required_renovated} required to "
            "establish a renovated value"
        )
        reason_codes.append(R.RENOVATED_GRADE_EVIDENCE_MISSING)

    dispersion = _coefficient_of_variation(prices)
    max_cv = minimums.get("max_dispersion_coefficient_of_variation")
    if max_cv is not None and dispersion is not None and dispersion > float(max_cv):
        failures.append(f"dispersion {dispersion:.3f} exceeds {max_cv}")
        reason_codes.append(R.DISPERSION_EXCEEDED)

    valuation = _value(included, policy) if prices and not failures else (None, None, None, None)
    low, base, high, conservative = valuation

    confidences = [c.confidence for c in included if c.confidence is not None]
    set_confidence = round(sum(confidences) / len(confidences), 4) if confidences else None
    if dispersion is not None and set_confidence is not None:
        set_confidence = round(set_confidence * max(0.4, 1.0 - dispersion), 4)

    target_strict = strict.get("target_comps_within_strict_bands")
    penalty = strict.get("below_target_confidence_penalty")
    if set_confidence is not None and target_strict and penalty and strict_count < int(target_strict):
        # A valuation resting on one close comp and three distant ones is a real
        # valuation with a real weakness. It says so in the confidence rather
        # than by refusing to produce a number.
        set_confidence = round(set_confidence * float(penalty), 4)

    return CompSet(
        comp_set_id=f"cmp_{config.sha256_of([subject.property_id, stage, sorted(c.candidate_id for c in included)])[:20]}",
        property_id=subject.property_id,
        market_id=market_id,
        stage=stage,
        candidates=working,
        valuation_low=low,
        valuation_base=base,
        valuation_high=high,
        valuation_conservative=conservative,
        dispersion_cv=dispersion,
        evidence_passed=not failures,
        evidence_failures=failures,
        confidence=set_confidence,
        policy_version=str(policy.get("version", "UNVERSIONED")),
        valuation_method=str(
            (policy.get("valuation_output") or {}).get(
                "method", "TRIMMED_RANGE_WITH_WEIGHTED_BASE")
        ),
        base_method=resolve_base_method(policy)[0],
        reason_codes=reason_codes,
    )


def _cap_comp_count(candidates: list[CompCandidate], rules: Mapping[str, Any]) -> None:
    """Keep the best `max_comps_used` by similarity; record the rest as surplus."""
    cap = rules.get("max_comps_used")
    if cap is None:
        return
    included = [c for c in candidates if c.included]
    if len(included) <= int(cap):
        return
    ordered = sorted(
        included,
        # candidate_id breaks ties, so the same input set always yields the same
        # five comps rather than whichever order the source happened to return.
        key=lambda c: (-(c.similarity_score or 0.0), c.candidate_id),
    )
    for surplus in ordered[int(cap):]:
        _exclude(surplus,
                 str(rules.get("surplus_exclusion_reason_code", "COMP_BEYOND_MAX_COUNT")),
                 f"ranked below the top {int(cap)} by similarity")


def _strict_band_summary(policy: Mapping[str, Any], regime: str | None) -> str:
    strict = policy.get("strict_bands") or {}
    days = _strict_sale_age_days(policy, regime)
    return (
        f"{strict.get('radius_miles')} mi / {days:.0f} days / "
        f"±{strict.get('living_area_sqft_percent')}% size"
        if days is not None else "strict bands"
    )


def _drop_duplicate_sales(candidates: list[CompCandidate]) -> None:
    """One sale is one comp, however many sources reported it."""
    seen: dict[tuple[Any, ...], CompCandidate] = {}
    for candidate in candidates:
        if not candidate.included:
            continue
        key = (candidate.property_id or candidate.address_display,
               candidate.sold_date, round(candidate.sold_price or 0, -2))
        if key in seen and key[0] is not None:
            keeper = seen[key]
            # Keep the better-verified record; drop the other with a reason.
            if candidate.verification_state == "CORROBORATED" and keeper.verification_state != "CORROBORATED":
                _exclude(keeper, "COMP_DUPLICATE_OF_OTHER_COMP", f"same sale as {candidate.candidate_id}")
                seen[key] = candidate
            else:
                _exclude(candidate, "COMP_DUPLICATE_OF_OTHER_COMP", f"same sale as {keeper.candidate_id}")
        else:
            seen[key] = candidate


def _coefficient_of_variation(prices: Sequence[float]) -> float | None:
    if len(prices) < 2:
        return None
    mean = sum(prices) / len(prices)
    if mean == 0:
        return None
    return round(pstdev(prices) / mean, 4)


def _percentile(values: Sequence[float], percentile: float) -> float:
    """Linear-interpolation percentile. Deterministic across platforms."""
    if not values:
        raise ValueError("percentile of an empty sequence")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * (percentile / 100.0)
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def _weighted_mean(prices: Sequence[float], weights: Sequence[float]) -> float:
    return sum(p * w for p, w in zip(prices, weights)) / sum(weights)


def _weighted_median(prices: Sequence[float], weights: Sequence[float]) -> float:
    """The price at which half the similarity weight sits on either side.

    Interpolated at an exact half-weight boundary so the answer does not depend
    on the order two equally weighted comps happened to arrive in.
    """
    ordered = sorted(zip(prices, weights))
    half = sum(w for _, w in ordered) / 2
    cumulative = 0.0
    for index, (price, weight) in enumerate(ordered):
        cumulative += weight
        if cumulative > half:
            return price
        if cumulative == half:
            return (price + ordered[min(index + 1, len(ordered) - 1)][0]) / 2
    return ordered[-1][0]


# Every base method this module implements. comp_policy.yaml names one of them,
# and the calculation refuses a name it cannot honour: producing a number by an
# arithmetic nobody declared is worse than producing none.
BASE_METHODS = {
    "SIMILARITY_WEIGHTED_MEAN": _weighted_mean,
    "SIMILARITY_WEIGHTED_MEDIAN": _weighted_median,
}
ZERO_WEIGHT_FALLBACKS = {
    "UNWEIGHTED_MEDIAN": median,
}


def resolve_base_method(policy: Mapping[str, Any] | None = None) -> tuple[str, str]:
    """The declared base method and zero-weight fallback, both checked.

    Raises rather than returning a default, because a valuation policy naming an
    arithmetic this engine does not implement is a configuration defect and the
    friendly reading of it is the one that prices a real deal wrongly.
    """
    policy = policy if policy is not None else config.comp_policy()
    rules = policy.get("valuation_output") or {}
    base_method = str(rules.get("base_method", "SIMILARITY_WEIGHTED_MEAN"))
    fallback = str(rules.get("base_method_fallback", "UNWEIGHTED_MEDIAN"))
    if base_method not in BASE_METHODS:
        raise ConfigError(
            R.POLICY_PACK_MISSING,
            f"comp_policy.yaml:valuation_output.base_method is {base_method!r}, "
            f"which this engine does not implement (has {sorted(BASE_METHODS)})",
        )
    if fallback not in ZERO_WEIGHT_FALLBACKS:
        raise ConfigError(
            R.POLICY_PACK_MISSING,
            f"comp_policy.yaml:valuation_output.base_method_fallback is {fallback!r}, "
            f"which this engine does not implement (has {sorted(ZERO_WEIGHT_FALLBACKS)})",
        )
    return base_method, fallback


def _value(
    included: Sequence[CompCandidate], policy: Mapping[str, Any]
) -> tuple[float | None, float | None, float | None, float | None]:
    """Low / base / high / conservative from the included set."""
    rules = policy.get("valuation_output") or {}
    rounding = int(rules.get("round_to_nearest_usd", 1000))
    prices = [c.adjusted_price for c in included if c.adjusted_price is not None]
    if not prices:
        return None, None, None, None

    low = _percentile(prices, float(rules.get("low_percentile", 20)))
    high = _percentile(prices, float(rules.get("high_percentile", 80)))

    base_method, fallback_method = resolve_base_method(policy)
    weights = [(c.similarity_score or 0.5) for c in included]
    if sum(weights) > 0:
        base = BASE_METHODS[base_method](prices, weights)
    else:
        # Nothing to weight by. A degenerate set, not a valuation.
        base = ZERO_WEIGHT_FALLBACKS[fallback_method](prices)

    def rnd(value: float) -> float:
        return float(round(value / rounding) * rounding) if rounding else round(value, 2)

    low_r, base_r, high_r = rnd(low), rnd(base), rnd(high)
    # The offer ceiling is built on the conservative case, never the base.
    conservative = rnd(low_r * 0.6 + base_r * 0.4)
    return low_r, base_r, high_r, conservative
