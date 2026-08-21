"""Secrets must be one-way from the browser's point of view.

These tests assert the negative property directly: given a known credential in
the environment, its value must not appear in any response body, any log record,
or any serialised metadata.
"""
from __future__ import annotations

import logging

import pytest

from app.secrets.store import (
    APIFY_TOKEN,
    DECLARED_SECRETS,
    EnvironmentSecretStore,
    SecretState,
    redact,
    reset_secret_store_cache,
)
from app.settings import reset_settings_cache

SENTINEL = "apify_api_TESTSENTINELVALUE0123456789"


@pytest.fixture()
def connected_env(monkeypatch):
    """Local connected mode with a credential present."""
    monkeypatch.setenv("APP_RUNTIME_MODE", "LOCAL_CONNECTED")
    monkeypatch.setenv("APIFY_TOKEN", SENTINEL)
    reset_settings_cache()
    reset_secret_store_cache()
    yield
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    monkeypatch.setenv("APP_RUNTIME_MODE", "DEMO")
    reset_settings_cache()
    reset_secret_store_cache()


def test_status_reports_configured_without_returning_the_value(connected_env):
    store = EnvironmentSecretStore()
    metadata = store.status(APIFY_TOKEN)
    assert metadata.state is SecretState.CONFIGURED
    serialised = str(metadata.to_dict())
    assert SENTINEL not in serialised
    assert metadata.env_var == "APIFY_TOKEN"


def test_metadata_never_carries_a_value_field(connected_env):
    store = EnvironmentSecretStore()
    payload = store.status(APIFY_TOKEN).to_dict()
    assert "value" not in payload
    assert "secret" not in payload


def test_environment_store_refuses_to_write_from_the_ui(connected_env):
    from app.shared.problems import UnsupportedProblem

    store = EnvironmentSecretStore()
    with pytest.raises(UnsupportedProblem) as exc:
        store.put(APIFY_TOKEN, "new-value", "tester")
    assert "APIFY_TOKEN" in str(exc.value)


def test_a_secret_resolves_only_for_its_own_connector(connected_env):
    from app.shared.problems import PermissionProblem

    store = EnvironmentSecretStore()
    assert store.resolve_for_connector(APIFY_TOKEN, "apify") == SENTINEL
    with pytest.raises(PermissionProblem):
        store.resolve_for_connector(APIFY_TOKEN, "openai")


def test_demo_mode_cannot_resolve_a_credential_at_all(monkeypatch):
    monkeypatch.setenv("APP_RUNTIME_MODE", "DEMO")
    monkeypatch.setenv("APIFY_TOKEN", SENTINEL)
    reset_settings_cache()
    reset_secret_store_cache()
    try:
        from app.shared.problems import PermissionProblem

        store = EnvironmentSecretStore()
        assert store.status(APIFY_TOKEN).state is SecretState.NOT_SET
        with pytest.raises(PermissionProblem):
            store.resolve_for_connector(APIFY_TOKEN, "apify")
    finally:
        monkeypatch.delenv("APIFY_TOKEN", raising=False)
        reset_settings_cache()
        reset_secret_store_cache()


def test_connections_endpoint_never_echoes_a_credential(connected_env):
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    for path in ("/api/v1/connections", "/api/v1/connections/secrets", "/api/v1/system/status"):
        response = client.get(path)
        assert SENTINEL not in response.text, path


def test_no_declared_secret_value_leaks_into_any_read_endpoint(connected_env, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    for ref in DECLARED_SECRETS:
        monkeypatch.setenv(ref.env_var, f"sentinel-{ref.key}-0123456789abcdef")
    reset_settings_cache()
    reset_secret_store_cache()

    client = TestClient(app)
    for path in (
        "/api/v1/system/status",
        "/api/v1/system/capabilities",
        "/api/v1/connections",
        "/api/v1/connections/secrets",
        "/api/v1/setup/checklist",
        "/health/dependencies",
    ):
        text = client.get(path).text
        assert "sentinel-" not in text, path


def test_logs_do_not_contain_a_credential(connected_env, caplog):
    from fastapi.testclient import TestClient

    from app.main import app

    with caplog.at_level(logging.DEBUG):
        TestClient(app).get("/api/v1/connections")
    assert SENTINEL not in caplog.text


def test_redaction_strips_common_credential_shapes():
    assert SENTINEL not in redact(f"provider said: {SENTINEL}")
    assert "sk-" not in redact("Authorization failed for sk-abcdef0123456789")
    assert "[redacted]" in redact("Bearer abcdefghijklmnopqrstuvwxyz")


def test_dsn_credentials_are_redacted_in_capability_output(monkeypatch):
    monkeypatch.setenv("APP_RUNTIME_MODE", "LOCAL_CONNECTED")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:supersecret@db.example.invalid:5432/wos")
    reset_settings_cache()
    reset_secret_store_cache()
    try:
        from fastapi.testclient import TestClient

        from app.main import app

        text = TestClient(app).get("/api/v1/system/capabilities").text
        assert "supersecret" not in text
        assert "[redacted]" in text
    finally:
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.setenv("APP_RUNTIME_MODE", "DEMO")
        reset_settings_cache()
        reset_secret_store_cache()
