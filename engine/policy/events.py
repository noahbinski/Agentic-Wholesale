"""The event registry, and the checks that keep it honest.

`orchestration/events.yaml` declares every event the system may emit. This module
loads it and validates it against the things it claims to reference: stage
directories that exist, deal states the database will actually accept, PII classes
the envelope schema recognizes.

The point is that an event contract cannot drift quietly. A registry that names a
stage nobody built, or a state the database would reject, is a promise the system
cannot keep — and it fails here rather than in production at the moment a deal
tries to move.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import re
from typing import Any, Mapping

from .. import config
from ..errors import ConfigError, R

REGISTRY_PATH = "orchestration/events.yaml"

# Emitters and consumers that are not stages.
RESERVED_EMITTERS = frozenset({"SYSTEM", "WEBHOOK", "SCHEDULER", "OPERATOR"})
RESERVED_CONSUMERS = frozenset({"SYSTEM", "AUDIT", "OPERATOR_UI", "METRICS", "SCHEDULER"})

# Transition targets that stand for a set of states rather than one state.
RESERVED_TRANSITION_TOKENS = frozenset({"ANY", "PRIOR_STATE", "ANY_THROUGH_CONTRACTED"})

FAMILIES = frozenset({
    "MARKET", "SOURCE", "PROPERTY", "DEAL", "COMPLIANCE",
    "OUTREACH", "CONTRACT", "TRANSACTION", "FRAUD", "SYSTEM",
})

AUDIT_CLASSES = frozenset({"MANDATORY", "STANDARD"})

PRODUCER_KINDS = frozenset({"SERVICE", "WORKFLOW", "HUMAN", "AGENT", "WEBHOOK", "SCHEDULER"})

PII_CLASSES = frozenset({
    "PUBLIC_PROPERTY", "PUBLIC_RECORD_PERSON", "CONTACT_PII", "SENSITIVE_CONTEXT",
})

_EVENT_NAME = re.compile(r"^[A-Z][A-Za-z0-9]*$")

REQUIRED_KEYS = (
    "name", "family", "emitted_by", "producer_kinds", "trigger",
    "external_action", "approval_required", "deal_transition",
    "payload_required", "consumers", "audit", "pii_classes",
)


@dataclass(frozen=True)
class Event:
    """One event's contract."""

    name: str
    family: str
    emitted_by: str
    producer_kinds: tuple[str, ...]
    trigger: str
    external_action: bool
    approval_required: bool
    deal_transition: Mapping[str, Any] | None
    payload_required: tuple[str, ...]
    consumers: tuple[str, ...]
    audit: str
    pii_classes: tuple[str, ...]
    note: str | None = None

    @property
    def moves_a_deal(self) -> bool:
        return self.deal_transition is not None

    @property
    def requires_idempotency_key(self) -> bool:
        """Externally visible actions must be safe to retry."""
        return self.external_action


# --- Loading ----------------------------------------------------------------

@lru_cache(maxsize=1)
def registry() -> dict[str, Any]:
    return config.load_yaml(REGISTRY_PATH)


@lru_cache(maxsize=1)
def events() -> tuple[Event, ...]:
    parsed: list[Event] = []
    for raw in registry().get("events") or []:
        missing = [key for key in REQUIRED_KEYS if key not in raw]
        if missing:
            raise ConfigError(
                R.POLICY_PACK_MISSING,
                f"event {raw.get('name', '<unnamed>')!r} is missing {missing}",
                path=REGISTRY_PATH,
            )
        parsed.append(Event(
            name=raw["name"],
            family=raw["family"],
            emitted_by=raw["emitted_by"],
            producer_kinds=tuple(raw["producer_kinds"] or ()),
            trigger=raw["trigger"],
            external_action=bool(raw["external_action"]),
            approval_required=bool(raw["approval_required"]),
            deal_transition=raw["deal_transition"],
            payload_required=tuple(raw["payload_required"] or ()),
            consumers=tuple(raw["consumers"] or ()),
            audit=raw["audit"],
            pii_classes=tuple(raw["pii_classes"] or ()),
            note=raw.get("note"),
        ))
    return tuple(parsed)


def event_names() -> frozenset[str]:
    return frozenset(e.name for e in events())


def event(name: str) -> Event:
    """Look up one event. An unknown name is a defect, not a shrug."""
    for candidate in events():
        if candidate.name == name:
            return candidate
    raise ConfigError(
        R.POLICY_PACK_MISSING,
        f"{name!r} is not a registered event type; see {REGISTRY_PATH}",
        event_type=name,
    )


def mandatory_audit_events() -> frozenset[str]:
    """Events that may never be sampled, dropped, or summarized."""
    return frozenset(e.name for e in events() if e.audit == "MANDATORY")


