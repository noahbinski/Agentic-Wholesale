"""Capability honesty.

The rule under test: a route that depends on a missing adapter returns 503 with
the exact capability, its state, and remediation - never 200 with an empty list.
An empty list reads as "there is nothing here", which is a different and wrong
statement.
"""
from __future__ import annotations

import pytest

from app.capabilities.models import Capability, CapabilityState


def test_every_declared_capability_is_resolved(client):
    body = client.get("/api/v1/system/capabilities").json()["data"]
    resolved = {c["capability"] for c in body["capabilities"]}
    assert resolved == {c.value for c in Capability}


def test_every_capability_state_is_from_the_enumeration(client):
    body = client.get("/api/v1/system/capabilities").json()["data"]
    allowed = {s.value for s in CapabilityState}
    for capability in body["capabilities"]:
        assert capability["state"] in allowed


def test_unavailable_capabilities_explain_themselves(client):
    body = client.get("/api/v1/system/capabilities").json()["data"]
    for capability in body["capabilities"]:
        if capability["state"] in {"AVAILABLE", "DEGRADED"}:
            continue
        assert capability["reason"], capability["capability"]
        assert capability["operational_consequence"], capability["capability"]


def test_not_configured_is_distinct_from_blocked_by_policy(client):
    """Two different states, two different operator actions."""
    body = client.get("/api/v1/system/capabilities").json()["data"]
    states = {c["capability"]: c["state"] for c in body["capabilities"]}
    assert states["DATABASE_READ"] == "NOT_CONFIGURED"
    # Demo mode refuses promotion as a policy decision, not an installation gap.
    assert states["CONFIG_PROMOTE_LOCAL"] == "BLOCKED_BY_POLICY"


@pytest.mark.parametrize(
    "path,capability",
    [
        ("/api/v1/approvals", "DATABASE_READ"),
        ("/api/v1/buyers", "DATABASE_READ"),
        ("/api/v1/buyer-liquidity", "DATABASE_READ"),
        ("/api/v1/source-runs", "DATABASE_READ"),
        ("/api/v1/quarantine", "DATABASE_READ"),
        ("/api/v1/audit/events", "AUDIT_READ"),
        ("/api/v1/audit/chain/status", "AUDIT_READ"),
        ("/api/v1/outreach-queue", "HUMAN_SEND_ADAPTER"),
        ("/api/v1/deals/SYN-DEAL-0001/comps", "DATABASE_READ"),
        ("/api/v1/deals/SYN-DEAL-0001/transaction", "DATABASE_READ"),
        ("/api/v1/trace/deal/SYN-DEAL-0001", "AUDIT_READ"),
    ],
)
def test_capability_gated_routes_return_503_with_metadata(client, path, capability):
    response = client.get(path)
    assert response.status_code == 503, path
    body = response.json()
    assert body["type"].endswith("capability-unavailable")
    assert body["required_capability"] == capability
    assert body["capability_state"] in {"NOT_CONFIGURED", "BLOCKED_BY_POLICY", "QUARANTINED"}
    assert body["detail"]
    assert body["retryable"] is False


def test_capability_gated_routes_never_return_a_fabricated_empty_result(client):
    for path in ("/api/v1/approvals", "/api/v1/buyers", "/api/v1/audit/events"):
        response = client.get(path)
        assert response.status_code != 200
        assert "data" not in response.json()


def test_every_response_carries_the_usable_capability_set(client):
    body = client.get("/api/v1/system/status").json()
    assert isinstance(body["meta"]["capabilities"], list)
    assert "CONFIG_READ" in body["meta"]["capabilities"]
    assert "DATABASE_READ" not in body["meta"]["capabilities"]


def test_readiness_reports_reduced_capability_set_in_demo(client):
    body = client.get("/health/ready").json()
    assert body["status"] == "ready"
    assert body["reduced_capability_set"] is True
    assert "Demo mode" in body["label"]


def test_workflow_runtime_reports_itself_as_unconnected(client):
    body = client.get("/health/dependencies").json()
    runtime = body["workflow_runtime"]
    assert runtime["supports_durable_operations"] is False
    assert runtime["supports_external_actions"] is False
