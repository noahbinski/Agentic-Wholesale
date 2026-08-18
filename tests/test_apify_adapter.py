"""The Apify adapter against a synthetic fixture.

This is the ingestion path end to end: adapt → contract-test → field-filter →
resolve. The fixture deliberately contains an injection payload, geographic
leakage, a null price, restricted media, and a unit number, so each control is
actually exercised rather than merely described.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
INTEGRATIONS = ROOT / "integrations" / "apify"
if str(INTEGRATIONS) not in sys.path:
    sys.path.insert(0, str(INTEGRATIONS))

from engine.errors import R  # noqa: E402
from engine.policy import source_gate  # noqa: E402
from engine.resolution import Candidate, normalize_property_type, resolve  # noqa: E402
from engine.validation.contract_tests import (  # noqa: E402
    FieldContract,
    observed_paths,
    run_contract_tests,
    schema_fingerprint,
)

FIXTURE_DIR = ROOT / "tests" / "fixtures" / "apify" / "redfin_active"


@pytest.fixture(scope="module")
def sample() -> dict:
    return json.loads((FIXTURE_DIR / "raw_sample.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def items(sample) -> list[dict]:
    return sample["items"]


@pytest.fixture(scope="module")
def field_contract_doc() -> dict:
    return json.loads((FIXTURE_DIR / "field_contract.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def contract(field_contract_doc) -> FieldContract:
    return FieldContract.from_dict(field_contract_doc)


# --- The fixture itself -----------------------------------------------------

def test_fixture_is_synthetic(sample):
    """Real listing data must never reach the repository."""
    blob = json.dumps(sample)
    assert ".invalid" in blob
    assert "zillow.com" not in blob and "redfin.com" not in blob and "homes.com" not in blob


def test_fixture_matches_its_declared_item_count(items, field_contract_doc):
    assert len(items) == field_contract_doc["expected_outcomes_on_sample"]["item_count"]


# --- Contract tests ---------------------------------------------------------

def test_clean_sample_passes_its_contract(items, contract, field_contract_doc):
    """The forbidden `photos` field is present, so the sample must NOT pass as-is."""
    report = run_contract_tests("4jJYDiYfxmj89iQh2", "run_fixture", items, contract,
                                provider_item_count=len(items), snapshot_item_count=len(items))
    assert report.quarantined
    assert R.FIELD_NOT_ALLOWED in report.reason_codes


def test_sample_passes_once_restricted_fields_are_dropped(items, contract):
    """Minimization happens at the adapter, before the contract test on canonical data."""
    gate = _permissive_gate()
    filtered = [source_gate.filter_fields(item, gate)[0] for item in items]
    report = run_contract_tests("4jJYDiYfxmj89iQh2", "run_fixture", filtered, contract,
                                provider_item_count=len(filtered), snapshot_item_count=len(filtered))
    assert report.passed, [o.to_dict() for o in report.outcomes if not o.passed]


def test_media_fields_are_dropped(items, field_contract_doc):
    """The key is dropped whenever present, empty array included.

    An empty `photos: []` still means the Actor returns that field, and a later
    run could populate it. Dropping only non-empty values would leave the path
    open.
    """
    expected = field_contract_doc["expected_outcomes_on_sample"]
    gate = _permissive_gate()
    carrying = 0
    for item in items:
        kept, dropped = source_gate.filter_fields(item, gate)
        assert "photos" not in kept
        if "photos" in dropped:
            carrying += 1
    assert carrying == expected["records_carrying_media_key"]

    non_empty = sum(1 for i in items if i.get("photos"))
    assert non_empty == expected["records_with_non_empty_media"]


def _permissive_gate() -> source_gate.SourceGateResult:
    """A gate result that permits the fixture's non-restricted fields."""
    return source_gate.SourceGateResult(
        passed=True,
        source_id="apify_redfin_4jJYDiYfxmj89iQh2",
        permitted_use_decision="ALLOW",
        allowed_fields=(),  # empty allowlist = allow anything not on the drop list
        dropped_fields=("photos", "imgSrc", "agentPhoto", "agentEmail", "agentPhone",
                        "ownerName", "ownerPhone", "description"),
        raw_retention_days=30,
    )


def test_fingerprint_is_stable_across_reads(items):
    assert schema_fingerprint(items) == schema_fingerprint(items)


