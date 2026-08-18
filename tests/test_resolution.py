"""Address normalization and entity resolution.

The failure being guarded against: merging two properties that are not the same
one. A wrong merge corrupts the comp set, the underwriting, and eventually the
contract — and it is invisible once it has happened.
"""
from __future__ import annotations

import pytest

from engine.errors import R
from engine.resolution import (
    Candidate,
    address_key,
    normalize_address,
    normalize_listing_status,
    normalize_property_type,
    resolve,
)
from engine.resolution.address import normalize_apn, street_block_key
from engine.resolution.entity_resolution import (
    _numeric_similarity,
    canonical_listing_view,
    detect_conflicts,
    score_pair,
)


# --- Numeric similarity -----------------------------------------------------
# A similarity that is not monotonic reads as a rounding quirk and behaves as a
# preference for the wrong pair. Nothing covered this function before, which is
# how a jump upward at the tolerance boundary survived.

def test_identical_values_are_perfectly_similar():
    assert _numeric_similarity(1500.0, 1500.0, 10) == 1.0


def test_similarity_decreases_monotonically_with_difference():
    """More different must never score as more alike."""
    previous = 1.01
    for step in range(0, 400):
        other = 1000.0 * (1 + step / 200)
        current = _numeric_similarity(1000.0, other, 10)
        assert current <= previous + 1e-12, (
            f"similarity rose from {previous} to {current} at {step / 2}% larger"
        )
        previous = current


def test_similarity_is_continuous_across_the_tolerance_boundary():
    """The two segments join at the tolerance; a step there is an artefact."""
    # 1000 vs 1111.11 is a 10.0% difference against the larger value.
    just_inside = _numeric_similarity(1000.0, 1111.0, 10)
    just_outside = _numeric_similarity(1000.0, 1112.0, 10)
    assert abs(just_inside - just_outside) < 0.01


def test_a_total_mismatch_scores_zero():
    assert _numeric_similarity(1.0, 1e12, 10) == pytest.approx(0.0, abs=1e-6)


def test_similarity_is_symmetric():
    assert _numeric_similarity(1500.0, 1800.0, 10) == _numeric_similarity(1800.0, 1500.0, 10)


def test_a_missing_measurement_yields_no_opinion():
    """None means unknown, and unknown is not similarity zero."""
    assert _numeric_similarity(None, 1500.0, 10) is None
    assert _numeric_similarity(1500.0, None, 10) is None


def test_a_smaller_living_area_gap_never_scores_below_a_larger_one():
    """The behaviour the monotonicity bug actually broke, at the pair level."""
    close = score_pair(
        candidate("s1", living_area_sqft=1000, address_line_1="1 A St"),
        candidate("s2", living_area_sqft=1095, address_line_1="1 A St", source_id="apify_zillow_x"),
    )
    far = score_pair(
        candidate("s1", living_area_sqft=1000, address_line_1="1 A St"),
        candidate("s2", living_area_sqft=1120, address_line_1="1 A St", source_id="apify_zillow_x"),
    )
    assert close.match_score >= far.match_score


# --- Address normalization --------------------------------------------------

@pytest.mark.parametrize("raw,expected", [
    ("123 North Main Street", "123 N MAIN ST"),
    ("123 n main st", "123 N MAIN ST"),
    ("123 N. Main St.", "123 N MAIN ST"),
    ("456 SOUTHWEST OAK AVENUE", "456 SW OAK AVE"),
    ("789 East Elm Boulevard", "789 E ELM BLVD"),
])
def test_equivalent_forms_normalize_identically(raw, expected):
    assert normalize_address(raw).line_1 == expected


@pytest.mark.parametrize("raw,designator,number", [
    ("123 Main St Apt 4B", "APT", "4B"),
    ("123 Main St #12", "UNIT", "12"),
    ("123 Main St Unit B", "UNIT", "B"),
    ("123 Main St Suite 200", "STE", "200"),
    ("123 Main St Lot 7", "LOT", "7"),
])
def test_unit_is_extracted_and_removed_from_the_street_line(raw, designator, number):
    result = normalize_address(raw)
    assert result.unit_designator == designator
    assert result.unit_number == number
    assert "APT" not in (result.line_1 or "") or designator != "APT"


