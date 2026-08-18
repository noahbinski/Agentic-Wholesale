# Stage 10 — Seller, Authority, and Property Verification: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `shared/schemas/verified_deal_facts.schema.json`
- `_config/contracts/field_map.yaml` — the authority evidence each capacity requires
- `_config/compliance/states/<STATE>/title_closing_practice.md`

## What belongs here

Authority-document checklists by capacity for this jurisdiction, property
questionnaires, access-arrangement notes, and the local title partner's stated
requirements.

## Stage-local aids

**Authority checklist by capacity.** Each requires different evidence, and the
title partner is the authority on what they will accept:

| Capacity | Evidence typically required |
|---|---|
| Individual / joint | Identity; spousal or homestead consent where applicable |
| Entity officer | Formation documents, good standing, operating agreement, authorizing resolution |
| Trustee | Trust instrument or certification, trustee powers, successor documentation |
| Personal representative | Letters testamentary or of administration, court authority to sell |
| Attorney-in-fact | Power of attorney, its scope, its currency, principal's capacity |
| Guardian / conservator | Court appointment and authority to convey |

**Every fact is a provenance object.** A seller's statement never silently becomes
a verified fact — that is what the `status` field exists to prevent.

**Discrepancies surface; they do not get reconciled by preference.** Where a claim
conflicts with a record, both stay visible and the conflict blocks whatever the
market pack says it blocks.
