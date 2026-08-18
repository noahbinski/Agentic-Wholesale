# PII Handling and Retention — Implementation

Policy lives in `../compliance/federal/privacy_and_retention.md` and the jurisdiction overlay. This file is how it is implemented.

## Classification

Every field carries a class. The class drives storage, access, logging, model exposure, and retention.

| Class | Examples | Storage | Model context |
|---|---|---|---|
| `PUBLIC_PROPERTY` | Address, parcel, beds, baths, sqft, year built, listing status | Standard tables | Permitted |
| `PUBLIC_RECORD_PERSON` | Recorded owner name, recorded instruments | Standard tables, access-logged | Permitted, minimized |
| `CONTACT_PII` | Phone, email, mailing address, contact name | Separate schema, separate key, field-access logged | Only when the stage contract requires it |
| `SENSITIVE_CONTEXT` | Probate, foreclosure, bankruptcy, divorce, health mention in a conversation | Separate schema, restricted grants | Only the specific extract needed, never the raw record |
| `FINANCIAL` | Bank details, wire instructions, account numbers | Never stored by the platform; closing agent holds them | **Never** |
| `SECRET` | Tokens, keys, credentials | Secret manager only | **Never** |
| `RESTRICTED_MEDIA` | Portal photos, creative descriptions from Tier C sources | Dropped at the adapter | **Never** |

`FINANCIAL`, `SECRET`, and `RESTRICTED_MEDIA` reaching canonical storage or model context is a security incident, not a bug.

## Minimization at the boundary

Dropping happens in the adapter, before canonical storage — not in a later cleanup job. `_config/data_sources/registry.yaml:dropped_fields_default` and `allowed_fields` govern per source. A field with no declared purpose is dropped.

Owner **identity** and contact **candidate** are separate records. Identity comes from ownership evidence; a contact candidate is an unverified hypothesis with a right-party confidence score. Merging them prematurely is how the wrong person gets called.

## Retention implementation

1. Every record carries `source_id`, `purpose`, `rights_profile_id`, `created_at`, `last_legitimate_use_at`, and a computed `retention_delete_at`.
2. `retention_delete_at` is the **minimum** across the source contract, the federal baseline, the jurisdiction overlay, and any narrower market-pack rule.
3. A nightly job selects the due set, deletes or irreversibly minimizes it in primary storage, backups, search indexes, caches, and analytics copies, then propagates to vendors and records their confirmation.
4. The evidence chain survives: object hash, run manifest, and provenance pointers remain so past decisions stay auditable without retaining the personal data.
5. Suppression records survive, minimized to hashed identifiers.
6. An audit event records the rule, the count, and the verification.

A deletion that cannot be verified is an incident and blocks the job from reporting success.

## Legal hold

An active dispute, regulator inquiry, or litigation hold overrides the schedule for the records in scope. Holds are explicit, scoped, dated, owner-attributed, and released deliberately. A hold never widens beyond its scope, and it never becomes a reason to retain everything indefinitely.

## Model exposure

- The stage contract declares which classes it may receive.
- Content is minimized to the specific task: one message, one extract, one field set — never a table dump.
- Model call records log which classes were included, so a later deletion obligation can be assessed and honored.
- Prompts and completions containing `CONTACT_PII` inherit the record's retention date.
- Vendor model providers are inventoried under the same vendor rules as any other processor, with a written agreement covering purpose limitation, no training on the data, and deletion.

## Access logging

Every read of `CONTACT_PII` or `SENSITIVE_CONTEXT` logs actor, purpose, record, and timestamp. Bulk reads require an elevation with a recorded reason. Unusual volume triggers an alert to the security owner.

## Data-subject requests

See `shared/runbooks/data_subject_request.md`. Apply any stop-contact element immediately, before processing the rest.

## Prohibited

- Retaining a field because it might be useful later.
- Copying contact data into spreadsheets, notes, chat, or a developer environment.
- Storing wire or bank details anywhere in the platform.
- Retaining raw Tier C datasets past the source's retention limit.
- Using a record for a purpose its `rights_profile_id` does not permit, regardless of what is technically possible.
- Treating a vendor's "compliant" label as a permitted-use determination.
