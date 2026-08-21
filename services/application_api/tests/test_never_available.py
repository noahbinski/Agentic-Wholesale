"""Class E: controls that must not exist anywhere in the API surface.

Not disabled. Not permission-gated. Absent. A disabled control implies an
override exists somewhere, which is a worse lie than silence.
"""
from __future__ import annotations

import pytest

FORBIDDEN_PATH_FRAGMENTS = (
    "override",
    "bypass",
    "ignore-gate",
    "force",
    "captcha",
    "proxy-rotate",
    "raise-cap",
    "wire-instructions",
    "bank-details",
    "proof-of-funds/generate",
    "audit/delete",
    "audit/edit",
)


@pytest.fixture(scope="module")
def paths():
    from fastapi.testclient import TestClient

    from app.main import app

    return set(TestClient(app).get("/openapi.json").json()["paths"])


def test_no_route_offers_an_override_or_bypass(paths):
    for path in paths:
        lowered = path.lower()
        for fragment in FORBIDDEN_PATH_FRAGMENTS:
            assert fragment not in lowered, f"{path} exposes a forbidden concept: {fragment}"


def test_no_generic_actor_execution_endpoint(paths):
    """A route taking an Actor ID and an input body must not exist."""
    for path in paths:
        assert "/actors/{actor_id}/run" not in path
        assert "/run-actor" not in path
        assert "/execute" not in path


def test_source_run_intent_accepts_no_arbitrary_input(client):
    schema = client.get("/openapi.json").json()
    body_schema = schema["components"]["schemas"]["SourceRunIntentBody"]
    properties = set(body_schema["properties"])
    assert properties == {
        "source_id",
        "task_template_id",
        "purpose",
        "max_items",
        "operator_note",
    }
    # The absences are the contract.
    for forbidden in ("actor_input", "input", "url", "fields", "geography", "actor_id"):
        assert forbidden not in properties


def test_no_endpoint_writes_a_market_status_directly(paths):
    assert not any(path.endswith("/status") and "markets" in path for path in paths)
    for path in paths:
        assert "/markets/{market_id}/status" not in path


def test_no_bulk_send_or_export_endpoint(paths):
    for path in paths:
        lowered = path.lower()
        assert "bulk" not in lowered
        assert "broadcast" not in lowered
        assert "/export/contacts" not in lowered


def test_no_endpoint_returns_a_secret_value(client):
    schema = client.get("/openapi.json").json()
    text = str(schema["components"]["schemas"])
    # Metadata field names are fine; a response property literally named for a
    # secret value is not.
    assert '"secret_value"' not in text
    assert '"credential_value"' not in text
    assert '"api_key":' not in text


def test_opt_out_signal_refuses_rather_than_pretending():
    """The most dangerous silent failure gets the loudest refusal."""
    from app.shared.problems import CapabilityUnavailableProblem
    from app.workflow.port import UnavailableWorkflowPort

    port = UnavailableWorkflowPort()
    with pytest.raises(CapabilityUnavailableProblem) as exc:
        port.signal_opt_out("SYN-DEAL-0001", "evidence")
    detail = str(exc.value)
    assert "manual suppression" in detail
    assert "do not treat this application as having captured it" in detail.lower()


def test_workflow_port_never_acknowledges_work_it_did_not_start():
    from app.shared.problems import CapabilityUnavailableProblem
    from app.workflow.port import StageRequest, UnavailableWorkflowPort

    port = UnavailableWorkflowPort()
    request = StageRequest(
        kind="SOURCE_RUN",
        stage="01_source_ingestion",
        subject_id="src",
        idempotency_key="key",
        requested_by="tester",
    )
    with pytest.raises(CapabilityUnavailableProblem):
        port.submit_stage_request(request)
    for call in (
        lambda: port.signal_approval("op", "approval"),
        lambda: port.signal_hold("op", {}),
        lambda: port.signal_release("op", "approval"),
        lambda: port.abort_source_run("op", "reason"),
        lambda: port.get_operation("op"),
    ):
        with pytest.raises(CapabilityUnavailableProblem):
            call()
