# Data Model — Design Notes

Why the schema is shaped the way it is. Each decision here exists because the alternative causes a specific, known failure.

## Source assertions are a separate table

`core.source_assertions` holds one row per contributing source per property. `core.properties` holds the resolved identity and physical facts.

If source status and price lived on `properties`, the second source to arrive would overwrite the first, and the system would lose the ability to say "Redfin shows pending as of Tuesday, Homes.com shows active as of Wednesday." That disagreement is a signal, not noise, and it is the thing that catches a stale portal record before it becomes a comp.

The canonical listing view is computed by precedence at read time. It is a view over the assertions, never a replacement for them.

## Sold records default to CANDIDATE_ONLY

`core.sold_candidates.verification_state` defaults to `CANDIDATE_ONLY`, and `corroborated_requires_independent_source` prevents marking a record corroborated without naming the corroborating sources.

A portal's sold price and date are what the portal displays, from a pipeline nobody here can audit. Preliminary underwriting may use them with reduced confidence. A binding offer may not.

## Owner identity and contact candidate are separate tables

`pii.owners` is who the records say owns the property. `pii.contact_candidates` is a hypothesis about how to reach someone, carrying `right_party_confidence`.

Merging them means a wrong phone number becomes "the owner's phone number," and the system calls a stranger about their neighbor's house. The separation forces the confidence to stay visible.

## Suppression is structurally durable

`core.suppressions` stores `entity_id` and `endpoint_hash`, has no foreign key to contact data, has `never_delete` defaulting true, has no `DELETE` grant for any application role, and is excluded from every retention selection view. `pii.minimize_contact()` copies the hash into the suppression row before removing the contact.

The result: deleting someone's contact data does not un-suppress them. This is the single most common way an opt-out gets violated, and it is closed at the schema level rather than in application logic.

## Eligibility expires by construction

`contact_eligibility_decisions.expires_at` is `NOT NULL` with a `CHECK` that it follows evaluation. There is no way to write a permanent eligibility decision.

A decision made Tuesday is not evidence about Thursday. DNC state, consent, ownership, and policy all move.

## Approvals bind to hashes

`approvals.artifact_sha256` is `NOT NULL`. `offers.executable_offer_needs_approval` requires an approval on any non-draft offer. An edited artifact produces a different hash and no longer matches its approval.

This is what makes "the principal approved this exact document" provable rather than asserted.

## Constraints that encode policy

Where a policy is expressible as a constraint, it is one. A constraint cannot be forgotten in a code path.

| Constraint | Prevents |
|---|---|
| `tier_d_never_active` | A blocked source being enabled |
| `unresolved_actor_cannot_be_enabled` | Running an Actor whose identity is unknown |
| `complete_requires_verified_snapshot` | Marking a run complete before the raw snapshot is durable |
| `only_component_scope_can_be_binding` | Any estimate kind other than a component scope supporting a binding offer |
| `screening_band_backs_no_offer` | A triage band supporting an offer of any kind, binding or cancellable |
| `binding_eligibility_implies_initial` | An estimate good enough to bind but recorded as too weak to open with |
| `sqft_initial_offer_records_its_window` | A per-square-foot offer stored without the inspection window that makes it safe |
| `score_only_when_gates_pass` | A score existing for a deal that failed a hard gate |
| `dry_cell_blocks_sourcing` | Sourcing into a cell with no verified buyers |
| `ownership_claim_requires_title` | Marketing as owner without having taken title |
| `offer_within_envelope` | An offer above the approved maximum |
| `locked_closing_cannot_be_funded` | Funding through a wire lock |
| `signature_required_means_acknowledged` | Recording delivery of an unsigned disclosure that needs a signature |
| `no_recording_without_permission` | A recording existing without consent |
| `separation_of_duties_on_activation` | One person activating a market alone |
| `deal_scoped_grants_must_expire` | Permanent contractor access |
| `certified_pack_has_no_blockers` | Certifying a pack with open blocking issues |
| `proposal_requires_evidence` | A change proposal with no evidence behind it |
| `corroborated_requires_independent_source` | Marking a sold record corroborated with nothing behind it |

## State transitions are enforced by trigger

`core.allowed_transitions` is data; `core.validate_deal_transition()` enforces it. Three special behaviors:

1. **`DO_NOT_CONTACT` is absorbing.** The trigger raises on any exit. Leaving it requires a privileged operation outside the normal deal path, matching the rule that only a new verified affirmative request can re-open contact.
2. **Holds are enterable from anywhere** and leave only to the preserved prior state. `preserve_status_before_hold()` captures it on entry, so a hold does not restart the deal or let it skip forward.
3. **Forward skipping is impossible.** There is no row from `SCREENED` to `OFFERED`, and no configuration that creates one.

The model cannot write state at all — it has no grant — but the trigger means even a bug in application code cannot produce an illegal transition.

## Audit is append-only in the database

`audit.audit_events` has `BEFORE UPDATE` and `BEFORE DELETE` triggers that raise unconditionally, plus revoked grants. The hash chain (`previous_record_sha256` → `record_sha256`) and the unique `(organization_id, sequence)` make a gap or a rewrite detectable.

A tamper-evident log that the application can rewrite is not evidence.

## Idempotency is a table, not a convention

`core.idempotency_keys` has a primary key on the key itself, and `source_runs` and `outreach_plans` reference it. A duplicate insert fails loudly rather than double-sending an email or starting a second Actor run.

The key includes the approved draft hash, so a changed message correctly produces a new key and correctly requires a fresh approval.

## RLS fails closed

Every policy compares against `core.current_org()`, which reads a session setting. A connection that forgets to set it gets `NULL`, which matches nothing. `FORCE ROW LEVEL SECURITY` applies the policies to the table owner too, so a misconfigured superuser connection does not bypass them.

`wos_app` has no grant on the `pii` schema at all. Reading contact data requires the separate `wos_pii` role.

## Two schemas for a reason

`core` and `pii` are separate so they can have separate encryption keys, separate grants, separate backup handling, and separate access logging. Contact data is the highest-consequence thing here, and separating it makes "who read what" answerable.

## Migrations

Forward-only and versioned. Changing the meaning of an existing column is prohibited: add a new column, backfill, deprecate. Historical artifacts reference the old meaning, and reinterpreting a column silently rewrites the past.

Never rewrite promoted records to fix an adapter bug. A backfill is its own versioned migration with its own audit event, and the original values stay reachable.
