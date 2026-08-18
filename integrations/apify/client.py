"""Controlled Apify runner for the Wholesaling OS Stage 01 adapter.

Apify has no idempotency header, so a timed-out start request has an *unknown*
outcome, not a failed one. Retrying it blindly starts a second paid run against
the same input. The protocol here — reserve the key, reconcile before creating,
record the run ID against the key — is what makes a retry safe, and it is the only
reason this module is more than a thin wrapper around `apify_client`.

Still scaffold in one respect: `InMemoryLedger` does not survive a process
restart. Production swaps in the `core.idempotency_keys` table, whose primary-key
constraint is the real control. The call sequence does not change.

Nothing here decides whether a source may run. `engine.policy.source_gate` does
that, and `start_approved_run` refuses to proceed without its approval.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from typing import Any, Callable, Iterable, Mapping

from engine.policy import idempotency

TERMINAL_STATUSES = frozenset({"SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"})

# A run in one of these states already exists and must be adopted, never recreated.
LIVE_STATUSES = frozenset({"READY", "RUNNING"})


class ApifyPolicyError(RuntimeError):
    """Raised when a run violates local source, market, or runtime policy."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class ApprovedRun:
    """One run that the source gate has already authorized.

    Construct this from a gate decision, never from operator arguments directly.
    `organization_id` and `window` exist so the idempotency key can be built; a run
    spec that cannot produce a key cannot be started.
    """

    actor_id: str
    market_id: str
    purpose: str
    actor_input: Mapping[str, Any]
    max_items: int
    max_total_charge_usd: float
    timeout_seconds: int
    organization_id: str
    window: str
    build: str | None = None
    task_id: str | None = None
    attempt_scope: str = ""

    def input_hash(self) -> str:
        payload = json.dumps(self.actor_input, sort_keys=True, separators=(",", ":")).encode()
        return sha256(payload).hexdigest()

    def idempotency_key(self) -> str:
        return idempotency.source_run_key(
            organization_id=self.organization_id,
            market_id=self.market_id,
            task_id=self.task_id or self.actor_id,
            purpose=self.purpose,
            actor_input=self.actor_input,
            window=self.window,
            attempt_scope=self.attempt_scope,
        )

    def validate(self) -> None:
        """Caps are mandatory. An uncapped run is an unbounded charge."""
        if self.max_items <= 0 or self.max_total_charge_usd <= 0:
            raise ApifyPolicyError("positive item and charge caps are mandatory")
        if self.timeout_seconds <= 0:
            raise ApifyPolicyError("a run timeout is mandatory")
        if not self.organization_id or not self.window:
            raise ApifyPolicyError(
                "organization_id and window are required to build an idempotency key"
            )


def _token() -> str:
    token = os.getenv("APIFY_TOKEN", "").strip()
    if not token:
        raise ApifyPolicyError("APIFY_TOKEN is missing")
    return token


def _client() -> Any:
    """The provider SDK, imported at call time.

    Kept lazy so the reserve-reconcile-record protocol can be exercised without the
    SDK installed. The part worth testing is the ordering, not the HTTP client.
    """
    try:
        from apify_client import ApifyClient
    except ImportError as exc:  # pragma: no cover - environment-dependent
        raise ApifyPolicyError(
            "apify-client is not installed; see integrations/apify/requirements.txt"
        ) from exc
    return ApifyClient(_token())


# --- Starting a run ---------------------------------------------------------

@dataclass(frozen=True)
class RunHandle:
    """What a start attempt produced, and how it got there."""

    run_id: str
    idempotency_key: str
    status: str
    disposition: str  # CREATED | ADOPTED_EXISTING | REUSED_COMPLETED
    dataset_id: str | None = None
    started_at: str = field(default_factory=_utc_now)

    @property
    def created_a_new_run(self) -> bool:
        return self.disposition == "CREATED"


