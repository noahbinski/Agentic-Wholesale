# Stage 12 — Offer Approval and Delivery: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/contracts/field_map.yaml`, `disclosure_matrix.yaml`, `clause_protection_policy.md`
- `_config/compliance/states/<STATE>/attorney_approved_templates/`
- `_config/approval_matrix.md`
- `shared/schemas/offer_packet.schema.json`, `approval.schema.json`

## What belongs here

Counteroffer analysis notes, records of terms accepted and rejected, and
observations about which envelope boundaries are hit most often.

## Stage-local aids

**Fill, never draft.** Every character is protected text or a mapped field. There
is no third category.

**The approval names a document hash.** Any change — protected text or mapped
field — invalidates it. The document is re-rendered and re-approved, never patched.

**A counter is evaluated against two envelopes:** economic and legal. Inside both,
it goes to the approver with its impact. Outside either, it is a stop; touching a
protected clause additionally requires counsel.

**Ambiguity is a flag, not a judgment call.** The model cites the clause and stops.
It does not choose the more favourable reading.
