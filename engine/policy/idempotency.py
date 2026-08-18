"""Deterministic idempotency keys and the reserve-before-call protocol.

`orchestration/idempotency.md` specifies the key formula and the ordering rule
that makes it work. This module implements both.

The formula:

    key = sha256(organization_id : action_kind : scope_id : content_hash : attempt_scope)

`content_hash` is what makes a key correct rather than merely unique. Retrying the
same body reproduces the key and cannot double-send; changing the body produces a
different key, which correctly requires a fresh approval.

The ordering rule is the other half, and it is the half that is easy to get wrong:
**reserve the key, then call the provider.** A crash between the two is recoverable
because the reservation survives it. Calling first and recording afterwards
produces exactly the duplicate this exists to prevent.

The third outcome is the one that matters most. A reservation that already exists
but carries no result means a previous attempt died mid-flight, and its outcome is
*unknown* — never failed. The caller must reconcile with the provider by
identifier before creating anything.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping, Protocol

from .. import config
from ..errors import PolicyViolation, R

# The action kinds in orchestration/idempotency.md. A key for anything else is a
# defect: an external action nobody wrote down cannot be reconciled after a crash.
ACTION_KINDS = frozenset({
    "SOURCE_RUN",
    "OUTREACH_SEND",
    "ESIGN_ENVELOPE",
    "TITLE_ORDER",
    "ENRICHMENT_QUERY",
    "DEPOSIT_INSTRUCTION",
})

RESERVED = "RESERVED"
ALREADY_DONE = "ALREADY_DONE"
NEEDS_RECONCILIATION = "NEEDS_RECONCILIATION"


def _now() -> datetime:
    return datetime.now(timezone.utc)


# --- Key construction -------------------------------------------------------

def build_key(
    *,
    organization_id: str,
    action_kind: str,
    scope_id: str,
    content_hash: str,
    attempt_scope: str = "",
) -> str:
    """The canonical key. Every action kind below is a named wrapper around this."""
    if action_kind not in ACTION_KINDS:
        raise PolicyViolation(
            R.IDEMPOTENCY_VIOLATION,
            f"{action_kind!r} is not a declared action kind",
            action_kind=action_kind,
        )
    if not organization_id or not scope_id or not content_hash:
        raise PolicyViolation(
            R.IDEMPOTENCY_VIOLATION,
            "an idempotency key needs an organization, a scope, and a content hash",
            action_kind=action_kind,
        )
    return config.sha256_of([
        organization_id, action_kind, scope_id, content_hash, attempt_scope,
    ])


def source_run_key(
    *,
    organization_id: str,
    market_id: str,
    task_id: str,
    purpose: str,
    actor_input: Mapping[str, Any],
    window: str,
    attempt_scope: str = "",
) -> str:
    """`window` is the cadence bucket.

    A daily sweep produces one key per day, so a retry inside the day reuses it
    and tomorrow's sweep correctly gets its own.
    """
    return build_key(
        organization_id=organization_id,
        action_kind="SOURCE_RUN",
        scope_id=f"{market_id}:{task_id}:{purpose}:{window}",
        content_hash=config.sha256_of(dict(actor_input)),
        attempt_scope=attempt_scope,
    )


def outreach_send_key(
    *,
    organization_id: str,
    entity_id: str,
    channel: str,
    draft_sha256: str,
    campaign_step: str = "1",
    attempt_scope: str = "",
) -> str:
    """Bound to the entity, not the endpoint.

    Three numbers belonging to one household are one entity, and the frequency cap
    binds there rather than per phone line.
    """
    return build_key(
        organization_id=organization_id,
        action_kind="OUTREACH_SEND",
        scope_id=f"{entity_id}:{channel.upper()}",
        content_hash=draft_sha256,
        attempt_scope=f"{campaign_step}:{attempt_scope}",
    )


def esign_envelope_key(
    *, organization_id: str, deal_id: str, document_sha256: str, attempt_scope: str = "",
) -> str:
    """A re-rendered document is a new envelope and needs its own approval."""
    return build_key(
        organization_id=organization_id,
        action_kind="ESIGN_ENVELOPE",
        scope_id=deal_id,
        content_hash=document_sha256,
        attempt_scope=attempt_scope,
    )


def title_order_key(
    *, organization_id: str, deal_id: str, contract_id: str,
    contract_sha256: str, attempt_scope: str = "",
) -> str:
    return build_key(
        organization_id=organization_id,
        action_kind="TITLE_ORDER",
        scope_id=f"{deal_id}:{contract_id}",
        content_hash=contract_sha256,
        attempt_scope=attempt_scope,
    )


def enrichment_query_key(
    *, organization_id: str, property_id: str, provider: str,
    field_set: tuple[str, ...], as_of_bucket: str, attempt_scope: str = "",
) -> str:
    """Prevents paying twice for the same lookup on a retry."""
    return build_key(
        organization_id=organization_id,
        action_kind="ENRICHMENT_QUERY",
        scope_id=f"{property_id}:{provider}:{as_of_bucket}",
        content_hash=config.sha256_of(sorted(field_set)),
        attempt_scope=attempt_scope,
    )


# --- Webhooks ---------------------------------------------------------------

def webhook_identity(provider: str, provider_event_id: str) -> str:
    """Inbound webhooks are idempotent on (provider, provider_event_id)."""
    if not provider or not provider_event_id:
        raise PolicyViolation(
            R.IDEMPOTENCY_VIOLATION,
            "a webhook without a provider event ID cannot be deduplicated",
        )
    return config.sha256_of([provider, provider_event_id])


def webhook_within_replay_window(
    sent_at: datetime, *, now: datetime | None = None, policy: Mapping[str, Any] | None = None,
) -> bool:
    """A webhook older than the configured window is discarded, not processed."""
    policy = policy if policy is not None else config.runtime_policy()
    window = int(config.optional(policy, "security.webhook_replay_window_seconds", 0))
    if window <= 0:
        # Absence is never permission: with no configured window, nothing replays.
        return False
    now = now or _now()
    age = (now - sent_at).total_seconds()
    return 0 <= age <= window


# --- The reserve-before-call protocol ---------------------------------------

@dataclass(frozen=True)
class Reservation:
    """The outcome of trying to claim a key.

    `RESERVED`               nothing has run; the caller may call the provider.
    `ALREADY_DONE`           a previous attempt finished; reuse `result_ref`.
    `NEEDS_RECONCILIATION`   a previous attempt started and never recorded a
                             result. Its outcome is unknown. Query the provider by
                             identifier before creating anything.
    """

    key: str
    action_kind: str
    outcome: str
    result_ref: str | None = None
    first_seen_at: str | None = None

    @property
    def may_call_provider(self) -> bool:
        return self.outcome == RESERVED

    @property
    def must_reconcile(self) -> bool:
        return self.outcome == NEEDS_RECONCILIATION

    def to_dict(self) -> dict[str, Any]:
        return {
            "idempotency_key": self.key,
            "action_kind": self.action_kind,
            "outcome": self.outcome,
            "result_ref": self.result_ref,
            "first_seen_at": self.first_seen_at,
        }


class IdempotencyLedger(Protocol):
    """The durable record. In production this is `core.idempotency_keys`.

    The primary-key constraint is the actual control; this interface only makes
    the ordering explicit so a caller cannot accidentally invert it.
    """

    def reserve(self, key: str, *, action_kind: str, organization_id: str) -> Reservation: ...

    def record_result(self, key: str, result_ref: str) -> None: ...


@dataclass
class InMemoryLedger:
    """Development and test implementation.

    Production replaces this with the table, whose unique constraint fails loudly
    before any provider is contacted. The semantics here match it exactly so a
    test that passes against this one is meaningful.
    """

    _entries: dict[str, dict[str, Any]] = field(default_factory=dict)

    def reserve(self, key: str, *, action_kind: str, organization_id: str) -> Reservation:
        existing = self._entries.get(key)
        if existing is None:
            self._entries[key] = {
                "action_kind": action_kind,
                "organization_id": organization_id,
                "first_seen_at": _now().isoformat(),
                "result_ref": None,
            }
            return Reservation(
                key=key, action_kind=action_kind, outcome=RESERVED,
                first_seen_at=self._entries[key]["first_seen_at"],
            )

        if existing["action_kind"] != action_kind:
            raise PolicyViolation(
                R.IDEMPOTENCY_VIOLATION,
                f"key already reserved for {existing['action_kind']}, not {action_kind}",
                idempotency_key=key,
            )

        outcome = ALREADY_DONE if existing["result_ref"] else NEEDS_RECONCILIATION
        return Reservation(
            key=key,
            action_kind=action_kind,
            outcome=outcome,
            result_ref=existing["result_ref"],
            first_seen_at=existing["first_seen_at"],
        )

    def record_result(self, key: str, result_ref: str) -> None:
        entry = self._entries.get(key)
        if entry is None:
            raise PolicyViolation(
                R.IDEMPOTENCY_VIOLATION,
                "recording a result for a key that was never reserved; "
                "the provider was called before the key was claimed",
                idempotency_key=key,
            )
        if entry["result_ref"] and entry["result_ref"] != result_ref:
            raise PolicyViolation(
                R.IDEMPOTENCY_VIOLATION,
                f"key already resolved to {entry['result_ref']}; refusing to rewrite it",
                idempotency_key=key,
            )
        entry["result_ref"] = result_ref

    def result_for(self, key: str) -> str | None:
        entry = self._entries.get(key)
        return entry["result_ref"] if entry else None


def deliberate_repeat(reason: str, approver: str) -> str:
    """An `attempt_scope` for a genuine second attempt.

    There is no force flag anywhere in this module. A repeat is a new action with a
    new scope, named by a human with a recorded reason — because the failure being
    prevented is precisely an automated system deciding to try again.
    """
    if not reason.strip() or not approver.strip():
        raise PolicyViolation(
            R.IDEMPOTENCY_VIOLATION,
            "a deliberate repeat requires both a reason and a named approver",
        )
    return config.sha256_of([approver, reason])[:16]