def external_action_events() -> frozenset[str]:
    return frozenset(e.name for e in events() if e.external_action)


# --- The things the registry claims to reference ----------------------------

@lru_cache(maxsize=1)
def stage_names() -> frozenset[str]:
    """Stage directory names, which are what `emitted_by` and `consumers` use."""
    root = config.workspace_root() / "stages"
    return frozenset(p.name for p in root.iterdir() if p.is_dir())


_ENUM_BODY = re.compile(
    r"CREATE\s+TYPE\s+core\.deal_status\s+AS\s+ENUM\s*\((.*?)\)\s*;",
    re.IGNORECASE | re.DOTALL,
)


@lru_cache(maxsize=1)
def deal_states() -> frozenset[str]:
    """Deal states, read from the database enum that is their canonical home.

    Parsed rather than duplicated: a state this module accepted but the database
    rejected would be a contract nothing could honour.
    """
    sql = (config.workspace_root() / "data_model" / "schema.sql").read_text(encoding="utf-8")
    match = _ENUM_BODY.search(sql)
    if not match:
        raise ConfigError(
            R.POLICY_PACK_MISSING,
            "cannot find the core.deal_status enum in data_model/schema.sql",
        )
    return frozenset(re.findall(r"'([A-Z_]+)'", match.group(1)))


# --- Consistency ------------------------------------------------------------

def assert_registry_consistent() -> list[str]:
    """Every way the registry can contradict the rest of the workspace."""
    violations: list[str] = []
    stages = stage_names()
    states = deal_states()
    seen: set[str] = set()

    for e in events():
        where = f"event {e.name}"

        if e.name in seen:
            violations.append(f"{where} is declared more than once")
        seen.add(e.name)

        if not _EVENT_NAME.match(e.name):
            violations.append(f"{where} is not PascalCase")

        if e.family not in FAMILIES:
            violations.append(f"{where} has unknown family {e.family!r}")

        if e.audit not in AUDIT_CLASSES:
            violations.append(f"{where} has unknown audit class {e.audit!r}")

        if e.emitted_by not in RESERVED_EMITTERS and e.emitted_by not in stages:
            violations.append(f"{where} is emitted by {e.emitted_by!r}, which is not a stage")

        for kind in e.producer_kinds:
            if kind not in PRODUCER_KINDS:
                violations.append(f"{where} allows unknown producer kind {kind!r}")
        if not e.producer_kinds:
            violations.append(f"{where} declares no producer kinds")

        for consumer in e.consumers:
            if consumer not in RESERVED_CONSUMERS and consumer not in stages:
                violations.append(f"{where} names consumer {consumer!r}, which is not a stage")

        for pii in e.pii_classes:
            if pii not in PII_CLASSES:
                violations.append(f"{where} declares unknown PII class {pii!r}")

        if not e.trigger.strip():
            violations.append(f"{where} has no trigger description")

        if not e.payload_required:
            violations.append(f"{where} declares no required payload fields")

        # An externally visible action must be safe to retry.
        if e.external_action and "idempotency_key" not in e.payload_required:
            violations.append(
                f"{where} is an external action but does not require an idempotency_key"
            )

        # Only a human can satisfy a gate. A service-emitted event cannot carry an approval.
        if e.approval_required and "HUMAN" not in e.producer_kinds:
            violations.append(
                f"{where} requires an approval but cannot be produced by a HUMAN"
            )

        # Every external action and every deal movement is audit-mandatory.
        if e.external_action and e.audit != "MANDATORY":
            violations.append(f"{where} is an external action but is not audit-MANDATORY")
        if e.moves_a_deal and e.audit != "MANDATORY":
            violations.append(f"{where} moves a deal but is not audit-MANDATORY")

        violations.extend(_transition_violations(e, states))

    return violations


def _transition_violations(e: Event, states: frozenset[str]) -> list[str]:
    transition = e.deal_transition
    if transition is None:
        return []
    problems: list[str] = []
    where = f"event {e.name}"

    target = transition.get("to")
    if target is None:
        problems.append(f"{where} declares a transition with no target state")
    elif target not in states and target not in RESERVED_TRANSITION_TOKENS:
        problems.append(f"{where} transitions to {target!r}, which is not a deal state")

    origins = transition.get("from")
    if origins is None:
        problems.append(f"{where} declares a transition with no origin states")
    else:
        for origin in origins:
            if origin not in states and origin not in RESERVED_TRANSITION_TOKENS:
                problems.append(f"{where} transitions from {origin!r}, which is not a deal state")
    return problems


def clear_cache() -> None:
    """Drop cached registry state. Used by tests."""
    registry.cache_clear()
    events.cache_clear()
    stage_names.cache_clear()
    deal_states.cache_clear()
