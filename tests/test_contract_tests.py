"""Actor contract tests.

The property being protected: a schema change quarantines the *whole* batch.
Half a batch that survived a change is half a batch of unknown provenance, and
promoting it is how a portal's field rename silently corrupts a comp set.
"""
from __future__ import annotations

import pytest

from engine.errors import R
from engine.validation.contract_tests import (
    FieldContract,
    build_contract_from_sample,
    observed_paths,
    run_contract_tests,
    schema_fingerprint,
)


def item(i: int, **overrides) -> dict:
    base = {
        "zpid": f"z{i}",
        "url": f"https://example.invalid/{i}",
        "price": 250_000 + i * 1_000,
        "homeStatus": "FOR_SALE",
        "address": {"streetAddress": f"{100 + i} Main St", "city": "Dallas",
                    "state": "TX", "zipcode": "75201"},
        "bedrooms": 3,
        "livingArea": 1500,
    }
    base.update(overrides)
    return base


def contract(**overrides) -> FieldContract:
    base = dict(
        required_paths={
            "zpid": {"str"},
            "url": {"str"},
            "price": {"int", "float"},
            "address.streetAddress": {"str"},
        },
        max_null_rate={"price": 0.10},
        forbidden_paths={"imgSrc", "photos"},
        enum_values={"homeStatus": {"FOR_SALE", "PENDING", "SOLD"}},
        max_duplicate_rate=0.15,
    )
    base.update(overrides)
    return FieldContract(**base)


# --- Fingerprinting ---------------------------------------------------------

def test_fingerprint_is_stable_for_the_same_shape():
    a = schema_fingerprint([item(0), item(1)])
    b = schema_fingerprint([item(2), item(3)])
    assert a == b


def test_fingerprint_changes_when_a_field_is_added():
    assert schema_fingerprint([item(0)]) != schema_fingerprint([item(0, newField="x")])


def test_fingerprint_changes_when_a_type_changes():
    assert schema_fingerprint([item(0)]) != schema_fingerprint([item(0, price="250000")])


def test_fingerprint_changes_when_a_field_is_removed():
    stripped = item(0)
    del stripped["bedrooms"]
    assert schema_fingerprint([item(0)]) != schema_fingerprint([stripped])


def test_observed_paths_walks_nested_structures():
    paths = observed_paths([item(0)])
    assert "address.streetAddress" in paths
    assert "price" in paths


# --- The happy path ---------------------------------------------------------

def test_conforming_batch_passes():
    items = [item(i) for i in range(10)]
    report = run_contract_tests("actor_1", "run_1", items, contract(),
                                provider_item_count=10, snapshot_item_count=10)
    assert report.passed and not report.quarantined


# --- Every failure quarantines the whole batch ------------------------------

def test_missing_required_path_quarantines():
    items = [item(i) for i in range(9)]
    stripped = item(9)
    del stripped["zpid"]
    # Even one item missing the path is not the trigger; the path vanishing is.
    all_stripped = []
    for i in range(10):
        rec = item(i)
        del rec["zpid"]
        all_stripped.append(rec)
    report = run_contract_tests("actor_1", "run_1", all_stripped, contract())
    assert report.quarantined
    assert R.REQUIRED_FIELD_MISSING in report.reason_codes


def test_type_change_quarantines():
    items = [item(i, price=f"{250000 + i}") for i in range(10)]
    report = run_contract_tests("actor_1", "run_1", items, contract())
    assert report.quarantined
    assert R.TYPE_CHANGED in report.reason_codes


def test_fingerprint_drift_quarantines():
    items = [item(i) for i in range(10)]
    report = run_contract_tests("actor_1", "run_1", items, contract(),
                                approved_fingerprint="0" * 64)
    assert report.quarantined
    assert R.SCHEMA_DRIFT in report.reason_codes


