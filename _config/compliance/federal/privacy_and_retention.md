# Privacy, Data Minimization, and Retention Baseline — Requires Counsel Review

Conservative baseline. State privacy statutes, source contracts, and the activated market pack add requirements and may shorten every period below.

## Collect the minimum

Collect only what a named, current purpose requires. Purposes are declared per source in `../../data_sources/registry.yaml`. A field with no declared purpose is dropped at the adapter, before canonical storage — not stored "in case it is useful later."

Categories excluded from the MVP entirely: consumer credit data, employment data, health data, precise device or location telemetry, biometric data, browsing history, social-media profiles, household-relationship graphs, and any vendor "vulnerability", "life event", or "distress propensity" score whose feature list is undisclosed.

## Source rights bound the use, not just the collection

A record's presence in the system never establishes permission to contact from it, display it, redistribute it, or retain it indefinitely. Each source record carries its `rights_profile_id` and `permitted_use_decision`, and every downstream use is checked against them. `contact_outreach_use_allowed` is `false` for every conditional-tier seed source.

Photographs and creative descriptions from conditional-tier sources are dropped before canonical storage and can never reach disposition materials.

## Separation and access

- Contact and identity data live in separate tables with their own encryption keys and their own access grants.
- Field-level access to contact data is logged with actor, purpose, and timestamp.
- Row-level security scopes access by organization, market, and deal.
- Production contact data does not enter developer environments or model context by default. Where a model must reason over a message, it receives the minimum necessary and never receives secrets, full contact tables, or bulk exports.

See `../../security/access_control.md` and `../../security/pii_retention.md`.

## Retention schedule

Platform defaults. The shortest applicable period across source contract, state law, and market pack always wins.

| Data | Default retention | Note |
|---|---|---|
| Raw conditional-tier (Tier C) datasets | Per `registry.yaml:raw_retention_days` (14–30 days) | Evidence chain preserved by hash and manifest after deletion |
| Raw government / open (Tier B) records | Per source terms | |
| Canonical property and parcel facts | Retain while the market is active, then archive | Non-personal |
| Owner identity and contact data | Shortest of source terms, state law, or 24 months from last legitimate business use | |
| Unconverted lead contact data | 12 months from last contact attempt, then minimize | |
| Consent and eligibility decisions | 5 years, or longer where law requires | Proof of lawful contact |
| Suppression and opt-out records | Indefinite, minimized to hashed identifiers | Must outlive the contact data it suppresses |
| Conversation logs and recordings | Per market pack; recordings only where consent permits | |
| Executed contracts, disclosures, settlement records | Per state law and counsel direction; immutable versions | |
| Audit and provenance events | Retain for the life of the audit obligation | Append-only |

## Deletion mechanics

Deletion is a scheduled, audited, verified operation:

1. Compute the deletion set from the retention rule and the record's source, purpose, and last-use timestamp.
2. Delete or irreversibly minimize the payload in primary storage, backups, search indexes, caches, and analytics copies.
3. Propagate deletion to every vendor that received the data, and record their confirmation.
4. Preserve the evidence chain — object hash, manifest, and provenance pointers — so prior decisions remain auditable without retaining the personal data itself.
5. Preserve suppression records.
6. Write an audit event with the rule, the count, and the verification.

Deletion failures are incidents, not warnings.

## Data-subject requests

Route every access, correction, deletion, opt-out, or "do not sell/share" request to the compliance owner. Verify identity before acting. Respond within the applicable statutory period. Apply suppression immediately on any stop-contact element, before the rest of the request is processed. Record the request, verification, actions taken, vendor propagation, and response. See `../../../shared/runbooks/data_subject_request.md`.

## Vendors

Every vendor receiving personal data needs a written agreement covering permitted purposes, prohibitions on secondary use and resale, security obligations, subprocessors, breach notification, deletion propagation, and audit rights. Vendor compliance labels — "TCPA-safe", "compliant list", "verified contacts" — are evidence fields, never legal conclusions.

## Model and prompt boundary

Personal data enters model context only when the stage contract requires it, minimized to the specific task. Secrets, tokens, bank details, and full contact tables never enter model context. Model call records log which categories were included so that a later deletion obligation can be assessed.
