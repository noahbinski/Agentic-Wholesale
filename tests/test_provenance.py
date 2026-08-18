"""Field provenance.

The boundary being enforced: a model's inference can be displayed with its
evidence, but it can never become an input to a calculation. Once a hypothesis
is indistinguishable from an observation, nothing downstream can be defended.
"""
from __future__ import annotations

import pytest

from engine.provenance import (
    ConflictingValue,
    EvidenceTier,
    Fact,
    Status,
    require_usable,
    weakest,
)

VERSION = "test@1.0.0"


# --- Construction -----------------------------------------------------------

def test_observed_fact_carries_its_evidence():
    fact = Fact.observed(250_000, transformation_version=VERSION,
                         source_record_ids=["src_1"], source_field_paths=["price"],
                         evidence_tier=EvidenceTier.T3_SINGLE_PORTAL)
    assert fact.status is Status.FACT
    assert fact.source_record_ids == ["src_1"]
    assert fact.is_usable_as_fact


def test_unknown_is_a_valid_result():
    fact = Fact.unknown("DATA_QUALITY.REQUIRED_FIELD_MISSING", transformation_version=VERSION)
    assert fact.status is Status.UNKNOWN
    assert not fact.is_known
    assert fact.null_reason


def test_null_value_requires_a_reason():
    with pytest.raises(ValueError, match="null_reason"):
        Fact(value=None, status=Status.FACT, transformation_version=VERSION)


def test_hypothesis_requires_model_confidence_and_an_alternative():
    with pytest.raises(ValueError):
        Fact(value="HEAVY", status=Status.HYPOTHESIS, transformation_version=VERSION)

    fact = Fact.hypothesis("HEAVY", transformation_version=VERSION, model_version="m@1",
                           confidence=0.6, alternative_explanation="remarks may be boilerplate")
    assert fact.status is Status.HYPOTHESIS


def test_confidence_must_be_a_probability():
    with pytest.raises(ValueError):
        Fact.observed(1, transformation_version=VERSION, source_record_ids=[], confidence=1.5)


# --- The fact / hypothesis boundary -----------------------------------------

def test_hypothesis_is_not_usable_as_a_calculation_input():
    fact = Fact.hypothesis("HEAVY", transformation_version=VERSION, model_version="m@1",
                           confidence=0.9, alternative_explanation="alt")
    assert not fact.is_usable_as_fact
    with pytest.raises(ValueError, match="cannot be used as a calculation input"):
        require_usable(fact, "condition_profile")


def test_unknown_is_not_usable_as_an_input():
    fact = Fact.unknown("DATA_QUALITY.REQUIRED_FIELD_MISSING", transformation_version=VERSION)
    with pytest.raises(ValueError):
        require_usable(fact, "living_area_sqft")


def test_fact_and_estimate_are_usable():
    observed = Fact.observed(1500, transformation_version=VERSION, source_record_ids=["s"])
    assert require_usable(observed, "sqft") == 1500

    computed = Fact.computed(3000, transformation_version=VERSION, inputs=[observed])
    assert require_usable(computed, "derived") == 3000


# --- Derivation -------------------------------------------------------------

def test_computed_fact_inherits_the_weakest_input_confidence():
    strong = Fact.observed(1, transformation_version=VERSION, source_record_ids=["a"], confidence=0.9)
    weak = Fact.observed(2, transformation_version=VERSION, source_record_ids=["b"], confidence=0.3)
    derived = Fact.computed(3, transformation_version=VERSION, inputs=[strong, weak])
    assert derived.confidence == 0.3


def test_computed_fact_inherits_the_weakest_evidence_tier():
    primary = Fact.observed(1, transformation_version=VERSION, source_record_ids=["a"],
                            evidence_tier=EvidenceTier.T1_PRIMARY_RECORD)
    text = Fact.observed(2, transformation_version=VERSION, source_record_ids=["b"],
                         evidence_tier=EvidenceTier.T4_UNSTRUCTURED_TEXT)
    derived = Fact.computed(3, transformation_version=VERSION, inputs=[primary, text])
    assert derived.evidence_tier is EvidenceTier.T4_UNSTRUCTURED_TEXT


def test_computed_fact_accumulates_source_records():
    a = Fact.observed(1, transformation_version=VERSION, source_record_ids=["s1"])
    b = Fact.observed(2, transformation_version=VERSION, source_record_ids=["s2"])
    derived = Fact.computed(3, transformation_version=VERSION, inputs=[a, b])
    assert set(derived.source_record_ids) == {"s1", "s2"}


def test_weakest_confidence_across_facts():
    a = Fact.observed(1, transformation_version=VERSION, source_record_ids=[], confidence=0.9)
    b = Fact.observed(2, transformation_version=VERSION, source_record_ids=[], confidence=0.4)
    assert weakest(a, b) == 0.4


# --- Conflicts and corroboration --------------------------------------------

def test_conflicts_are_preserved_not_collapsed():
    fact = Fact.observed(1500, transformation_version=VERSION, source_record_ids=["s1"], confidence=0.8)
    with_conflict = fact.with_conflicts([ConflictingValue("s2", 1800, source_id="zillow")])
    assert with_conflict.has_conflict
    assert with_conflict.value == 1500, "the chosen value survives"
    assert with_conflict.conflicting_values[0].value == 1800, "the disagreement survives too"


