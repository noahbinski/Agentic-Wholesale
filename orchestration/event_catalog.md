# Event Catalog

Canonical registry: `orchestration/events.yaml`. Every event, its emitter,
trigger, payload contract, consumers, and audit class live there. This file
explains the rules that registry encodes; it does not restate the list.

Envelope: `shared/schemas/event_envelope.schema.json`. `event_type` accepts only
a name from the registry.

`engine/policy/events.py` loads the registry and validates it against the rest of
the workspace. `python -m engine.cli doctor` runs those checks.

## What an event is

A record that something already happened. Past tense, PascalCase, immutable once
written. An event is not a command, not a request, and not a place to put a
decision that has not been made yet.

Deal state is reconstructable from the ledger alone. That is the constraint
everything else follows from: if replaying every event does not reproduce the
current state of a deal, the ledger is incomplete and the audit trail is
decorative.

## Delivery and ordering

**At-least-once.** Every consumer must be idempotent on `event_id`. A duplicate
delivery must be a no-op, not a second effect.

**Ordered within a `correlation_id`, unordered across them.** Nothing may depend
on the relative order of two events from different operations. A consumer that
needs a happens-before relationship must read it from `causation_id`, which names
the event that directly caused this one.

**`event_id` is stable across retries** of the same logical event. Retrying a
failed emit produces the same ID, not a new one.

## Idempotency and external actions

`external_action: true` marks an event that records a real-world effect — money
spent, a third party contacted, a document delivered. The envelope schema then
requires `idempotency_key`, and the registry check requires that key to be in the
event's declared payload.

The key includes whatever must not change between the approval and the act: for a
source run, the Actor input hash; for an outreach send, the approved draft hash.
An edited draft produces a different key, which is the point — it is a different
send, and it needs its own approval. See `idempotency.md`.

The system has no send, sign, wire, or payment capability at all
(`tool_allowlist.yaml:never_granted`). Events like `OutreachSent` and
`OfferDelivered` record acts a human performed, and they carry idempotency keys so
that recording the act twice does not look like doing it twice.

## Audit classes

**`MANDATORY`** may never be sampled, dropped, summarized, or aggregated away. The
registry check enforces that every external action and every deal-state movement
is mandatory, so this cannot be relaxed one event at a time.

**`STANDARD`** may be sampled under retention policy once its operational value
has passed.

The audit ledger itself is append-only, enforced by a database trigger rather than
by convention (`data_model/schema.sql`, `audit.reject_mutation`).

## Payload rules

No secrets. No wire or account details. No raw contact endpoints. No full document
bodies. A payload that grows past the inline limit moves to object storage and is
referenced by `payload_uri` with `payload_sha256`, so the event stays small and
the content stays verifiable.

`pii_classes_present` drives retention of the event record itself, separately from
the records it describes.

## Versions travel with decisions

The `versions` block carries everything a decision depended on: policy versions,
source registry version, adapter version, calculation version, model and prompt
versions, schema fingerprint, template versions. An event that records a decision
without them cannot be re-derived, which makes it an assertion rather than
evidence.

## Stops are events

`StageBlocked` is as complete as `StageCompleted`, and both are mandatory. A
refusal carries its primary reason code, contributing codes, and the specific
missing evidence. `SourceRunDenied` is recorded as fully as a run that executed.

A system that logs only its successes cannot explain its behaviour, and the
refusals are the behaviour worth explaining.

## Approvals

`ApprovalRequested` → `ApprovalGranted` | `ApprovalDenied` | `ApprovalExpired`.

Every approval binds to an exact artifact hash and expires. The registry check
enforces that any event marked `approval_required` can be produced by a `HUMAN` —
a service cannot satisfy a gate it is able to raise. See `approvals.md`.

## Adding an event

1. Add it to `orchestration/events.yaml` with every required field.
2. Run `python -m engine.cli doctor`. The check verifies the emitter is a real
   stage, the consumers exist, the transition states are in the database enum,
   and the audit class matches what the event does.
3. If it moves a deal, confirm the transition is legal in
   `shared/taxonomies/deal_state_machine.md`.
4. Add a test if the event carries a rule the registry cannot express.

Renaming an event is a breaking change to the ledger. Add the new name, migrate
consumers, and retire the old one — never rewrite history.
