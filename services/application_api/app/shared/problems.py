"""Problem taxonomy and its HTTP mapping.

Each class of failure is distinct on the wire, because the operator's next action
differs for each. A policy block is not a server error; a missing adapter is not a
policy block; neither is a permission failure.
"""
from __future__ import annotations

from typing import Any

from .envelope import Resolution

PROBLEM_NAMESPACE = "urn:agentic-wholesale:problem"


class ProblemError(Exception):
    """Base for every failure the API reports to a client.

    Carries the reason codes verbatim from the deterministic engine. The API
    never invents, renames, or softens a code.
    """

    problem_type = "internal-defect"
    title = "Internal defect"
    status = 500
    retryable = False

    def __init__(
        self,
        detail: str,
        *,
        reason_codes: list[str] | None = None,
        resolution: list[Resolution] | None = None,
        versions: dict[str, Any] | None = None,
        required_capability: str | None = None,
        capability_state: str | None = None,
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        self.reason_codes = reason_codes or []
        self.resolution = resolution or []
        self.versions = versions or {}
        self.required_capability = required_capability
        self.capability_state = capability_state

    @property
    def type_uri(self) -> str:
        return f"{PROBLEM_NAMESPACE}:{self.problem_type}"


class ValidationProblem(ProblemError):
    problem_type = "validation"
    title = "Request failed validation"
    status = 422


class MalformedRequestProblem(ProblemError):
    problem_type = "malformed-request"
    title = "Malformed request"
    status = 400


class UnauthenticatedProblem(ProblemError):
    problem_type = "unauthenticated"
    title = "Not authenticated"
    status = 401


class PermissionProblem(ProblemError):
    problem_type = "permission"
    title = "Not authorized for this action"
    status = 403


class NotFoundProblem(ProblemError):
    """Also used for out-of-scope resources.

    A resource outside the caller's scope is indistinguishable from one that does
    not exist. Cross-organization URL guessing must not confirm existence.
    """

    problem_type = "not-found"
    title = "Not found in scope"
    status = 404


class PolicyBlockProblem(ProblemError):
    """A deterministic gate said no. This is a decision, not a fault."""

    problem_type = "policy-block"
    title = "Blocked by policy"
    status = 409


class StateConflictProblem(ProblemError):
    problem_type = "state-conflict"
    title = "Conflicting state"
    status = 409


class StaleVersionProblem(ProblemError):
    """The caller's base hash or ETag no longer matches, or an approval expired."""

    problem_type = "stale-version"
    title = "Stale version"
    status = 412


class RateLimitProblem(ProblemError):
    problem_type = "rate-limit"
    title = "Rate or spend guard reached"
    status = 429
    retryable = True


class CapabilityUnavailableProblem(ProblemError):
    """A required adapter is not connected.

    Distinct from a policy block on purpose: the remedy is installation work, not
    a compliance decision, and the two must never share a UI treatment.
    """

    problem_type = "capability-unavailable"
    title = "Capability not available"
    status = 503


class UnsupportedProblem(ProblemError):
    """The capability does not exist and is not planned behind a switch.

    Rendering this as a disabled control would imply an override exists.
    """

    problem_type = "unsupported"
    title = "Capability does not exist"
    status = 501


class ProviderTimeoutProblem(ProblemError):
    """The external outcome is unknown.

    Never reported as a failure: an unknown outcome that is retried as a failure
    is how duplicate external actions happen.
    """

    problem_type = "provider-unknown-outcome"
    title = "Provider outcome unknown"
    status = 504
    retryable = False
