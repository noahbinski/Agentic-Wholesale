"""The adapter must not decide anything.

For every deterministic operation the API exposes, the adapter's result must
equal the result of calling the engine directly. If a default, a rounding, a
rename, or a "helpful" normalisation ever creeps into the adapter, these tests
fail - which is the whole point of having them.
"""
from __future__ import annotations

import pytest

from app.engine_adapter.adapter import get_engine_adapter
from app.settings import get_settings


@pytest.fixture(scope="module")
def adapter():
    get_settings()  # puts the workspace root on sys.path
    return get_engine_adapter()


def test_market_gate_matches_direct_engine_call(adapter):
    from engine.policy import market_gate

    direct = market_gate.check_market().as_dict()
    through_api = adapter.check_market()

    # checked_at is a timestamp taken at call time and legitimately differs.
    direct.pop("checked_at")
    through_api.pop("checked_at")
    assert through_api == direct


def test_market_gate_reason_codes_are_passed_through_verbatim(adapter):
    from engine.policy import market_gate

    direct = market_gate.check_market()
    through_api = adapter.check_market()
    assert through_api["reason_codes"] == list(direct.reason_codes)
    assert through_api["configuration_hash"] == direct.configuration_hash


@pytest.mark.parametrize(
    "source_id,purpose",
    [
        ("apify_redfin_4jJYDiYfxmj89iQh2", "ACTIVE_DISCOVERY"),
        ("apify_homes_xas1WwMuduwEYiZob", "SOLD_COMP_CANDIDATES"),
        ("apify_unknown_oK6j2USS803j7db5K", "ACTIVE_DISCOVERY"),
        ("does_not_exist", "ACTIVE_DISCOVERY"),
    ],
)
def test_source_gate_matches_direct_engine_call(adapter, source_id, purpose):
    from engine.policy import source_gate

    direct = source_gate.check_source_run(source_id, purpose=purpose).as_dict()
    through_api = adapter.check_source_run(source_id, purpose=purpose)
    direct.pop("checked_at")
    through_api.pop("checked_at")
    assert through_api == direct


def test_configuration_hash_matches_direct_engine_call(adapter):
    from engine import config as engine_config

    path = "_config/market/target_market.yaml"
    assert adapter.configuration_hash(path) == engine_config.configuration_hash(path)


def test_schema_list_matches_direct_engine_call(adapter):
    from engine.validation import schema_validator

    assert adapter.list_schemas() == list(schema_validator.list_schemas())


def test_doctor_subprocess_agrees_with_engine_version(adapter):
    """The doctor subprocess reads the same workspace the adapter imports."""
    result = adapter.doctor()
    assert result.engine_version == adapter.engine_version()
    assert result.workspace_root == str(get_settings().workspace_root)
    assert result.schema_count == len(adapter.list_schemas())


def test_doctor_ok_flag_matches_absence_of_errors(adapter):
    result = adapter.doctor()
    assert result.ok is (result.error_count == 0)


def test_review_date_absence_is_a_block_not_a_pass(adapter):
    """Absent is never permissive - the engine's rule, surfaced unchanged."""
    assert adapter.check_review_date("")["blocked"] is True
    assert adapter.check_review_date(None)["blocked"] is True
    assert adapter.check_review_date("")["missing"] is True


def test_api_market_readiness_uses_engine_gate_verbatim(client, adapter):
    body = client.get("/api/v1/markets/active/readiness").json()
    gate = body["data"]["gate"]
    direct = adapter.check_market()
    assert gate["passed"] == direct["passed"]
    assert gate["reason_codes"] == direct["reason_codes"]
    assert gate["configuration_hash"] == direct["configuration_hash"]


def test_api_source_list_uses_engine_gate_verbatim(client, adapter):
    body = client.get("/api/v1/sources").json()
    rows = {row["source_id"]: row for row in body["data"]["sources"]}
    for source_id, row in rows.items():
        for decision in row["gate"]:
            direct = adapter.check_source_run(source_id, purpose=decision["purpose"])
            assert decision["passed"] == direct["passed"]
            assert decision["reason_codes"] == direct["reason_codes"]
