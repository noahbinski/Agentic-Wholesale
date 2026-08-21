"""WorkflowPort - the boundary to a durable execution runtime.

The repository specifies workflow semantics in ``orchestration/`` and does not
implement an executor. That absence is a fact the application reports, not a hole
it fills: workflow logic must never migrate into route handlers or React.

The default implementation therefore refuses durable work. It does not queue,
simulate, or optimistically acknowledge. A caller that receives
``CapabilityUnavailableProblem`` has learned the truth, which is the correct
outcome under the functional-honesty rule.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

from ..capabilities.models import Capability
from ..shared.envelope import Resolution, utc_now_iso
from ..shared.problems import CapabilityUnavailableProblem


class OperationStatus(StrEnum):
    """Lifecycle states. Every one of these is observed, never inferred."""

    NOT_STARTED = "NOT_STARTED"
    INTENT_RECORDED = "INTENT_RECORDED"
    PREFLIGHT = "PREFLIGHT"
    RUNNING = "RUNNING"
    AWAITING_HUMAN = "AWAITING_HUMAN"
    HELD = "HELD"
    COMPLETED = "COMPLETED"
    BLOCKED = "BLOCKED"
    QUARANTINED = "QUARANTINED"
    FAILED = "FAILED"
    NEEDS_RECONCILIATION = "NEEDS_RECONCILIATION"
    """An external outcome is unknown. Never reported as FAILED: retrying an
    unknown outcome as a failure is how duplicate external actions happen."""


class ProgressKind(StrEnum):
    DETERMINATE = "DETERMINATE"
    STEP_BASED = "STEP_BASED"
    INDETERMINATE = "INDETERMINATE"


@dataclass(frozen=True)
class WorkflowCapabilities:
    runtime_id: str
    runtime_version: str | None
    connected: bool
    supports_durable_operations: bool
    supports_signals: bool
    supports_event_stream: bool
    supports_external_actions: bool
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "runtime_id": self.runtime_id,
            "runtime_version": self.runtime_version,
            "connected": self.connected,
            "supports_durable_operations": self.supports_durable_operations,
            "supports_signals": self.supports_signals,
            "supports_event_stream": self.supports_event_stream,
            "supports_external_actions": self.supports_external_actions,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class OperationState:
    operation_id: str
    kind: str
    correlation_id: str
    stage: str | None
    status: OperationStatus
    started_at: str | None
    last_event_at: str | None
    current_step: str | None
    attempt: int
    provider_reference: str | None
    idempotency_state: str
    retry_classification: str
    reason_codes: tuple[str, ...]
    progress_kind: ProgressKind
    progress_value: float | None = None
    """Populated only when ``progress_kind`` is DETERMINATE. A fabricated
    percentage is a defect, not a nicety."""
    next_expected_event: str | None = None
    events: tuple[dict[str, Any], ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "operation_id": self.operation_id,
            "kind": self.kind,
            "correlation_id": self.correlation_id,
            "stage": self.stage,
            "status": self.status.value,
            "started_at": self.started_at,
            "last_event_at": self.last_event_at,
            "current_step": self.current_step,
            "attempt": self.attempt,
            "provider_reference": self.provider_reference,
            "idempotency_state": self.idempotency_state,
            "retry_classification": self.retry_classification,
            "reason_codes": list(self.reason_codes),
            "progress_kind": self.progress_kind.value,
            "progress_value": self.progress_value if self.progress_kind is ProgressKind.DETERMINATE else None,
            "next_expected_event": self.next_expected_event,
            "events": list(self.events),
        }


@dataclass(frozen=True)
class StageRequest:
    kind: str
    stage: str
    subject_id: str
    idempotency_key: str
    requested_by: str
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OperationReference:
    operation_id: str
    correlation_id: str
    accepted_at: str


class WorkflowPort(Protocol):
    def capabilities(self) -> WorkflowCapabilities: ...

    def submit_stage_request(self, request: StageRequest) -> OperationReference: ...

    def get_operation(self, operation_id: str) -> OperationState: ...

    def signal_approval(self, operation_id: str, approval_id: str) -> dict[str, Any]: ...

    def signal_hold(self, operation_id: str, hold: dict[str, Any]) -> dict[str, Any]: ...

    def signal_release(self, operation_id: str, approval_id: str) -> dict[str, Any]: ...

    def signal_opt_out(self, deal_id: str, evidence_ref: str) -> dict[str, Any]: ...

    def abort_source_run(self, operation_id: str, reason: str) -> dict[str, Any]: ...


_MISSING_RUNTIME_DETAIL = (
    "No durable workflow runtime is connected. Operations that must survive a process "
    "restart, deduplicate an external call, or reconcile an unknown provider outcome "
    "cannot be started."
)

_RESOLUTION = [
    Resolution(
        kind="INSTALLATION",
        owner_role="DATA_ENGINEER",
        required_evidence=[
            "A deployed durable executor matching orchestration/architecture.md",
            "WORKFLOW_ENDPOINT and WORKFLOW_NAMESPACE",
            "A WorkflowPort implementation mapping requests, signals, and events",
        ],
        runbook="docs/ui/ARCHITECTURE.md",
        detail=(
            "The adapter maps requests and signals onto a real runtime. It does not "
            "reproduce the workflow pseudocode in the application layer."
        ),
    )
]


class UnavailableWorkflowPort:
    """The production-safe default.

    Every durable method raises. None of them returns a plausible-looking
    acknowledgement, because an acknowledgement the runtime never received is
    indistinguishable, to the operator, from work that is actually happening.
    """

    runtime_id = "none"

    def capabilities(self) -> WorkflowCapabilities:
        return WorkflowCapabilities(
            runtime_id=self.runtime_id,
            runtime_version=None,
            connected=False,
            supports_durable_operations=False,
            supports_signals=False,
            supports_event_stream=False,
            supports_external_actions=False,
            detail=_MISSING_RUNTIME_DETAIL,
        )

    def _refuse(self, action: str) -> None:
        raise CapabilityUnavailableProblem(
            f"{action} requires a durable workflow runtime. {_MISSING_RUNTIME_DETAIL}",
            resolution=_RESOLUTION,
            required_capability=Capability.WORKFLOW_START.value,
            capability_state="NOT_CONFIGURED",
        )

    def submit_stage_request(self, request: StageRequest) -> OperationReference:
        self._refuse(f"Stage request {request.kind!r} for stage {request.stage}")
        raise AssertionError("unreachable")

    def get_operation(self, operation_id: str) -> OperationState:
        self._refuse("Reading operation state")
        raise AssertionError("unreachable")

    def signal_approval(self, operation_id: str, approval_id: str) -> dict[str, Any]:
        self._refuse("Delivering an approval signal")
        raise AssertionError("unreachable")

    def signal_hold(self, operation_id: str, hold: dict[str, Any]) -> dict[str, Any]:
        self._refuse("Delivering a hold signal")
        raise AssertionError("unreachable")

    def signal_release(self, operation_id: str, approval_id: str) -> dict[str, Any]:
        self._refuse("Delivering a release signal")
        raise AssertionError("unreachable")

    def signal_opt_out(self, deal_id: str, evidence_ref: str) -> dict[str, Any]:
        # Opt-out is the one signal whose unavailability is genuinely dangerous,
        # so it refuses loudest: an operator must not believe a suppression took
        # effect when nothing recorded it.
        raise CapabilityUnavailableProblem(
            "An opt-out cannot be recorded without a durable runtime and an audit ledger. "
            "Record it through the documented manual suppression procedure and do not "
            "treat this application as having captured it.",
            resolution=[
                Resolution(
                    kind="HUMAN_ACTION",
                    owner_role="LEGAL_COMPLIANCE_OWNER",
                    required_evidence=["Manual suppression record", "Audit entry"],
                    runbook="shared/runbooks/opt_out_handling.md",
                )
            ],
            required_capability=Capability.WORKFLOW_SIGNAL.value,
            capability_state="NOT_CONFIGURED",
        )

    def abort_source_run(self, operation_id: str, reason: str) -> dict[str, Any]:
        self._refuse("Aborting a source run")
        raise AssertionError("unreachable")


class ReferenceLocalWorkflowPort(UnavailableWorkflowPort):
    """Deterministic, read-only, in-process operations only.

    Reserved for jobs with no external effect and no deal-state advancement -
    a doctor run, a configuration validation. It inherits every refusal above and
    overrides only what it can honestly do, so adding a capability here requires a
    deliberate override rather than an omission.
    """

    runtime_id = "reference-local"

    def __init__(self) -> None:
        self._operations: dict[str, OperationState] = {}

    def capabilities(self) -> WorkflowCapabilities:
        return WorkflowCapabilities(
            runtime_id=self.runtime_id,
            runtime_version="0.1.0",
            connected=True,
            supports_durable_operations=False,
            supports_signals=False,
            supports_event_stream=True,
            supports_external_actions=False,
            detail=(
                "In-process reference runtime. Runs deterministic, read-only local jobs such as "
                "doctor and configuration validation. It cannot advance deal state, perform an "
                "external action, or survive a process restart."
            ),
        )

    def record_local_operation(self, state: OperationState) -> None:
        self._operations[state.operation_id] = state

    def get_operation(self, operation_id: str) -> OperationState:
        state = self._operations.get(operation_id)
        if state is None:
            from ..shared.problems import NotFoundProblem  # noqa: PLC0415

            raise NotFoundProblem(f"operation {operation_id} is not known to the reference runtime")
        return state


_port: WorkflowPort | None = None


def get_workflow_port() -> WorkflowPort:
    global _port
    if _port is None:
        from ..settings import get_settings  # noqa: PLC0415

        settings = get_settings()
        # A configured endpoint does not make a runtime real. Until an adapter is
        # implemented and verified against a deployment, the default stands.
        _port = ReferenceLocalWorkflowPort() if not settings.workflow_endpoint else UnavailableWorkflowPort()
    return _port


def reset_workflow_port() -> None:
    """Test-only."""
    global _port
    _port = None


def local_operation(
    operation_id: str,
    *,
    kind: str,
    stage: str | None = None,
    status: OperationStatus = OperationStatus.COMPLETED,
    current_step: str | None = None,
    reason_codes: tuple[str, ...] = (),
    events: tuple[dict[str, Any], ...] = (),
) -> OperationState:
    """Build the state record for an in-process deterministic job."""
    now = utc_now_iso()
    return OperationState(
        operation_id=operation_id,
        kind=kind,
        correlation_id=operation_id,
        stage=stage,
        status=status,
        started_at=now,
        last_event_at=now,
        current_step=current_step,
        attempt=1,
        provider_reference=None,
        idempotency_state="NOT_APPLICABLE",
        retry_classification="NOT_RETRYABLE",
        reason_codes=reason_codes,
        progress_kind=ProgressKind.STEP_BASED,
        progress_value=None,
        next_expected_event=None,
        events=events,
    )