def test_explicit_unit_argument_wins():
    result = normalize_address("123 Main St", unit="Apt 9")
    assert result.unit_designator == "APT" and result.unit_number == "9"


def test_zip_plus_four_is_split():
    result = normalize_address("1 Main St", postal_code="75201-1234")
    assert result.postal_code == "75201" and result.postal_code_plus4 == "1234"


def test_unparseable_zip_becomes_null_with_a_warning():
    result = normalize_address("1 Main St", postal_code="ABCDE")
    assert result.postal_code is None
    assert "POSTAL_CODE_UNPARSEABLE" in result.warnings


def test_po_box_is_flagged_as_not_a_property_address():
    result = normalize_address("P.O. Box 123")
    assert result.is_po_box
    assert "PO_BOX_NOT_A_PROPERTY_ADDRESS" in result.warnings


def test_missing_street_line_is_not_usable_for_matching():
    result = normalize_address(None, city="Dallas", state_code="TX", postal_code="75201")
    assert not result.usable_for_matching
    assert "MISSING_STREET_LINE" in result.warnings


def test_address_key_includes_the_unit():
    """Two units at one street address are two properties."""
    a = address_key(normalize_address("123 Main St Apt 1", postal_code="75201"))
    b = address_key(normalize_address("123 Main St Apt 2", postal_code="75201"))
    assert a != b


def test_street_block_key_ignores_the_unit():
    a = street_block_key(normalize_address("123 Main St Apt 1", postal_code="75201"))
    b = street_block_key(normalize_address("123 Main St Apt 2", postal_code="75201"))
    assert a == b


def test_apn_normalization_strips_formatting_and_scopes_by_county():
    assert normalize_apn("123-45-678") == "12345678"
    assert normalize_apn("123-45-678", county_fips="48113") == "48113:12345678"
    assert normalize_apn(None) is None


def test_same_apn_string_in_two_counties_does_not_collide():
    assert normalize_apn("100", county_fips="48113") != normalize_apn("100", county_fips="48085")


# --- Vocabulary mapping -----------------------------------------------------

@pytest.mark.parametrize("raw,source,expected", [
    ("Single Family Residential", "apify_redfin_x", "SFR_DETACHED"),
    ("single_family", "apify_zillow_x", "SFR_DETACHED"),
    ("Townhouse", "apify_redfin_x", "SFR_ATTACHED"),
    ("Condominium", "apify_homes_x", "CONDO"),
])
def test_property_types_map_to_the_canonical_vocabulary(raw, source, expected):
    assert normalize_property_type(raw, source)[0] == expected


def test_unmapped_property_type_is_null_with_a_reason_not_a_guess():
    value, reason = normalize_property_type("Fractional Timeshare Interest", "apify_redfin_x")
    assert value is None
    assert reason == "UNMAPPED_SOURCE_VALUE"


def test_multifamily_resolves_to_an_ambiguous_sentinel_not_a_type():
    value, _ = normalize_property_type("Multi-Family (2-4 unit)", "apify_redfin_x")
    assert value == "SMALL_MULTIFAMILY_AMBIGUOUS"


def test_manufactured_home_is_ambiguous_until_title_status_is_known():
    """Real versus chattel changes conveyance entirely."""
    value, _ = normalize_property_type("Mobile/Manufactured Home", "apify_redfin_x")
    assert value == "MANUFACTURED_AMBIGUOUS"


@pytest.mark.parametrize("raw,source,expected", [
    ("active", "apify_redfin_x", "ACTIVE"),
    ("for_sale", "apify_zillow_x", "ACTIVE"),
    ("pending", "apify_redfin_x", "PENDING"),
    ("recently_sold", "apify_zillow_x", "SOLD"),
    ("pre_foreclosure", "apify_zillow_x", "FORECLOSURE_PROCESS"),
])
def test_statuses_map_to_the_canonical_vocabulary(raw, source, expected):
    assert normalize_listing_status(raw, source)[0] == expected