def test_conflict_reduces_confidence():
    fact = Fact.observed(1500, transformation_version=VERSION, source_record_ids=["s1"], confidence=0.8)
    assert fact.with_conflicts([ConflictingValue("s2", 1800)]).confidence < 0.8


def test_empty_conflict_list_is_a_no_op():
    fact = Fact.observed(1, transformation_version=VERSION, source_record_ids=["s1"], confidence=0.8)
    assert fact.with_conflicts([]) is fact


def test_corroboration_raises_the_tier_and_confidence():
    single = Fact.observed(300_000, transformation_version=VERSION, source_record_ids=["s1"],
                           evidence_tier=EvidenceTier.T3_SINGLE_PORTAL, confidence=0.5)
    corroborated = single.corroborated_by(["county_recorder"])
    assert corroborated.evidence_tier is EvidenceTier.T2_CORROBORATED_PORTAL
    assert corroborated.confidence > single.confidence
    assert "county_recorder" in corroborated.corroborating_source_ids


def test_corroboration_with_no_sources_is_a_no_op():
    fact = Fact.observed(1, transformation_version=VERSION, source_record_ids=["s1"])
    assert fact.corroborated_by([]) is fact


def test_tier_weight_orders_evidence_correctly():
    primary = Fact.observed(1, transformation_version=VERSION, source_record_ids=[],
                            evidence_tier=EvidenceTier.T1_PRIMARY_RECORD)
    inferred = Fact.observed(1, transformation_version=VERSION, source_record_ids=[],
                             evidence_tier=EvidenceTier.T5_INFERRED)
    assert primary.tier_weight > inferred.tier_weight


# --- Serialization ----------------------------------------------------------

def test_serialization_matches_the_schema_shape():
    fact = Fact.observed(250_000, transformation_version=VERSION, source_record_ids=["s1"],
                         source_field_paths=["price"], unit="USD")
    data = fact.to_dict()
    for key in ("value", "status", "source_record_ids", "transformation_version",
                "confidence", "evidence_tier", "conflicting_values"):
        assert key in data
    assert data["status"] == "fact"


def test_serialized_hypothesis_names_its_model():
    fact = Fact.hypothesis("HEAVY", transformation_version=VERSION, model_version="m@2",
                           confidence=0.55, alternative_explanation="alt")
    assert fact.to_dict()["model_version"] == "m@2"


# --- Composition cannot launder a hypothesis --------------------------------
# `require_usable` guards unwrapping. Composition was the unguarded path: a
# hypothesis passed into Fact.computed produced an ESTIMATE, which require_usable
# then unwrapped — carrying the hypothesis's own source_record_ids, so the
# provenance pointed at real records for a value no record contains.

def a_hypothesis() -> Fact:
    return Fact.hypothesis(
        180_000, transformation_version=VERSION, model_version="m@1",
        confidence=0.4, alternative_explanation="could be a different parcel",
        source_record_ids=["src_1"],
    )


def test_an_estimate_cannot_be_computed_from_a_hypothesis():
    with pytest.raises(ValueError, match="calculation input"):
        Fact.computed(180_000, transformation_version=VERSION, inputs=[a_hypothesis()])


def test_an_estimate_cannot_be_computed_from_an_unknown():
    unknown = Fact.unknown("COMPS.INSUFFICIENT_COUNT", transformation_version=VERSION)
    with pytest.raises(ValueError):
        Fact.computed(1, transformation_version=VERSION, inputs=[unknown])


def test_one_bad_input_among_good_ones_still_refuses():
    good = Fact.observed(1, transformation_version=VERSION, source_record_ids=["s1"])
    with pytest.raises(ValueError):
        Fact.computed(1, transformation_version=VERSION, inputs=[good, a_hypothesis(), good])


def test_deriving_from_a_hypothesis_stays_a_hypothesis():
    """The honest shape for 'what would the number be if the inference holds'."""
    derived = Fact.derived_hypothesis(
        200_000, transformation_version=VERSION, inputs=[a_hypothesis()],
        model_version="m@1", alternative_explanation="the inference may not hold",
    )
    assert derived.status is Status.HYPOTHESIS
    assert not derived.is_usable_as_fact
    with pytest.raises(ValueError):
        require_usable(derived, "arv")


def test_a_hypothesis_cannot_be_corroborated_into_portal_evidence():
    """Sources agreeing with an inference does not make it an observation."""
    with pytest.raises(ValueError, match="evidence tier"):
        a_hypothesis().corroborated_by(["src_2", "src_3"])


def test_computing_from_facts_and_estimates_still_works():
    observed = Fact.observed(100, transformation_version=VERSION, source_record_ids=["s1"])
    estimate = Fact.computed(200, transformation_version=VERSION, inputs=[observed])
    combined = Fact.computed(300, transformation_version=VERSION, inputs=[observed, estimate])
    assert combined.is_usable_as_fact
    assert require_usable(combined, "total") == 300