def start_approved_run(
    spec: ApprovedRun,
    *,
    ledger: idempotency.IdempotencyLedger,
    gate_approved: bool,
    start: Callable[[ApprovedRun], dict[str, Any]] | None = None,
    fetch_run: Callable[[str], dict[str, Any] | None] | None = None,
) -> RunHandle:
    """Start a run at most once per idempotency key.

    `start` and `fetch_run` are injectable so the protocol can be tested without a
    provider. Their defaults are the real Apify calls.

    The gate decision is passed in rather than computed here: this module executes
    runs, it does not authorize them, and conflating the two is how an execution
    path grows its own quiet permission logic.
    """
    if not gate_approved:
        raise ApifyPolicyError(
            "source gate did not approve this run; see engine.policy.source_gate"
        )
    spec.validate()

    start = start or _start_via_provider
    fetch_run = fetch_run or _fetch_run

    key = spec.idempotency_key()
    reservation = ledger.reserve(
        key, action_kind="SOURCE_RUN", organization_id=spec.organization_id
    )

    if reservation.outcome == idempotency.ALREADY_DONE:
        # A run for this exact input already happened. Adopt it; do not pay again.
        existing = fetch_run(reservation.result_ref or "")
        if existing is None:
            raise ApifyPolicyError(
                f"ledger records run {reservation.result_ref} for this key "
                "but the provider does not know it; reconcile manually"
            )
        return RunHandle(
            run_id=existing["id"],
            idempotency_key=key,
            status=existing.get("status", "UNKNOWN"),
            disposition="REUSED_COMPLETED",
            dataset_id=existing.get("defaultDatasetId"),
        )

    if reservation.outcome == idempotency.NEEDS_RECONCILIATION:
        # A previous attempt claimed the key and never recorded a run ID. Its
        # outcome is unknown. Creating now is the duplicate this guards against.
        raise ApifyPolicyError(
            f"idempotency key {key[:16]}... was reserved but never resolved. "
            "A prior attempt may have started a run. Reconcile against the Apify "
            "run list for this Actor and input hash before retrying; if no run "
            "exists, record the reconciliation and retry with a deliberate "
            "attempt_scope."
        )

    run = start(spec)
    run_id = run["id"]
    # Record immediately: a crash after this point is recoverable, a crash before
    # it leaves the key unresolved and forces the reconciliation branch above.
    ledger.record_result(key, run_id)
    return RunHandle(
        run_id=run_id,
        idempotency_key=key,
        status=run.get("status", "READY"),
        disposition="CREATED",
        dataset_id=run.get("defaultDatasetId"),
    )


def _start_via_provider(spec: ApprovedRun) -> dict[str, Any]:
    options: dict[str, Any] = {
        "max_items": spec.max_items,
        "max_total_charge_usd": spec.max_total_charge_usd,
        "timeout_secs": spec.timeout_seconds,
    }
    if spec.build:
        options["build"] = spec.build
    client = _client()
    if spec.task_id:
        return client.task(spec.task_id).start(task_input=dict(spec.actor_input), **options)
    return client.actor(spec.actor_id).start(run_input=dict(spec.actor_input), **options)


def _fetch_run(run_id: str) -> dict[str, Any] | None:
    if not run_id:
        return None
    return _client().run(run_id).get()


def reconcile_orphaned_key(
    key: str,
    *,
    ledger: idempotency.IdempotencyLedger,
    observed_run_id: str | None,
    resolved_by: str,
) -> str:
    """Close out a key whose first attempt died mid-flight.

    A human names themselves because this resolves an unknown into a fact. If a run
    was found, the key adopts it. If not, the caller still needs a deliberate
    `attempt_scope` to retry — this function does not grant permission to re-run.
    """
    if not resolved_by.strip():
        raise ApifyPolicyError("reconciliation must record who resolved it")
    if observed_run_id:
        ledger.record_result(key, observed_run_id)
        return observed_run_id
    ledger.record_result(key, f"NO_RUN_FOUND:{resolved_by}")
    return ""


# --- Waiting and retrieval --------------------------------------------------

def wait_for_run(run_id: str, wait_secs: int = 30) -> dict[str, Any]:
    """Poll one run. Call repeatedly from a durable workflow until terminal."""
    client = _client()
    run = client.run(run_id).wait_for_finish(wait_secs=wait_secs)
    return run or client.run(run_id).get()


def is_terminal(run: Mapping[str, Any]) -> bool:
    return run.get("status") in TERMINAL_STATUSES


def iter_dataset_items(dataset_id: str) -> Iterable[dict[str, Any]]:
    """Yield all dataset items using the official client's pagination.

    `clean=False` on purpose: the raw item is what gets hashed and archived, and a
    provider-side cleaning step would make the snapshot unverifiable.
    """
    yield from _client().dataset(dataset_id).iterate_items(clean=False)


def snapshot_dataset_jsonl(dataset_id: str, destination: str) -> tuple[int, str]:
    """Write a deterministic JSONL snapshot and return item count and SHA-256.

    Local filesystem is for development only. Production streams to private object
    storage and verifies the uploaded object's hash before marking the run durable
    — `source_runs.complete_requires_verified_snapshot` refuses the transition
    otherwise.
    """
    digest = sha256()
    count = 0
    with open(destination, "wb") as handle:
        for item in iter_dataset_items(dataset_id):
            line = json.dumps(
                item, sort_keys=True, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8") + b"\n"
            handle.write(line)
            digest.update(line)
            count += 1
    return count, digest.hexdigest()


def verify_snapshot(path: str, expected_sha256: str) -> bool:
    """Re-read a snapshot and confirm it still hashes to what was recorded."""
    digest = sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest() == expected_sha256
