# Stage 07 — Contact Eligibility and Compliance Gate: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/compliance/federal/outreach_policy.md`, `email_policy.md`
- `_config/compliance/states/<STATE>/outreach_policy.md`, `recording_transcription.md`, `distressed_seller_policy.md`
- `_config/outreach/channel_policy.md`
- `shared/schemas/compliance_decision.schema.json`
- `engine/compliance/eligibility.py`

## What belongs here

DNC refresh cadence records, consent evidence formats, calling-window
determinations by county, and the disposition of every compliance exception.

## Stage-local aids

**Every unknown field blocks.** A system that treats "we didn't check" as "it's
fine" will eventually call someone on the registry, and the log will show it had no
idea.

**The decision expires.** It is re-verified at dispatch, not at queue time. DNC
state, consent, ownership, and policy all move between approval and send.

**A vendor label is an input, not a conclusion.** "TCPA-safe" is a field to record,
not a legal determination.

**This stage has no send tool.** It produces decisions and cannot act on them. That
separation is the control.

**Distress overlays escalate to a human** even when the policy exists. The model
never decides that a protection does not apply.
