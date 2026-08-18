# Stage 11 — Final Underwriting and Offer Strategy: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/underwriting/exit_models.yaml`, `transaction_costs.yaml`, `offer_model.yaml`
- `_config/risk_appetite.md` — economic floors
- `shared/schemas/exit_analysis.schema.json`, `rule_offer.schema.json`, `offer_packet.schema.json`

## What belongs here

Negotiation strategy notes within the approved envelope, observed buyer feedback
on pricing, and post-hoc analysis of offers that were and were not accepted.

## Stage-local aids

**The fee is a residual.** If it comes out below the minimum, the answer is a
lower offer or no deal — never a thinner reserve.

**The combined-downside case is the gate.** The `COMBINED_DOWNSIDE` row of
`exit_models.yaml:sensitivity_cases` defines it. A deal whose fee goes negative
there is rejected regardless of how the base case looks
(`approval_gates.reject_if_combined_downside_negative`).

**A fallback exit must be real.** "We could always double close" is not a fallback
unless transactional funding is arranged, the title partner accepts the structure,
and the second cost stack is in the model.

**Write the countercase.** The strongest argument against this deal belongs in the
artifact, alongside the missing fact that would most change the answer.