def test_forbidden_field_quarantines():
    """Photos from a conditional-tier source must never reach canonical storage."""
    items = [item(i, imgSrc="https://example.invalid/photo.jpg") for i in range(10)]
    report = run_contract_tests("actor_1", "run_1", items, contract())
    assert report.quarantined
    assert R.FIELD_NOT_ALLOWED in report.reason_codes


def test_null_rate_breach_quarantines():
    items = [item(i, price=None) for i in range(5)] + [item(i) for i in range(5, 10)]
    report = run_contract_tests("actor_1", "run_1", items, contract())
    assert report.quarantined
    assert R.NULL_RATE_EXCEEDED in report.reason_codes


def test_enum_expansion_quarantines():
    """A new status value is not silently mapped to something plausible."""
    items = [item(i, homeStatus="AUCTION_PENDING_APPROVAL") for i in range(10)]
    report = run_contract_tests("actor_1", "run_1", items, contract())
    assert report.quarantined
    assert R.SCHEMA_DRIFT in report.reason_codes


def test_count_mismatch_quarantines():
    items = [item(i) for i in range(9)]
    report = run_contract_tests("actor_1", "run_1", items, contract(),
                                provider_item_count=10, snapshot_item_count=9)
    assert report.quarantined
    assert R.COUNT_MISMATCH in report.reason_codes


def test_snapshot_hash_mismatch_quarantines():
    items = [item(i) for i in range(10)]
    report = run_contract_tests("actor_1", "run_1", items, contract(),
                                snapshot_sha256="a" * 64, expected_sha256="b" * 64)
    assert report.quarantined
    assert R.HASH_VERIFICATION_FAILED in report.reason_codes


def test_duplicate_rate_breach_quarantines():
    items = [item(0) for _ in range(10)]
    report = run_contract_tests("actor_1", "run_1", items, contract())
    assert report.quarantined
    assert R.DUPLICATE_RATE_EXCEEDED in report.reason_codes


def test_out_of_market_leakage_quarantines():
    items = [item(i) for i in range(10)]
    report = run_contract_tests("actor_1", "run_1", items, contract(), out_of_market_count=5)
    assert report.quarantined
    assert R.OUT_OF_MARKET_LEAKAGE in report.reason_codes


def test_empty_run_quarantines():
    report = run_contract_tests("actor_1", "run_1", [], contract())
    assert report.quarantined


def test_a_single_failure_quarantines_the_entire_batch():
    """No partial promotion. Ever."""
    items = [item(i) for i in range(9)] + [item(9, imgSrc="photo.jpg")]
    report = run_contract_tests("actor_1", "run_1", items, contract())
    assert report.quarantined
    assert report.item_count == 10, "the whole batch is held, not the offending item"


# --- Reporting --------------------------------------------------------------

def test_report_records_both_fingerprints():
    items = [item(i) for i in range(5)]
    report = run_contract_tests("actor_1", "run_1", items, contract(),
                                approved_fingerprint="0" * 64)
    assert report.observed_fingerprint and report.approved_fingerprint == "0" * 64
    assert report.to_dict()["status"] == "QUARANTINED"


def test_every_failure_carries_a_reason_code():
    items = [item(i, price="x", imgSrc="p.jpg") for i in range(10)]
    report = run_contract_tests("actor_1", "run_1", items, contract())
    for outcome in report.outcomes:
        if not outcome.passed:
            assert outcome.reason_code, f"{outcome.test_id} has no reason code"


# --- Contract derivation ----------------------------------------------------

def test_contract_can_be_derived_from_an_approved_sample():
    items = [item(i) for i in range(5)]
    derived = build_contract_from_sample(
        items, required_paths=["zpid", "url", "price"], forbidden_paths=["imgSrc"])
    assert "zpid" in derived.required_paths
    assert "imgSrc" in derived.forbidden_paths

    report = run_contract_tests("actor_1", "run_1", items, derived)
    assert report.passed, "a contract derived from a sample must accept that sample"