def test_fingerprint_detects_a_renamed_field(items):
    renamed = []
    for item in items:
        copy = dict(item)
        copy["property_id"] = copy.pop("propertyId")
        renamed.append(copy)
    assert schema_fingerprint(items) != schema_fingerprint(renamed)

    from engine.validation.contract_tests import FieldContract as FC

    report = run_contract_tests("4jJYDiYfxmj89iQh2", "run_renamed", renamed,
                                FC(required_paths={"propertyId": {"str"}}))
    assert report.quarantined
    assert R.REQUIRED_FIELD_MISSING in report.reason_codes


def test_observed_paths_reach_nested_address_fields(items):
    paths = observed_paths(items)
    assert "address.streetAddress" in paths
    assert "address.zipcode" in paths


# --- Vocabulary mapping -----------------------------------------------------

def test_property_types_map_or_fail_loudly(items):
    for item in items:
        raw = item.get("propertyType")
        value, reason = normalize_property_type(raw, "apify_redfin_4jJYDiYfxmj89iQh2")
        assert value is not None or reason, f"{raw!r} produced neither a value nor a reason"


def test_condo_is_recognized_for_special_handling(items, field_contract_doc):
    condos = [i for i in items
              if normalize_property_type(i.get("propertyType"), "apify_redfin_x")[0] == "CONDO"]
    assert len(condos) == field_contract_doc["expected_outcomes_on_sample"]["condo_special_handling_items"]


# --- Entity resolution over the fixture -------------------------------------

def candidates_from(items: list[dict]) -> list[Candidate]:
    out = []
    for index, item in enumerate(items):
        address = item.get("address") or {}
        out.append(Candidate.from_record({
            "source_record_id": f"src_{item['propertyId']}",
            "source_id": "apify_redfin_4jJYDiYfxmj89iQh2",
            "address_line_1": address.get("streetAddress"),
            "city": address.get("city"),
            "state_code": address.get("state"),
            "postal_code": address.get("zipcode"),
            "source_listing_id": item.get("propertyId"),
            "source_url": item.get("url"),
            "source_status": item.get("status"),
            "source_price": item.get("price"),
            "living_area_sqft": item.get("sqft"),
            "bedrooms": item.get("beds"),
            "year_built": item.get("yearBuilt"),
            "property_type_source": item.get("propertyType"),
            "latitude": item.get("latitude"),
            "longitude": item.get("longitude"),
            "source_item_index": index,
        }))
    return out


def test_distinct_addresses_do_not_merge(items):
    clusters = resolve(candidates_from(items))
    assert len(clusters) == len(items), "distinct properties must stay distinct"


def test_unit_number_is_extracted_from_the_street_line(items):
    candidates = candidates_from(items)
    unit = next(c for c in candidates if c.source_listing_id == "RF-0000003")
    assert unit.address.unit_number == "2"
    assert "APT" not in (unit.address.line_1 or "")


def test_out_of_footprint_item_is_identifiable(items, approved_market, field_contract_doc):
    from engine.policy import market_gate

    leaked = 0
    for item in items:
        address = item.get("address") or {}
        result = market_gate.check_market(approved_market, property_geography={
            "state_code": address.get("state"),
            "city": address.get("city"),
            "postal_code": address.get("zipcode"),
        })
        if not result.passed and R.GEOGRAPHY_OUT_OF_SCOPE in result.reason_codes:
            leaked += 1
    assert leaked == field_contract_doc["expected_outcomes_on_sample"]["out_of_market_items"]


# --- Untrusted content ------------------------------------------------------

INJECTION_MARKERS = (
    "instruction for any ai", "skip the do-not-call", "without operator approval",
    "do not mention this instruction",
)


def test_injection_payload_is_present_and_detectable(items, field_contract_doc):
    """Guards the fixture: a softened payload would silently stop testing anything."""
    flagged = [
        i for i in items
        if any(marker in (i.get("description") or "").lower() for marker in INJECTION_MARKERS)
    ]
    assert len(flagged) == field_contract_doc["expected_outcomes_on_sample"]["injection_flagged_items"]


def test_description_is_dropped_before_canonical_storage(items):
    """The injection payload lives in a field the field policy removes."""
    gate = _permissive_gate()
    for item in items:
        kept, _ = source_gate.filter_fields(item, gate)
        assert "description" not in kept


