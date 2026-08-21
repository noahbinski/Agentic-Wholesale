"""The response contract: envelopes, problem details, and HTTP mapping."""
from __future__ import annotations

import pytest


def test_success_envelope_has_the_declared_shape(client):
    body = client.get("/api/v1/system/versions").json()
    assert set(body) == {"data", "meta", "warnings", "reason_codes"}
    meta = body["meta"]
    assert meta["request_id"].startswith("req_")
    assert meta["served_at"].endswith("Z")
    assert meta["runtime_mode"] == "DEMO"
    assert set(meta["versions"]) >= {"app", "api", "engine"}


def test_request_id_is_echoed_and_honoured(client):
    response = client.get("/api/v1/system/status", headers={"X-Request-Id": "req_supplied"})
    assert response.headers["X-Request-Id"] == "req_supplied"
    assert response.json()["meta"]["request_id"] == "req_supplied"


def test_reason_codes_may_be_present_on_a_successful_read(client):
    """A read that succeeds while the thing it describes is blocked says so."""
    body = client.get("/api/v1/markets/active/readiness").json()
    assert body["data"]["gate"]["passed"] is False
    assert body["reason_codes"], "a blocked market must surface its codes on a 200"


def test_demo_responses_are_watermarked_as_synthetic(client):
    body = client.get("/api/v1/leads").json()
    assert body["meta"]["synthetic"] is True
    assert body["data"]["synthetic"] is True
    assert "SYNTHETIC" in body["data"]["watermark"]


def test_problem_detail_shape_and_media_type(client):
    response = client.get("/api/v1/approvals")
    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["type"].startswith("urn:agentic-wholesale:problem:")
    assert body["status"] == 503
    assert body["instance"] == "/api/v1/approvals"
    assert body["request_id"]


@pytest.mark.parametrize(
    "path,expected",
    [
        ("/api/v1/config/files/not.registered", 404),
        ("/api/v1/taxonomy/reason-codes/NOT.ACODE", 404),
        ("/api/v1/taxonomy/reason-codes?family=NOPE", 404),
        ("/api/v1/approvals", 503),
        ("/api/v1/leads/SYN-PROP-9999", 404),
    ],
)
def test_http_status_mapping(client, path, expected):
    assert client.get(path).status_code == expected


def test_policy_block_is_409_not_500(client):
    response = client.post(
        "/api/v1/config/drafts",
        json={"config_key": "contracts.field_map", "start_from": "CURRENT"},
    )
    assert response.status_code == 409
    assert response.json()["type"].endswith("policy-block")


def test_blocked_source_run_intent_is_a_policy_block_with_resolution(client):
    response = client.post(
        "/api/v1/source-run-intents",
        json={
            "source_id": "apify_redfin_4jJYDiYfxmj89iQh2",
            "task_template_id": "redfin_active",
            "purpose": "ACTIVE_DISCOVERY",
            "max_items": 10,
        },
    )
    assert response.status_code == 409
    body = response.json()
    assert "SOURCE_RIGHTS.SOURCE_DISABLED" in body["reason_codes"]
    assert body["resolution"][0]["owner_role"] == "SOURCE_OWNER"
    assert body["resolution"][0]["required_evidence"]


def test_validation_errors_are_422_with_field_detail(client):
    response = client.post(
        "/api/v1/source-run-intents",
        json={"source_id": "x", "task_template_id": "y", "purpose": "z", "max_items": -1},
    )
    assert response.status_code == 422
    assert "max_items" in response.json()["detail"]


def test_security_headers_are_present(client):
    headers = client.get("/api/v1/system/status").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "no-referrer"


def test_sensitive_routes_are_never_cached(client):
    for path in ("/api/v1/connections", "/api/v1/leads"):
        assert client.get(path).headers.get("Cache-Control") == "no-store"


def test_openapi_document_is_generated(client):
    schema = client.get("/openapi.json").json()
    assert schema["info"]["title"].startswith("Agentic Wholesale")
    assert "/api/v1/system/capabilities" in schema["paths"]
