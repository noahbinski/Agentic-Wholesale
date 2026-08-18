# Canonical Data Model

PostgreSQL is the canonical home for operational state. This folder holds the DDL, the row-level security policies, and the notes explaining why the schema is shaped the way it is.

| File | Contents |
|---|---|
| `schema.sql` | Full DDL: tables, enums, constraints, indexes, triggers |
| `rls_policies.sql` | Row-level security, roles, and grants |
| `retention.sql` | Retention columns, deletion jobs, suppression preservation |
| `notes.md` | Design decisions and the invariants the schema enforces |

## Boundaries

**PostgreSQL holds** structured, queryable, permissioned entities: markets, sources, runs, properties, owners, contacts, consents, deals, underwriting, buyers, offers, contracts, transactions, tasks, and audit metadata.

**PostgreSQL does not hold** raw Actor datasets, documents, media, recordings, wire or bank details, or secrets. Those live in private object storage or the secret manager, referenced here by URI and hash.

**Git holds** policies, prompts, calculation rules, schemas, templates, and stage contracts. The database references their versions; it never stores their content.

See `../shared/CANONICAL_SOURCES.md`.

## Invariants the schema enforces

These are constraints in the DDL, not conventions:

1. **Source-specific values survive.** `source_assertions` is a separate table from `properties`. Entity resolution never overwrites a source's status, price, timestamp, URL, or identifier.
2. **Sold records are candidates.** `sold_candidates.verification_state` defaults to `CANDIDATE_ONLY`, and comp inclusion as verified sale evidence requires corroboration rows.
3. **Owner identity and contact candidate are separate tables.** A contact candidate carries `right_party_confidence` and is never implicitly the owner.
4. **Suppression outlives contact data.** `suppressions` holds hashed identifiers and has no foreign key that would cascade-delete it.
5. **Eligibility expires.** `contact_eligibility_decisions.expires_at` is `NOT NULL`, and the send path checks it at dispatch.
6. **Approvals bind to hashes.** `approvals.artifact_sha256` is `NOT NULL`; a changed artifact does not match.
7. **External actions are idempotent.** `idempotency_keys` has a unique constraint; a duplicate insert fails rather than double-sending.
8. **Audit is append-only.** No `UPDATE` or `DELETE` grant on `audit_events` for any application role, and a hash chain makes a gap detectable.
9. **State transitions are constrained.** A trigger validates every `deals.status` change against the allowed transitions in `../shared/taxonomies/deal_state_machine.md`.
10. **Every tenant-scoped table has RLS.** The application is not the only gate.

## Migrations

Forward-only, versioned, reviewed. A migration that changes the meaning of an existing column is a new column plus a backfill plus a deprecation — never an in-place reinterpretation, because historical artifacts reference the old meaning.

Never rewrite promoted records to fix an adapter bug. Backfill is a separate versioned migration with its own audit event, and the original values remain reachable.

## PostGIS

Enabled for parcel geometry, submarket boundaries, comp radius search, and footprint containment. Footprint checks run against approved boundaries, not against a bounding box.
