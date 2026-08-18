"""Field provenance.

Every material derived value travels as a Fact carrying its evidence. A bare
number crossing a stage boundary is a defect: the audit trail cannot answer
"where did this come from" after the fact.

Mirrors shared/schemas/field_provenance.schema.json.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Iterable, Sequence


class Status(str, Enum):
    """What kind of thing this value is.

    FACT       reproducible from named inputs; re-running gives the same answer
    ESTIMATE   deterministic calculation over facts
    HYPOTHESIS model inference; cites evidence; never becomes a deal fact
    UNKNOWN    evidence absent or contradictory; a valid, publishable result
    """

    FACT = "fact"
    ESTIMATE = "estimate"
    HYPOTHESIS = "hypothesis"
    UNKNOWN = "unknown"


class EvidenceTier(str, Enum):
    T1_PRIMARY_RECORD = "T1_PRIMARY_RECORD"
    T2_CORROBORATED_PORTAL = "T2_CORROBORATED_PORTAL"
    T3_SINGLE_PORTAL = "T3_SINGLE_PORTAL"
    T4_UNSTRUCTURED_TEXT = "T4_UNSTRUCTURED_TEXT"
    T5_INFERRED = "T5_INFERRED"


TIER_WEIGHT: dict[EvidenceTier, float] = {
    EvidenceTier.T1_PRIMARY_RECORD: 1.00,
    EvidenceTier.T2_CORROBORATED_PORTAL: 0.75,
    EvidenceTier.T3_SINGLE_PORTAL: 0.50,
    EvidenceTier.T4_UNSTRUCTURED_TEXT: 0.30,
    EvidenceTier.T5_INFERRED: 0.15,
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ConflictingValue:
    source_record_id: str
    value: Any
    source_id: str | None = None
    observed_at: str | None = None


@dataclass
class Fact:
    """A value plus everything needed to defend it."""

    value: Any
    status: Status
    transformation_version: str
    unit: str | None = None
    null_reason: str | None = None
    evidence_tier: EvidenceTier | None = None
    source_record_ids: list[str] = field(default_factory=list)
    source_field_paths: list[str] = field(default_factory=list)
    raw_object_uris: list[str] = field(default_factory=list)
    fetched_at: str | None = None
    computed_at: str = field(default_factory=utc_now)
    model_version: str | None = None
    prompt_version: str | None = None
    policy_versions: list[str] = field(default_factory=list)
    confidence: float | None = None
    corroborating_source_ids: list[str] = field(default_factory=list)
    conflicting_values: list[ConflictingValue] = field(default_factory=list)
    permitted_use_decision: str | None = None
    approved_by: str | None = None
    approval_id: str | None = None
    alternative_explanation: str | None = None

    def __post_init__(self) -> None:
        if self.value is None and self.status is not Status.UNKNOWN and not self.null_reason:
            raise ValueError("a null value requires a null_reason")
        if self.status is Status.HYPOTHESIS:
            if self.model_version is None:
                raise ValueError("a hypothesis must name the model that produced it")
            if self.confidence is None:
                raise ValueError("a hypothesis must carry a confidence")
            if not self.alternative_explanation:
                raise ValueError("a hypothesis must state an alternative explanation")
        if self.confidence is not None and not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence {self.confidence} is outside [0, 1]")

    # --- Predicates ---------------------------------------------------------

    @property
    def is_known(self) -> bool:
        return self.status is not Status.UNKNOWN and self.value is not None

    @property
    def is_usable_as_fact(self) -> bool:
        """Only facts and estimates may be consumed as inputs downstream.

        A hypothesis may be displayed alongside its evidence. It may not silently
        become an input to a calculation.
        """
        return self.status in (Status.FACT, Status.ESTIMATE) and self.value is not None

    @property
    def has_conflict(self) -> bool:
        return bool(self.conflicting_values)

    @property
    def tier_weight(self) -> float:
        return TIER_WEIGHT.get(self.evidence_tier, 0.0) if self.evidence_tier else 0.0

    # --- Construction -------------------------------------------------------

    @classmethod
    def unknown(cls, reason_code: str, *, transformation_version: str, unit: str | None = None) -> "Fact":
        """The correct result when evidence is absent. Not a failure."""
        return cls(
            value=None,
            status=Status.UNKNOWN,
            null_reason=reason_code,
            transformation_version=transformation_version,
            unit=unit,
            confidence=0.0,
        )

    @classmethod
    def observed(
        cls,
        value: Any,
        *,
        transformation_version: str,
        source_record_ids: Sequence[str],
        source_field_paths: Sequence[str] = (),
        evidence_tier: EvidenceTier = EvidenceTier.T3_SINGLE_PORTAL,
        fetched_at: str | None = None,
        unit: str | None = None,
        confidence: float | None = None,
        permitted_use_decision: str | None = None,
    ) -> "Fact":
        return cls(
            value=value,
            status=Status.FACT,
            transformation_version=transformation_version,
            source_record_ids=list(source_record_ids),
            source_field_paths=list(source_field_paths),
            evidence_tier=evidence_tier,
            fetched_at=fetched_at,
            unit=unit,
            confidence=confidence if confidence is not None else TIER_WEIGHT.get(evidence_tier, 0.5),
            permitted_use_decision=permitted_use_decision,
        )

    @classmethod
    def computed(
        cls,
        value: Any,
        *,
        transformation_version: str,
        inputs: Iterable["Fact"] = (),
        unit: str | None = None,
        policy_versions: Sequence[str] = (),
        confidence: float | None = None,
    ) -> "Fact":
        """An estimate derived from other facts.

        Confidence defaults to the weakest input, because a calculation is no
        more reliable than the shakiest number feeding it.

        Every input must already be usable. `require_usable` guards *unwrapping* a
        hypothesis, but composition was the path that mattered: passing a
        hypothesis in here produced an ESTIMATE, which `require_usable` then
        happily unwrapped — laundering model inference into a calculation input in
        one call, with the hypothesis's own source_record_ids attached so the
        provenance pointed at real records for a value no record contains.

        A calculation over a hypothesis is a programming error, not a runtime
        condition, so this raises. To derive a value from a hypothesis for display,
        use `derived_hypothesis`, which stays a hypothesis.
        """
        inputs = list(inputs)
        unusable = [i for i in inputs if not i.is_usable_as_fact]
        if unusable:
            kinds = ", ".join(sorted({i.status.value for i in unusable}))
            raise ValueError(
                f"cannot compute an estimate from {len(unusable)} unusable input(s) "
                f"[{kinds}]; a hypothesis or unknown may not become a calculation input"
            )
        ids: list[str] = []
        paths: list[str] = []
        for item in inputs:
            ids.extend(item.source_record_ids)
            paths.extend(item.source_field_paths)
        derived_confidence = confidence
        if derived_confidence is None:
            confidences = [i.confidence for i in inputs if i.confidence is not None]
            derived_confidence = min(confidences) if confidences else None
        tiers = [i.evidence_tier for i in inputs if i.evidence_tier is not None]
        weakest_tier = min(tiers, key=lambda t: TIER_WEIGHT[t]) if tiers else None
        return cls(
            value=value,
            status=Status.ESTIMATE,
            transformation_version=transformation_version,
            source_record_ids=sorted(set(ids)),
            source_field_paths=sorted(set(paths)),
            evidence_tier=weakest_tier,
            unit=unit,
            policy_versions=list(policy_versions),
            confidence=derived_confidence,
        )

    @classmethod
    def hypothesis(
        cls,
        value: Any,
        *,
        transformation_version: str,
        model_version: str,
        confidence: float,
        alternative_explanation: str,
        source_record_ids: Sequence[str] = (),
        evidence_tier: EvidenceTier = EvidenceTier.T4_UNSTRUCTURED_TEXT,
        prompt_version: str | None = None,
    ) -> "Fact":
        return cls(
            value=value,
            status=Status.HYPOTHESIS,
            transformation_version=transformation_version,
            model_version=model_version,
            prompt_version=prompt_version,
            confidence=confidence,
            alternative_explanation=alternative_explanation,
            source_record_ids=list(source_record_ids),
            evidence_tier=evidence_tier,
        )

    @classmethod
    def derived_hypothesis(
        cls,
        value: Any,
        *,
        transformation_version: str,
        inputs: Iterable["Fact"],
        model_version: str,
        alternative_explanation: str,
        unit: str | None = None,
        prompt_version: str | None = None,
    ) -> "Fact":
        """A value computed from at least one hypothesis. Stays a hypothesis.

        The honest shape for "what would the number be if the inference holds":
        displayable beside its evidence, still barred from being an input.
        Confidence is the weakest contributing confidence.
        """
        inputs = list(inputs)
        confidences = [i.confidence for i in inputs if i.confidence is not None]
        tiers = [i.evidence_tier for i in inputs if i.evidence_tier is not None]
        return cls(
            value=value,
            status=Status.HYPOTHESIS,
            transformation_version=transformation_version,
            model_version=model_version,
            prompt_version=prompt_version,
            confidence=min(confidences) if confidences else 0.0,
            alternative_explanation=alternative_explanation,
            source_record_ids=sorted({r for i in inputs for r in i.source_record_ids}),
            source_field_paths=sorted({p for i in inputs for p in i.source_field_paths}),
            evidence_tier=min(tiers, key=lambda t: TIER_WEIGHT[t]) if tiers else None,
            unit=unit,
        )

    # --- Conflict handling --------------------------------------------------

    def with_conflicts(self, conflicts: Iterable[ConflictingValue]) -> "Fact":
        """Attach disagreeing source values.

        Conflicts are preserved, never collapsed. A conflicting fact keeps its
        chosen value but drops in confidence, because the disagreement is real
        information about how much to trust it.
        """
        conflicts = list(conflicts)
        if not conflicts:
            return self
        penalized = self.confidence
        if penalized is not None:
            penalized = round(penalized * 0.6, 4)
        return Fact(
            **{**asdict_shallow(self), "conflicting_values": conflicts, "confidence": penalized}
        )

    def corroborated_by(self, source_ids: Sequence[str]) -> "Fact":
        """Raise the tier when genuinely independent sources agree.

        Two portals republishing one upstream feed are one source. The caller
        is responsible for establishing independence before calling this.
        """
        if not source_ids:
            return self
        if self.status is Status.HYPOTHESIS:
            # Sources can agree with an inference without making it an observation.
            # Raising its tier to CORROBORATED_PORTAL would label model output as
            # portal evidence in the audit trail.
            raise ValueError("a hypothesis cannot be corroborated into a higher evidence tier")
        merged = sorted(set([*self.corroborating_source_ids, *source_ids]))
        tier = self.evidence_tier
        if tier is EvidenceTier.T3_SINGLE_PORTAL:
            tier = EvidenceTier.T2_CORROBORATED_PORTAL
        raised = min(1.0, (self.confidence or 0.5) + 0.2)
        return Fact(
            **{
                **asdict_shallow(self),
                "corroborating_source_ids": merged,
                "evidence_tier": tier,
                "confidence": round(raised, 4),
            }
        )

    # --- Serialization ------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        data["evidence_tier"] = self.evidence_tier.value if self.evidence_tier else None
        data["conflicting_values"] = [asdict(c) for c in self.conflicting_values]
        return data


def asdict_shallow(fact: Fact) -> dict[str, Any]:
    """Field values without recursing into dataclass children."""
    return {f: getattr(fact, f) for f in fact.__dataclass_fields__}


def weakest(*facts: Fact) -> float | None:
    """Lowest confidence across facts. A chain is as strong as its weakest link."""
    values = [f.confidence for f in facts if f.confidence is not None]
    return min(values) if values else None


def require_usable(fact: Fact, name: str) -> Any:
    """Unwrap a fact that must be usable as an input, or raise.

    Guards the boundary where a hypothesis would otherwise leak into a
    calculation and become indistinguishable from an observation.
    """
    if not fact.is_usable_as_fact:
        raise ValueError(
            f"{name} is {fact.status.value} and cannot be used as a calculation input"
            + (f" ({fact.null_reason})" if fact.null_reason else "")
        )
    return fact.value
