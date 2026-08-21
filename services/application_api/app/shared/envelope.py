"""The single success envelope every read and mutation returns.

Two properties matter more than the shape itself:

* ``reason_codes`` may be non-empty on a *successful* read. A read that succeeds
  while the underlying thing is blocked must say so, and the browser must not
  have to infer that from an HTTP status.
* ``meta.capabilities`` travels with every response, so a client can never drift
  into believing a capability exists because a URL happened to resolve.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    """RFC 3339 UTC. Transport is always UTC; localisation is a display concern."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class ResponseVersions(BaseModel):
    app: str
    api: str
    engine: str
    git_commit: str | None = None
    market_configuration_sha256: str | None = None
    workspace_root: str | None = None


class ResponseMeta(BaseModel):
    request_id: str
    served_at: str = Field(default_factory=utc_now_iso)
    runtime_mode: str
    capabilities: list[str] = Field(default_factory=list)
    versions: ResponseVersions
    synthetic: bool = False
    """True only in DEMO mode. Watermarks every byte of fabricated data."""


class Envelope(BaseModel):
    data: Any = None
    meta: ResponseMeta
    warnings: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)


class Resolution(BaseModel):
    """What a human would have to do to clear a stop.

    A block without a resolution is an instruction to work around the system.
    """

    kind: str
    owner_role: str | None = None
    required_evidence: list[str] = Field(default_factory=list)
    runbook: str | None = None
    detail: str | None = None


class ProblemDetail(BaseModel):
    """RFC 9457 problem details, extended with the vocabulary this system uses."""

    type: str
    title: str
    status: int
    detail: str
    instance: str | None = None
    request_id: str | None = None
    reason_codes: list[str] = Field(default_factory=list)
    resolution: list[Resolution] = Field(default_factory=list)
    versions: dict[str, Any] = Field(default_factory=dict)
    retryable: bool = False
    required_capability: str | None = None
    capability_state: str | None = None
