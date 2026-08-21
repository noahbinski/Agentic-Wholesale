"""Startup refusals.

Production must fail to boot rather than run with a development convenience
enabled. A refused start is visible; a degraded production process is not.
"""
from __future__ import annotations

import pytest

from app.settings import StartupRefused, build_settings


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for name in (
        "APP_ENV",
        "APP_RUNTIME_MODE",
        "AUTH_MODE",
        "SECRET_BACKEND",
        "OIDC_ISSUER",
        "DATABASE_URL",
    ):
        monkeypatch.delenv(name, raising=False)
    yield


def _production(monkeypatch, **overrides):
    env = {
        "APP_ENV": "production",
        "APP_RUNTIME_MODE": "PRODUCTION",
        "AUTH_MODE": "oidc",
        "SECRET_BACKEND": "external",
        "OIDC_ISSUER": "https://issuer.example.invalid",
        "DATABASE_URL": "postgresql://app@db.example.invalid/wos",
    }
    env.update(overrides)
    for key, value in env.items():
        monkeypatch.setenv(key, value)


def test_defaults_to_demo_mode(monkeypatch):
    settings = build_settings()
    assert settings.is_demo is True
    assert settings.is_production is False


def test_production_refuses_local_development_identity(monkeypatch):
    _production(monkeypatch, AUTH_MODE="local-dev")
    with pytest.raises(StartupRefused, match="local development identity"):
        build_settings()


def test_production_refuses_the_environment_secret_store(monkeypatch):
    _production(monkeypatch, SECRET_BACKEND="environment")
    with pytest.raises(StartupRefused, match="SECRET_BACKEND=external"):
        build_settings()


def test_production_refuses_the_encrypted_local_secret_store(monkeypatch):
    _production(monkeypatch, SECRET_BACKEND="encrypted-file")
    with pytest.raises(StartupRefused, match="SECRET_BACKEND=external"):
        build_settings()


def test_production_requires_an_identity_provider(monkeypatch):
    _production(monkeypatch)
    monkeypatch.delenv("OIDC_ISSUER")
    with pytest.raises(StartupRefused, match="OIDC_ISSUER"):
        build_settings()


def test_production_requires_a_database(monkeypatch):
    _production(monkeypatch)
    monkeypatch.delenv("DATABASE_URL")
    with pytest.raises(StartupRefused, match="DATABASE_URL"):
        build_settings()


def test_production_runtime_requires_production_environment(monkeypatch):
    _production(monkeypatch, APP_ENV="development")
    with pytest.raises(StartupRefused, match="APP_ENV=production"):
        build_settings()


def test_local_dev_auth_is_refused_in_a_production_environment(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_RUNTIME_MODE", "LOCAL_CONNECTED")
    monkeypatch.setenv("AUTH_MODE", "local-dev")
    with pytest.raises(StartupRefused, match="local-dev"):
        build_settings()


def test_a_valid_production_configuration_starts(monkeypatch):
    _production(monkeypatch)
    settings = build_settings()
    assert settings.is_production is True
    assert settings.allows_local_dev_identity is False


def test_demo_mode_ignores_connector_credentials_and_says_so(monkeypatch):
    monkeypatch.setenv("APP_RUNTIME_MODE", "DEMO")
    monkeypatch.setenv("APIFY_TOKEN", "something")
    try:
        settings = build_settings()
        assert settings.database_url is None
        assert any("demo mode ignores" in w for w in settings.warnings)
    finally:
        monkeypatch.delenv("APIFY_TOKEN", raising=False)


def test_demo_mode_ignores_infrastructure_urls(monkeypatch):
    monkeypatch.setenv("APP_RUNTIME_MODE", "DEMO")
    monkeypatch.setenv("DATABASE_URL", "postgresql://app@db.example.invalid/wos")
    monkeypatch.setenv("WORKFLOW_ENDPOINT", "https://workflow.example.invalid")
    try:
        settings = build_settings()
        assert settings.database_url is None
        assert settings.workflow_endpoint is None
    finally:
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.delenv("WORKFLOW_ENDPOINT", raising=False)