def test_unmapped_status_becomes_unknown_with_a_reason():
    value, reason = normalize_listing_status("mysteriously_delisted", "apify_redfin_x")
    assert value == "UNKNOWN" and reason == "UNMAPPED_SOURCE_VALUE"


def test_foreclosure_label_is_never_a_sale():
    assert normalize_listing_status("foreclosed", "apify_zillow_x")[0] == "FORECLOSURE_PROCESS"


# --- Pairwise scoring -------------------------------------------------------

def candidate(record_id: str, **overrides) -> Candidate:
    base = dict(source_record_id=record_id, source_id="apify_redfin_x",
                address_line_1="123 N Main St", city="Dallas", state_code="TX",
                postal_code="75201", living_area_sqft=1500, year_built=1975, bedrooms=3)
    base.update(overrides)
    return Candidate.from_record(base)


def test_identical_addresses_auto_merge():
    decision = score_pair(candidate("s1"), candidate("s2", source_id="apify_zillow_x"))
    assert decision.decision == "AUTO_MERGED"


def test_matching_apn_short_circuits_to_a_merge():
    decision = score_pair(
        candidate("s1", apn="123-45-678", county_fips="48113", address_line_1="1 A St"),
        candidate("s2", apn="12345678", county_fips="48113", address_line_1="99 Different Rd"),
    )
    assert decision.decision == "AUTO_MERGED"
    assert decision.match_score == 1.0


def test_different_units_never_merge():
    decision = score_pair(
        candidate("s1", address_line_1="123 N Main St Apt 1"),
        candidate("s2", address_line_1="123 N Main St Apt 2"),
    )
    assert decision.decision == "NOT_MERGED"
    assert R.MERGE_BELOW_THRESHOLD in decision.reason_codes


def test_unit_present_on_only_one_side_is_held_not_merged():
    decision = score_pair(
        candidate("s1", address_line_1="123 N Main St"),
        candidate("s2", address_line_1="123 N Main St Apt 3"),
    )
    assert decision.decision == "HELD_FOR_REVIEW"


def test_unrelated_addresses_do_not_merge():
    decision = score_pair(
        candidate("s1", address_line_1="123 N Main St"),
        candidate("s2", address_line_1="987 W Oak Blvd", postal_code="75202"),
    )
    assert decision.decision == "NOT_MERGED"


def test_conflicting_year_built_lowers_the_score():
    same = score_pair(candidate("s1"), candidate("s2")).match_score
    different = score_pair(candidate("s1"), candidate("s2", year_built=1999)).match_score
    assert different < same


# --- Clustering -------------------------------------------------------------

def test_two_sources_for_one_property_form_one_cluster():
    clusters = resolve([candidate("s1"), candidate("s2", source_id="apify_zillow_x")])
    assert len(clusters) == 1
    assert set(clusters[0].source_record_ids) == {"s1", "s2"}


def test_a_held_pair_holds_the_whole_cluster():
    """Partial confidence is not a licence to merge the confident subset."""
    clusters = resolve([
        candidate("s1"),
        candidate("s2", source_id="apify_zillow_x"),
        candidate("s3", address_line_1="123 N Main St Apt 5"),
    ])
    assert len(clusters) == 1
    assert clusters[0].decision.decision == "HELD_FOR_REVIEW"
    assert clusters[0].decision.reversible


def test_distinct_properties_stay_separate():
    clusters = resolve([
        candidate("s1"),
        candidate("s2", address_line_1="500 W Oak Ave", postal_code="75202"),
    ])
    assert len(clusters) == 2


def test_clustering_is_order_independent():
    a = resolve([candidate("s1"), candidate("s2", source_id="apify_zillow_x")])
    b = resolve([candidate("s2", source_id="apify_zillow_x"), candidate("s1")])
    assert {c.cluster_id for c in a} == {c.cluster_id for c in b}


def test_empty_input_produces_no_clusters():
    assert resolve([]) == []


# --- Conflicts --------------------------------------------------------------

