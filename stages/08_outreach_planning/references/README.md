# Stage 08 — Outreach Planning and Draft Generation: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/outreach/templates/`, `disclosure_blocks.md`, `channel_policy.md`
- `_config/compliance/states/<STATE>/attorney_approved_templates/`
- `_config/identity.md` — the approved role description
- `shared/schemas/outreach_plan.schema.json`

## What belongs here

Approved draft examples, claim-scan tuning notes, response-rate observations by
template, and records of drafts a reviewer rejected and why.

## Stage-local aids

**Three zones, and only one is writable.** Disclosure blocks render verbatim.
Merge fields resolve deterministically from canonical records. The draft zone is the
only place the model composes, bounded by the claim allowlist.

**An unresolved merge field blocks the render.** Messages never go out with a gap
where a fact belongs.

**Never in a draft:** ownership, licensure, agency, or funding that does not exist;
proof of funds not verified; manufactured urgency; legal or tax advice; a property
fact absent from the packet; copied portal photos or descriptions.

**A changed draft is a new approval.** The idempotency key includes the draft hash,
so an edit correctly requires fresh sign-off — and correctly cannot double-send.
