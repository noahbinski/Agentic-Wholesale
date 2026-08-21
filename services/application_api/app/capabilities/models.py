"""Capability vocabulary.

Seven states, and the distinctions between them are the point:

* ``NOT_CONFIGURED`` is an installation fact - an adapter is missing.
* ``BLOCKED_BY_POLICY`` is a decision - a gate said no, and there is a reason code.
* ``UNSUPPORTED`` means the capability does not exist and no switch will enable it.
* ``DEGRADED`` means it works partially and the shortfall is named.
* ``NEEDS_HUMAN`` means the machine part is done and a person has not acted.
* ``QUARANTINED`` means data or a run is held pending review.
* ``AVAILABLE`` means it will actually work right now.

Collapsing any two of these into one grey disabled control is the failure this
enumeration prevents.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class CapabilityState(StrEnum):
    AVAILABLE = "AVAILABLE"
    DEGRADED = "DEGRADED"
    NOT_CONFIGURED = "NOT_CONFIGURED"
    BLOCKED_BY_POLICY = "BLOCKED_BY_POLICY"
    NEEDS_HUMAN = "NEEDS_HUMAN"
    QUARANTINED = "QUARANTINED"
    UNSUPPORTED = "UNSUPPORTED"

    @property
    def is_usable(self) -> bool:
        return self in (CapabilityState.AVAILABLE, CapabilityState.DEGRADED)


class Capability(StrEnum):
    CONFIG_READ = "CONFIG_READ"
    CONFIG_DRAFT_WRITE = "CONFIG_DRAFT_WRITE"
    CONFIG_PROMOTE_LOCAL = "CONFIG_PROMOTE_LOCAL"
    ENGINE_DOCTOR = "ENGINE_DOCTOR"
    ENGINE_VALIDATE = "ENGINE_VALIDATE"
    DATABASE_READ = "DATABASE_READ"
    DATABASE_WRITE = "DATABASE_WRITE"
    PII_READ = "PII_READ"
    AUDIT_READ = "AUDIT_READ"
    AUDIT_WRITE = "AUDIT_WRITE"
    APIFY_DISCOVERY = "APIFY_DISCOVERY"
    APIFY_BOUNDED_SAMPLE = "APIFY_BOUNDED_SAMPLE"
    APIFY_PRODUCTION_RUN = "APIFY_PRODUCTION_RUN"
    MODEL_CALL = "MODEL_CALL"
    WORKFLOW_START = "WORKFLOW_START"
    WORKFLOW_SIGNAL = "WORKFLOW_SIGNAL"
    HUMAN_SEND_ADAPTER = "HUMAN_SEND_ADAPTER"
    ESIGN_ADAPTER = "ESIGN_ADAPTER"
    OBJECT_READ = "OBJECT_READ"
    OBJECT_WRITE = "OBJECT_WRITE"


@dataclass(frozen=True)
class Remediation:
    summary: str
    steps: tuple[str, ...] = ()
    setup_route: str | None = None
    documentation: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "summary": self.summary,
            "steps": list(self.steps),
            "setup_route": self.setup_route,
            "documentation": self.documentation,
        }


@dataclass(frozen=True)
class CapabilityStatus:
    capability: Capability
    state: CapabilityState
    reason: str
    required_adapter: str | None = None
    configured_connection: str | None = None
    permitted_roles: tuple[str, ...] = ()
    available_in_runtime_modes: tuple[str, ...] = ()
    last_tested_at: str | None = None
    remediation: Remediation | None = None
    reason_codes: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = field(default_factory=tuple)
    operational_consequence: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "capability": self.capability.value,
            "state": self.state.value,
            "reason": self.reason,
            "required_adapter": self.required_adapter,
            "configured_connection": self.configured_connection,
            "permitted_roles": list(self.permitted_roles),
            "available_in_runtime_modes": list(self.available_in_runtime_modes),
            "last_tested_at": self.last_tested_at,
            "remediation": self.remediation.to_dict() if self.remediation else None,
            "reason_codes": list(self.reason_codes),
            "depends_on": list(self.depends_on),
            "operational_consequence": self.operational_consequence,
        }
