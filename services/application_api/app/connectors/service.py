"""Connector metadata and non-mutating connection tests.

A connection test proves a credential authenticates. It never starts an Actor,
never sends a message, never writes anything, and never returns a provider body
unfiltered. Provider responses are reduced to a small, named set of fields before
they leave this module - a raw error body is a common way for a token to end up
in a log.

Authenticating is also not approval. A working Apify token does not make a source
runnable, and a working model key does not make a model production-approved.
Those are separate records with separate owners.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any
from urllib.parse import urlparse

from ..capabilities.models import Capability
from ..capabilities.service import get_capability_service
from ..secrets.store import (
    ANTHROPIC_API_KEY,
    APIFY_TOKEN,
    APIFY_WEBHOOK_SECRET,
    MODEL_GATEWAY_KEY,
    OBJECT_STORE_SECRET_KEY,
    OIDC_CLIENT_SECRET,
    OPENAI_API_KEY,
    SecretRef,
    SecretState,
    get_secret_store,
    redact,
)
from ..settings import get_settings
from ..shared.envelope import utc_now_iso
from ..shared.problems import PermissionProblem, ValidationProblem

APIFY_API_BASE = "https://api.apify.com"
CONNECTION_TEST_TIMEOUT_SECONDS = 15


class ConnectorState(StrEnum):
    NOT_CONFIGURED = "NOT_CONFIGURED"
    CONFIGURED_UNTESTED = "CONFIGURED_UNTESTED"
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    BLOCKED = "BLOCKED"


@dataclass
class Connector:
    connector_id: str
    display_name: str
    purpose: str
    secret_refs: tuple[SecretRef, ...]
    capabilities: tuple[str, ...]
    documentation: str
    testable: bool = True
    non_secret_settings: dict[str, Any] = field(default_factory=dict)
    notes: str = ""

    def to_dict(
        self,
        *,
        state: ConnectorState,
        secrets_meta: list[dict[str, Any]],
        last_test: dict[str, Any] | None,
    ) -> dict[str, Any]:
        return {
            "connector_id": self.connector_id,
            "display_name": self.display_name,
            "purpose": self.purpose,
            "state": state.value,
            "capabilities": list(self.capabilities),
            "documentation": self.documentation,
            "testable": self.testable,
            "non_secret_settings": self.non_secret_settings,
            "notes": self.notes,
            "secrets": secrets_meta,
            "last_test": last_test,
        }


def _connectors() -> tuple[Connector, ...]:
    s = get_settings()
    return (
        Connector(
            connector_id="apify",
            display_name="Apify",
            purpose="Source ingestion through approved Actors and saved Tasks.",
            secret_refs=(APIFY_TOKEN, APIFY_WEBHOOK_SECRET),
            capabilities=(
                Capability.APIFY_DISCOVERY.value,
                Capability.APIFY_BOUNDED_SAMPLE.value,
                Capability.APIFY_PRODUCTION_RUN.value,
            ),
            documentation="integrations/apify/README.md",
            non_secret_settings={"api_base_url": APIFY_API_BASE},
            notes=(
                "A valid token permits discovery reads only. Running a source additionally "
                "requires an approved source, an approved Actor and task, an approved purpose, "
                "and a durable workflow runtime."
            ),
        ),
        Connector(
            connector_id="model_gateway",
            display_name="Model gateway",
            purpose="Provider-agnostic endpoint for cognitive stages.",
            secret_refs=(MODEL_GATEWAY_KEY,),
            capabilities=(Capability.MODEL_CALL.value,),
            documentation="shared/runbooks/model_regression.md",
            non_secret_settings={"gateway_url": s.model_gateway_url},
            notes=(
                "Preferred production abstraction. The workflow sees a normalized endpoint and "
                "a profile identifier, never a provider key."
            ),
        ),
        Connector(
            connector_id="openai",
            display_name="OpenAI",
            purpose="Direct provider adapter for cognitive stages.",
            secret_refs=(OPENAI_API_KEY,),
            capabilities=(Capability.MODEL_CALL.value,),
            documentation="docs/ui/ARCHITECTURE.md",
        ),
        Connector(
            connector_id="anthropic",
            display_name="Anthropic",
            purpose="Direct provider adapter for cognitive stages.",
            secret_refs=(ANTHROPIC_API_KEY,),
            capabilities=(Capability.MODEL_CALL.value,),
            documentation="docs/ui/ARCHITECTURE.md",
        ),
        Connector(
            connector_id="object_store",
            display_name="Object storage",
            purpose="Private, versioned storage for raw snapshots, documents, and evidence.",
            secret_refs=(OBJECT_STORE_SECRET_KEY,),
            capabilities=(Capability.OBJECT_READ.value, Capability.OBJECT_WRITE.value),
            documentation="docs/ui/DEPLOYMENT.md",
            non_secret_settings={
                "endpoint": s.object_store_endpoint,
                "bucket": s.object_store_bucket,
            },
        ),
        Connector(
            connector_id="identity",
            display_name="Identity provider",
            purpose="OIDC authentication and MFA assurance.",
            secret_refs=(OIDC_CLIENT_SECRET,),
            capabilities=(),
            documentation="docs/ui/SECURITY_MODEL.md",
            non_secret_settings={"issuer": s.oidc_issuer, "auth_mode": s.auth_mode.value},
        ),
        Connector(
            connector_id="database",
            display_name="PostgreSQL",
            purpose="Canonical operational state, per data_model/schema.sql.",
            secret_refs=(),
            capabilities=(
                Capability.DATABASE_READ.value,
                Capability.DATABASE_WRITE.value,
                Capability.PII_READ.value,
                Capability.AUDIT_READ.value,
            ),
            documentation="data_model/README.md",
            testable=False,
            non_secret_settings={
                "core_configured": bool(s.database_url),
                "pii_configured": bool(s.pii_database_url),
                "audit_configured": bool(s.audit_database_url),
            },
            notes=(
                "Three separate least-privilege pools. Reporting Connected because one of "
                "them resolves would hide exactly the failure that matters."
            ),
        ),
        Connector(
            connector_id="workflow",
            display_name="Durable workflow runtime",
            purpose="Durable execution, idempotency, and unknown-outcome reconciliation.",
            secret_refs=(),
            capabilities=(Capability.WORKFLOW_START.value, Capability.WORKFLOW_SIGNAL.value),
            documentation="orchestration/architecture.md",
            testable=False,
            non_secret_settings={
                "endpoint": s.workflow_endpoint,
                "namespace": s.workflow_namespace,
            },
        ),
    )


_last_tests: dict[str, dict[str, Any]] = {}


def _state_for(connector: Connector) -> ConnectorState:
    settings = get_settings()
    store = get_secret_store(settings)
    snapshot = get_capability_service().snapshot()

    if connector.connector_id == "database":
        configured = [
            bool(settings.database_url),
            bool(settings.pii_database_url),
            bool(settings.audit_database_url),
        ]
        if not any(configured):
            return ConnectorState.NOT_CONFIGURED
        return ConnectorState.HEALTHY if all(configured) else ConnectorState.DEGRADED

    if connector.connector_id == "workflow":
        return (
            ConnectorState.CONFIGURED_UNTESTED
            if settings.workflow_endpoint
            else ConnectorState.NOT_CONFIGURED
        )

    if connector.connector_id == "identity":
        if settings.allows_local_dev_identity:
            return ConnectorState.DEGRADED
        return ConnectorState.HEALTHY if settings.oidc_issuer else ConnectorState.NOT_CONFIGURED

    if connector.connector_id == "object_store":
        ready = bool(settings.object_store_endpoint and settings.object_store_bucket)
        return ConnectorState.CONFIGURED_UNTESTED if ready else ConnectorState.NOT_CONFIGURED

    required = connector.secret_refs[:1]
    if not required:
        return ConnectorState.NOT_CONFIGURED
    meta = store.status(required[0])
    if meta.state is SecretState.NOT_SET:
        return ConnectorState.NOT_CONFIGURED
    if meta.state in (SecretState.INVALID, SecretState.REVOKED):
        return ConnectorState.BLOCKED

    test = _last_tests.get(connector.connector_id)
    if test is None:
        return ConnectorState.CONFIGURED_UNTESTED
    if test.get("ok"):
        for cap_name in connector.capabilities:
            status = snapshot.statuses.get(Capability(cap_name))
            if status and status.state.is_usable:
                return ConnectorState.HEALTHY
        return ConnectorState.DEGRADED
    return ConnectorState.BLOCKED


def list_connectors() -> list[dict[str, Any]]:
    settings = get_settings()
    store = get_secret_store(settings)
    out: list[dict[str, Any]] = []
    for connector in _connectors():
        meta = [store.status(ref).to_dict() for ref in connector.secret_refs]
        out.append(
            connector.to_dict(
                state=_state_for(connector),
                secrets_meta=meta,
                last_test=_last_tests.get(connector.connector_id),
            )
        )
    return out


def get_connector(connector_id: str) -> Connector:
    for connector in _connectors():
        if connector.connector_id == connector_id:
            return connector
    raise ValidationProblem(f"unknown connector {connector_id!r}")


# --- Tests ------------------------------------------------------------------


def test_connector(connector_id: str) -> dict[str, Any]:
    settings = get_settings()
    connector = get_connector(connector_id)
    if settings.is_demo:
        raise PermissionProblem(
            "Demo mode makes no external calls. Restart in local connected mode to test a connector."
        )
    if not connector.testable:
        raise ValidationProblem(
            f"{connector.display_name} has no non-mutating connection test in this build; "
            "its state is derived from configured settings and startup readiness."
        )

    if connector_id == "apify":
        result = _test_apify()
    elif connector_id in {"model_gateway", "openai", "anthropic"}:
        result = _test_model_provider(connector_id)
    elif connector_id == "object_store":
        result = _test_object_store()
    else:
        raise ValidationProblem(f"no test is implemented for {connector_id!r}")

    result["tested_at"] = utc_now_iso()
    result["connector_id"] = connector_id
    _last_tests[connector_id] = result
    return result


def _http_get(url: str, headers: dict[str, str]) -> tuple[int, dict[str, Any] | None, str | None]:
    import httpx  # noqa: PLC0415

    try:
        with httpx.Client(timeout=CONNECTION_TEST_TIMEOUT_SECONDS, follow_redirects=False) as client:
            response = client.get(url, headers=headers)
    except Exception as exc:  # noqa: BLE001 - reduced to a sanitized message
        return 0, None, redact(f"{type(exc).__name__}: {exc}")
    payload: dict[str, Any] | None
    try:
        payload = response.json()
    except ValueError:
        payload = None
    return response.status_code, payload, None


def _test_apify() -> dict[str, Any]:
    """Authenticated account lookup. Non-mutating, and it starts nothing."""
    store = get_secret_store()
    token = store.resolve_for_connector(APIFY_TOKEN, "apify")
    if not token:
        return {
            "ok": False,
            "state": ConnectorState.NOT_CONFIGURED.value,
            "detail": f"{APIFY_TOKEN.env_var} is not set.",
        }
    status, payload, error = _http_get(
        f"{APIFY_API_BASE}/v2/users/me",
        {"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    if error:
        return {"ok": False, "state": ConnectorState.DEGRADED.value, "detail": error}
    if status == 401:
        return {
            "ok": False,
            "state": ConnectorState.BLOCKED.value,
            "detail": "The token was rejected. Provide a valid token and restart.",
            "http_status": status,
        }
    if status != 200:
        return {
            "ok": False,
            "state": ConnectorState.DEGRADED.value,
            "detail": f"Unexpected response status {status} from the account endpoint.",
            "http_status": status,
        }
    data = (payload or {}).get("data") or {}
    # A deliberately narrow projection. The provider body is not forwarded.
    return {
        "ok": True,
        "state": ConnectorState.HEALTHY.value,
        "http_status": status,
        "account": {
            "username": data.get("username"),
            "plan": (data.get("plan") or {}).get("id") if isinstance(data.get("plan"), dict) else None,
        },
        "detail": (
            "Authenticated. This proves the credential works; it does not authorize any "
            "source, Actor, purpose, or run."
        ),
        "started_an_actor": False,
    }


_PRIVATE_HOST_PREFIXES = ("127.", "10.", "192.168.", "169.254.", "0.")


def assert_endpoint_allowed(url: str) -> None:
    """SSRF guard for operator-supplied model endpoints.

    An operator-configured base URL is the one place this application would
    otherwise make a request to an address of someone else's choosing.
    """
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise ValidationProblem("a custom model endpoint must use https")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValidationProblem("a custom model endpoint must name a host")
    if host in {"localhost", "metadata.google.internal"} or host.endswith(".local"):
        raise ValidationProblem(f"host {host!r} is not permitted for a model endpoint")
    if any(host.startswith(prefix) for prefix in _PRIVATE_HOST_PREFIXES):
        raise ValidationProblem(f"host {host!r} resolves to a private range and is not permitted")
    if host.startswith("172."):
        try:
            second = int(host.split(".")[1])
        except (IndexError, ValueError):
            second = -1
        if 16 <= second <= 31:
            raise ValidationProblem(f"host {host!r} resolves to a private range and is not permitted")


def _test_model_provider(connector_id: str) -> dict[str, Any]:
    settings = get_settings()
    store = get_secret_store()
    ref = {
        "model_gateway": MODEL_GATEWAY_KEY,
        "openai": OPENAI_API_KEY,
        "anthropic": ANTHROPIC_API_KEY,
    }[connector_id]
    key = store.resolve_for_connector(ref, connector_id)
    if not key:
        return {
            "ok": False,
            "state": ConnectorState.NOT_CONFIGURED.value,
            "detail": f"{ref.env_var} is not set.",
        }
    if connector_id == "model_gateway":
        if not settings.model_gateway_url:
            return {
                "ok": False,
                "state": ConnectorState.NOT_CONFIGURED.value,
                "detail": "MODEL_GATEWAY_URL is not set.",
            }
        assert_endpoint_allowed(settings.model_gateway_url)
    return {
        "ok": False,
        "state": ConnectorState.CONFIGURED_UNTESTED.value,
        "detail": (
            "A credential is present. This build does not ship a live provider probe, so the "
            "connector stays untested rather than being reported healthy on the strength of a "
            "variable being set. Implement the provider adapter to enable the structured-output "
            "probe described in the setup guide."
        ),
        "probe_sent": False,
    }


def _test_object_store() -> dict[str, Any]:
    settings = get_settings()
    if not (settings.object_store_endpoint and settings.object_store_bucket):
        return {
            "ok": False,
            "state": ConnectorState.NOT_CONFIGURED.value,
            "detail": "OBJECT_STORE_ENDPOINT and OBJECT_STORE_BUCKET must both be set.",
        }
    return {
        "ok": False,
        "state": ConnectorState.CONFIGURED_UNTESTED.value,
        "detail": (
            "Endpoint and bucket are configured. This build does not ship an object-store "
            "client, so read and write capability remain NOT_CONFIGURED."
        ),
    }


def reset_connection_tests() -> None:
    """Test-only."""
    _last_tests.clear()
