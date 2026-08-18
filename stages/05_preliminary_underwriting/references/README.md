# Stage 05 — Preliminary Underwriting: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/underwriting/` — comp policy, repair model, exit models, transaction costs
- `shared/schemas/comp_set.schema.json`, `repair_estimate.schema.json`, `exit_analysis.schema.json`, `rule_offer.schema.json`
- `engine/underwriting/`

## What belongs here

Submarket boundary definitions, local price-trend evidence used for time
adjustments, contractor cost observations, and notes on which comps a reviewer
disagreed with and why.

## Stage-local aids

**Order is fixed.** Comps → repair → buyer economics → contract price. Reordering
changes the answer.

**Blocked is a valid result.** Below minimum comp evidence the stage returns
`blocked` with the missing-evidence list. It does not widen the range until
something passes.

**Portal sold records are candidates.** Preliminary may use them with reduced
confidence. A binding offer may not. Two portals sharing an upstream feed are one
source, not two.

**Screening repair bands are triage only.** They are structurally barred from
supporting an offer. Quoting one in a negotiation is how a deal retrades.

**Ask before approving an exception:** would three more of these mean the rule is
wrong? If so, that is a Stage 18 change proposal, not a fourth exception.
