"""Shared request plumbing: request identity, envelopes, and the local principal.

Authentication here is deliberately minimal and deliberately loud. Production
refuses to start without OIDC (see ``settings.build_settings``), so the only
principal this build can mint is a development one - and it is labelled as such
in every response and every audit actor, rather than quietly resembling a real
user.
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass
from typing import Any

from fastapi import Request

from ..capabilities.service import get_capability_service
from ..config_studio.catalog import read_state
from ..engine_adapter.adapter import get_engine_adapter
from ..settings import Settings, get_settings
from ..shared.envelope import Envelope, ResponseMeta, ResponseVersions


@dataclass(frozen=True)
class Principal:
    subject: str
    display_name: str
    roles: tuple[str, ...]
    organization_id: str
    actor_kind: str
    """HUMAN | DEVELOPMENT | SERVICE. Recorded on every audited action."""
    authenticated: bool
    assurance: str
    warning: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "subject": self.subject,
            "display_name": self.display_name,
            "roles": list(self.roles),
            "organization_id": self.organization_id,
            "actor_kind": self.actor_kind,
            "authenticated": self.authenticated,
            "assurance": self.assurance,
            "warning": self.warning,
        }


_LOCAL_DEV_PRINCIPAL = Principal(
    subject="local-dev",
    display_name="Local development identity",
    # Roles are granted for local evaluation only. Separation of duties still
    # applies: holding two roles does not let one identity satisfy both halves
    # of an approval pair.
    roles=(
        "PRINCIPAL_OPERATOR",
        "LEGAL_COMPLIANCE_OWNER",
        "ACQUISITIONS_LEAD",
        "SOURCE_OWNER",
        "READ_ONLY_AUDITOR",
    ),
    organization_id="local",
    actor_kind="DEVELOPMENT",
    authenticated=True,
    assurance="NONE",
    warning=(
        "Development identity. Not an authenticated user, and refused entirely when "
        "APP_ENV=production."
    ),
)

_ANONYMOUS = Principal(
    subject="anonymous",
    display_name="Unauthenticated",
    roles=(),
    organization_id="",
    actor_kind="SERVICE",
    authenticated=False,
    assurance="NONE",
    warning="No identity provider is configured and local development identity is disabled.",
)


def current_principal(settings: Settings | None = None) -> Principal:
    settings = settings or get_settings()
    if settings.allows_local_dev_identity or settings.is_demo:
        return _LOCAL_DEV_PRINCIPAL
    return _ANONYMOUS


def new_request_id() -> str:
    return f"req_{secrets.token_hex(8)}"


def _market_configuration_hash() -> str | None:
    try:
        return read_state("market.target_market", include_content=False).content_sha256
    except Exception:  # noqa: BLE001 - versions must never break a response
        return None


def build_meta(request: Request | None, *, synthetic: bool = False) -> ResponseMeta:
    settings = get_settings()
    adapter = get_engine_adapter()
    request_id = getattr(request.state, "request_id", None) if request else None
    return ResponseMeta(
        request_id=request_id or new_request_id(),
        runtime_mode=settings.runtime_mode.value,
        capabilities=get_capability_service().snapshot().usable(),
        versions=ResponseVersions(
            app=settings.app_version,
            api=settings.api_version,
            engine=adapter.engine_version(),
            git_commit=adapter.git_commit(),
            market_configuration_sha256=_market_configuration_hash(),
            workspace_root=str(settings.workspace_root),
        ),
        synthetic=synthetic or settings.is_demo,
    )


def envelope(
    request: Request | None,
    data: Any,
    *,
    warnings: list[str] | None = None,
    reason_codes: list[str] | None = None,
    synthetic: bool = False,
) -> Envelope:
    """Wrap a payload.

    ``reason_codes`` may be populated on a successful read. A read that succeeds
    while the thing it describes is blocked must say so in the body, not only in
    the status line.
    """
    settings = get_settings()
    combined = list(warnings or [])
    combined.extend(settings.warnings)
    return Envelope(
        data=data,
        meta=build_meta(request, synthetic=synthetic),
        warnings=combined,
        reason_codes=list(reason_codes or []),
    )