def test_material_conflicts_are_surfaced_not_resolved():
    members = [candidate("s1", living_area_sqft=1500),
               candidate("s2", source_id="apify_zillow_x", living_area_sqft=1800)]
    conflicts = detect_conflicts(members)
    area = next(c for c in conflicts if c["field"] == "living_area_sqft")
    assert area["material"] is True
    assert len(area["values"]) == 2


def test_conflicting_cluster_records_a_reason_code():
    clusters = resolve([
        candidate("s1", living_area_sqft=1500),
        candidate("s2", source_id="apify_zillow_x", living_area_sqft=1900),
    ])
    cluster = clusters[0]
    assert any(c["material"] for c in cluster.conflicts)
    assert R.SOURCE_CONFLICT_UNRESOLVED in cluster.decision.reason_codes


def test_multi_unit_candidates_are_flagged():
    clusters = resolve([candidate("s1", address_line_1="123 N Main St Apt 1")])
    assert "POSSIBLE_MULTI_UNIT" in clusters[0].flags


# --- Canonical view ---------------------------------------------------------

def test_canonical_view_prefers_the_freshest_observation():
    members = [
        candidate("s1", source_status="active", source_price=250000,
                  source_observed_at="2026-08-01T00:00:00+00:00"),
        candidate("s2", source_id="apify_zillow_x", source_status="pending", source_price=250000,
                  source_observed_at="2026-08-10T00:00:00+00:00"),
    ]
    view = canonical_listing_view(members)
    assert view["status"] == "PENDING"
    assert view["status_conflict_present"] is True


def test_canonical_view_flags_a_price_conflict():
    members = [
        candidate("s1", source_price=250000, source_observed_at="2026-08-01T00:00:00+00:00"),
        candidate("s2", source_id="apify_zillow_x", source_price=262000,
                  source_observed_at="2026-08-02T00:00:00+00:00"),
    ]
    assert canonical_listing_view(members)["price_conflict_present"] is True


def test_canonical_view_does_not_replace_source_assertions():
    """The view is derived; the members keep their own values."""
    members = [
        candidate("s1", source_status="active", source_observed_at="2026-08-01T00:00:00+00:00"),
        candidate("s2", source_id="apify_zillow_x", source_status="pending",
                  source_observed_at="2026-08-10T00:00:00+00:00"),
    ]
    canonical_listing_view(members)
    assert members[0].source_status_raw == "active"
    assert members[1].source_status_raw == "pending"


# --- Blocking-key anchors ---------------------------------------------------
# `street_block_key` used to build its own anchor and reject only the exact string
# "None|None", so a city with no state produced "123 MAIN ST|SPRINGFIELD|None" —
# and there is a Springfield in roughly thirty states, every one colliding there.

def test_a_block_key_needs_a_complete_geographic_anchor():
    partial = normalize_address("123 Main St", city="Springfield", state_code=None,
                                postal_code=None)
    assert not partial.usable_for_matching
    assert address_key(partial) is None
    assert street_block_key(partial) is None


def test_a_state_without_a_city_is_not_an_anchor_either():
    partial = normalize_address("123 Main St", city=None, state_code="TX", postal_code=None)
    assert street_block_key(partial) is None


def test_no_key_ever_contains_a_null_component():
    """A key with "None" in it collides across every record missing that part."""
    for city, state, postal in (("Springfield", None, None), (None, "TX", None),
                                (None, None, None), ("Springfield", "", "")):
        address = normalize_address("123 Main St", city=city, state_code=state,
                                    postal_code=postal)
        for key in (address_key(address), street_block_key(address)):
            assert key is None or "None" not in key


def test_a_complete_anchor_still_produces_a_key():
    by_zip = normalize_address("123 Main St", postal_code="75201")
    by_city_state = normalize_address("123 Main St", city="Dallas", state_code="TX")
    assert street_block_key(by_zip) and address_key(by_zip)
    assert street_block_key(by_city_state) and address_key(by_city_state)


def test_two_springfields_in_different_states_do_not_share_a_key():
    il = normalize_address("123 Main St", city="Springfield", state_code="IL")
    mo = normalize_address("123 Main St", city="Springfield", state_code="MO")
    assert street_block_key(il) != street_block_key(mo)
