# Idempotency

Every externally visible action carries a deterministic idempotency key. A retry after a timeout, a duplicate webhook, a workflow replay, or an operator double-click resolves to the same key and cannot produce a second effect.

## Key construction

```
idempotency_key = sha256(
    organization_id ':' action_kind ':' scope_id ':' content_hash ':' attempt_scope )
```

| Component | Meaning |
|---|---|
| `action_kind` | `SOURCE_RUN`, `OUTREACH_SEND`, `ESIGN_ENVELOPE`, `TITLE_ORDER`, `ENRICHMENT_QUERY`, `DEPOSIT_INSTRUCTION` |
| `scope_id` | The thing acted on: task + market for a run, contact + channel for a send, deal for a title order |
| `content_hash` | Hash of what is actually being sent or submitted — the approved draft, the exact Actor input, the document |
| `attempt_scope` | A deliberate re-attempt token. Absent for the first attempt; a human must set it to permit a genuine repeat. |

Including `content_hash` is what makes the key correct rather than merely unique. Changing a message body produces a new key, which correctly requires a fresh approval. Retrying the same body produces the same key, which correctly cannot double-send.

## Per-action keys

**Source run** — `SOURCE_RUN : market_id + task_id + purpose : sha256(actor_input) : window`. `window` is the cadence bucket, so a daily sweep produces one key per day and a retry inside the day reuses it. Before creating a run, reconcile the existing Apify run by ID: a synchronous timeout does not mean the run stopped.

**Outreach send** — `OUTREACH_SEND : entity_id + channel : draft_sha256 : campaign_step`. Note `entity_id`, not the endpoint. Three numbers belonging to one household are one entity, and the frequency cap binds there.

**E-sign envelope** — `ESIGN_ENVELOPE : deal_id : document_sha256`. A re-rendered document is a new envelope and needs a new approval.

**Title order** — `TITLE_ORDER : deal_id + contract_id : contract_sha256`.

**Enrichment query** — `ENRICHMENT_QUERY : property_id + provider + field_set : as_of_bucket`. Prevents paying twice for the same lookup on a retry.

## Storage

`core.idempotency_keys` has the key as its primary key. Insert before the external call, in the same transaction that records intent. A duplicate insert fails on the unique constraint — loudly, before any provider is contacted.

```
BEGIN
  INSERT INTO idempotency_keys (key, action_kind, ...)   -- fails on duplicate
  INSERT INTO <action table> (idempotency_key, ...)
COMMIT
→ call the provider
→ record the provider identifier against the key
```

Never call the provider first and record afterwards. A crash between the two produces exactly the duplicate this exists to prevent.

## Handling a duplicate

A duplicate is not an error to surface. Return the recorded result of the first attempt. The caller cannot distinguish "sent now" from "sent a moment ago," which is the point.

## Provider-side reconciliation

Providers that support an idempotency header receive the same key. For those that do not — Apify among them — reconcile by identifier before creating anything:

1. Look up the recorded provider run or message ID for the key.
2. If present, fetch its current state and use it.
3. Only if absent, create.

A timed-out HTTP request has an unknown outcome, never a failed one.

## Webhooks

Inbound provider webhooks are idempotent on `(provider, provider_event_id)`. Verify the signature or shared secret, enforce the replay window from `_config/apify/runtime_policy.yaml:security.webhook_replay_window_seconds`, and discard duplicates silently. A webhook arriving twice must not advance a workflow twice.

## Workflow replay

Durable workflow replay re-executes activity code. Every activity that touches the outside world is keyed, so replay is safe. Activities that are not keyed must be genuinely pure. `Date.now()`-style non-determinism inside an activity breaks both replay and key stability.

## Deliberate repeats

A genuine second contact, a second sweep, or a re-order is a new action with a new `attempt_scope`, set by a human with a recorded reason. There is no "force" flag that bypasses the check, because the failure mode being prevented is precisely an automated system deciding to try again.

## Implementation

`engine/policy/idempotency.py` owns the key formula for every action kind and the
`IdempotencyLedger` protocol. `InMemoryLedger` is the development implementation;
production swaps in `core.idempotency_keys`, whose primary key is the real control.
The call sequence is identical, which is what makes a test against the in-memory
ledger meaningful.

`reserve()` returns one of three outcomes, and the third is the one that matters:

| Outcome | Meaning | What the caller does |
|---|---|---|
| `RESERVED` | Nothing has run | Call the provider, then record the result |
| `ALREADY_DONE` | A previous attempt finished | Reuse `result_ref`; do not call |
| `NEEDS_RECONCILIATION` | A previous attempt started and never recorded | Query the provider by identifier before creating anything |

`integrations/apify/client.py:start_approved_run` implements the sequence against
Apify, which has no idempotency header and therefore needs the reconciliation
branch to be real rather than aspirational.

## Testing

`tests/test_idempotency.py` asserts, per action kind: the same input twice produces
one effect; a changed content hash produces a new key; key construction does not
depend on dict ordering; a duplicate webhook resolves to one identity; a stale
webhook is discarded; a timeout followed by a retry refuses to create a duplicate
and demands reconciliation instead; and a deliberate repeat with a named approver
is the only way to run the same input twice.