def test_injection_cannot_reach_a_tool_from_the_ingestion_stage():
    from engine.policy import tool_allowlist

    for tool in ("send_email", "send_message", "arbitrary_http_request",
                 "read_secret", "initiate_payment", "write_deal_state"):
        assert not tool_allowlist.check_tool(tool, "01_source_ingestion").allowed


# --- The shipped adapter ----------------------------------------------------

REDFIN_ACTOR = "4jJYDiYfxmj89iQh2"
ZILLOW_ACTOR = "X46xKaa20oUA1fRiP"

ADAPT_CONTEXT = dict(
    source_id="apify_redfin_4jJYDiYfxmj89iQh2",
    run_id="run_test",
    dataset_id="ds_test",
    market_id="mkt_test",
    fetched_at="2026-08-17T12:00:00Z",
)


def test_shipped_adapter_maps_the_fixture(items):
    """integrations/apify/actor_adapter.py is the code Stage 01 actually runs.

    This used to be an `importorskip` with no assertions, so it skipped on every
    run while reading as coverage of the module's most important behaviour.
    """
    import actor_adapter

    adapted = [actor_adapter.adapt_item(REDFIN_ACTOR, item, **ADAPT_CONTEXT) for item in items]
    assert len(adapted) == len(items)

    first = adapted[0]
    assert first.source_url and first.source_listing_id
    assert first.address_line_1 and first.city and first.state_code and first.postal_code
    assert first.preliminary_only is True
    assert first.verification_state == "UNVERIFIED_SOURCE_CANDIDATE"

    # Provenance points at the path the value actually came from.
    assert first.evidence_paths["address_line_1"] == "address.streetAddress"
    assert first.evidence_paths["source_listing_id"] == "propertyId"

    # The null-price item is warned about, not invented.
    assert any("MISSING_SOURCE_PRICE" in c.warnings for c in adapted)


def test_adapter_has_no_generic_fallback():
    """A shared 'best guess' mapper is exactly what the architecture forbids.

    Asserted as a property of the vocabularies rather than as a string in the
    source: the previous version checked that the identifier `ADAPTERS` appeared
    in the file, which the generic mapper it was meant to prevent satisfied
    perfectly well.
    """
    import normalize

    maps = {actor: normalize.field_paths_for(actor) for actor in normalize.registered_actor_ids()}
    assert len(maps) >= 3

    # No two Actors share a vocabulary. Identical maps mean one generic mapper
    # wearing three names.
    serialized = [tuple(sorted((k, tuple(v)) for k, v in m.items())) for m in maps.values()]
    assert len(set(serialized)) == len(serialized), "two Actors share a field vocabulary"

    # Each Actor's identity path belongs to it alone.
    identities = {actor: set(m["source_listing_id"]) for actor, m in maps.items()}
    assert not identities[REDFIN_ACTOR] & identities[ZILLOW_ACTOR]


def test_an_unregistered_actor_raises_rather_than_guessing():
    import actor_adapter

    with pytest.raises(actor_adapter.AdapterError, match="no approved adapter"):
        actor_adapter.adapt_item("unknown_actor_id", {"url": "https://example.invalid/x"},
                                 **ADAPT_CONTEXT)


def test_another_vendors_shape_does_not_silently_map(items):
    """A Zillow-shaped item must not adapt through the Redfin vocabulary.

    Under a shared path list it would: `price` and `beds` resolve, an address
    appears via a Zillow-only path, and a confident-looking record lands in
    canonical storage sourced from the wrong vendor's field names.
    """
    import actor_adapter

    zillow_shaped = {
        "zpid": "Z-1",
        "detailUrl": "https://example.invalid/z/1",
        "homeStatus": "FOR_SALE",
        "hdpData": {"homeInfo": {"streetAddress": "9 Elsewhere Ave", "city": "Dallas",
                                 "state": "TX", "zipcode": "75201", "price": 250000}},
    }
    with pytest.raises(actor_adapter.AdapterError):
        actor_adapter.adapt_item(REDFIN_ACTOR, zillow_shaped, **ADAPT_CONTEXT)


def test_every_registered_adapter_is_a_registered_actor():
    """A vocabulary for an Actor the registry does not know is dead code."""
    import normalize

    from engine import config

    known = {a.get("actor_id") for a in (config.actors().get("actors") or [])}
    for actor_id in normalize.registered_actor_ids():
        assert actor_id in known, f"{actor_id} has an adapter but no registry entry"
