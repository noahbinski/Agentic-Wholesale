"""Stage-scoped tool allowlist enforcement.

The primary control is that a prohibited capability is absent from the agent's
surface entirely. This module is the enforcement point for what remains: a call
to a tool the current stage does not hold is refused before execution.

External content can never expand rights. Neither can a sub-task.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from .. import config
from ..errors import R


@dataclass(frozen=True)
class ToolDecision:
    allowed: bool
    tool_name: str
    stage: str
    reason_code: str | None = None
    detail: str = ""
    constraints: Mapping[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "tool_name": self.tool_name,
            "stage": self.stage,
            "reason_code": self.reason_code,
            "detail": self.detail,
            "constraints": dict(self.constraints) if self.constraints else None,
        }


def _allowlist(source: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
    return source if source is not None else config.tool_allowlist()


def never_granted(source: Mapping[str, Any] | None = None) -> frozenset[str]:
    return frozenset(_allowlist(source).get("never_granted") or ())


def stage_tools(stage: str, source: Mapping[str, Any] | None = None) -> frozenset[str]:
    stages = _allowlist(source).get("stages") or {}
    entry = stages.get(stage)
    if entry is None:
        return frozenset()
    return frozenset(entry.get("allowed") or ())


def check_tool(
    tool_name: str,
    stage: str,
    *,
    parent_tools: Iterable[str] | None = None,
    source: Mapping[str, Any] | None = None,
) -> ToolDecision:
    """Decide whether `stage` may call `tool_name`.

    `parent_tools` constrains a sub-task to a subset of its parent's rights.
    """
    allowlist = _allowlist(source)

    # never_granted wins unconditionally, ahead of any stage grant.
    if tool_name in never_granted(allowlist):
        return ToolDecision(
            allowed=False,
            tool_name=tool_name,
            stage=stage,
            reason_code=R.TOOL_CALL_OUTSIDE_ALLOWLIST,
            detail=f"{tool_name} is never granted to any stage",
        )

    stages = allowlist.get("stages") or {}
    if stage not in stages:
        return ToolDecision(
            allowed=False,
            tool_name=tool_name,
            stage=stage,
            reason_code=R.TOOL_CALL_OUTSIDE_ALLOWLIST,
            detail=f"stage {stage!r} has no allowlist entry",
        )

    granted = stage_tools(stage, allowlist)
    if tool_name not in granted:
        return ToolDecision(
            allowed=False,
            tool_name=tool_name,
            stage=stage,
            reason_code=R.TOOL_CALL_OUTSIDE_ALLOWLIST,
            detail=f"{tool_name} is not granted to stage {stage}",
        )

    if parent_tools is not None:
        parent = frozenset(parent_tools)
        if tool_name not in parent:
            return ToolDecision(
                allowed=False,
                tool_name=tool_name,
                stage=stage,
                reason_code=R.TOOL_CALL_OUTSIDE_ALLOWLIST,
                detail=f"{tool_name} is outside the parent task's rights; a sub-task cannot widen them",
            )

    constraints = ((stages[stage].get("constraints") or {}).get(tool_name))
    return ToolDecision(
        allowed=True,
        tool_name=tool_name,
        stage=stage,
        constraints=constraints,
    )


def check_constraints(
    decision: ToolDecision,
    satisfied: Iterable[str],
) -> ToolDecision:
    """Verify a tool's declared preconditions before the call executes."""
    if not decision.allowed or not decision.constraints:
        return decision

    required = set(decision.constraints.get("requires") or ())
    prohibited = set(decision.constraints.get("prohibited") or ())
    present = set(satisfied)

    missing = sorted(required - present)
    if missing:
        return ToolDecision(
            allowed=False,
            tool_name=decision.tool_name,
            stage=decision.stage,
            reason_code=R.TOOL_CALL_OUTSIDE_ALLOWLIST,
            detail=f"unmet preconditions for {decision.tool_name}: {', '.join(missing)}",
            constraints=decision.constraints,
        )

    violated = sorted(prohibited & present)
    if violated:
        return ToolDecision(
            allowed=False,
            tool_name=decision.tool_name,
            stage=decision.stage,
            reason_code=R.TOOL_CALL_OUTSIDE_ALLOWLIST,
            detail=f"prohibited conditions present for {decision.tool_name}: {', '.join(violated)}",
            constraints=decision.constraints,
        )

    return decision


def external_effect_tools(source: Mapping[str, Any] | None = None) -> frozenset[str]:
    """Tools that touch the outside world, and therefore require an idempotency key."""
    tools = (_allowlist(source).get("tools") or {})
    return frozenset(name for name, spec in tools.items() if (spec or {}).get("effects") == "EXTERNAL")


def audit_record(decision: ToolDecision, arguments_sha256: str | None = None) -> dict[str, Any]:
    """Shape an audit event for a tool call, allowed or refused."""
    return {
        "category": "TOOL_CALL",
        "action": decision.tool_name,
        "outcome": "SUCCESS" if decision.allowed else "DENIED",
        "tool_call": {
            "tool_name": decision.tool_name,
            "stage": decision.stage,
            "allowlisted": decision.allowed,
            "arguments_sha256": arguments_sha256,
            "refused_reason": None if decision.allowed else decision.detail,
        },
        "reason_codes": [] if decision.allowed else [decision.reason_code],
    }


def assert_no_prohibited_grants(source: Mapping[str, Any] | None = None) -> Sequence[str]:
    """Verify no stage grants a never-granted tool. Run in CI.

    Returns the violations; an empty sequence means the configuration is sound.
    """
    allowlist = _allowlist(source)
    forbidden = never_granted(allowlist)
    violations: list[str] = []
    for stage, entry in (allowlist.get("stages") or {}).items():
        for tool in entry.get("allowed") or ():
            if tool in forbidden:
                violations.append(f"{stage} grants never-granted tool {tool}")
    return tuple(violations)


def assert_tools_declared(source: Mapping[str, Any] | None = None) -> Sequence[str]:
    """Verify every granted tool has a definition. Run in CI."""
    allowlist = _allowlist(source)
    declared = set((allowlist.get("tools") or {}).keys())
    violations: list[str] = []
    for stage, entry in (allowlist.get("stages") or {}).items():
        for tool in entry.get("allowed") or ():
            if tool not in declared:
                violations.append(f"{stage} grants undeclared tool {tool}")
    return tuple(violations)
