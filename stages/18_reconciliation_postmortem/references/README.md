# Stage 18 — Closing Reconciliation, Postmortem, and Source Improvement: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `shared/schemas/postmortem.schema.json`
- `_config/buyers/performance_scoring.yaml` — attribution rules
- `shared/runbooks/model_regression.md`
- `docs/METRICS.md`

## What belongs here

Postmortem history, predicted-versus-actual trend analysis, change-proposal
outcomes, and the record of which proposals were implemented and what they changed.

## Stage-local aids

**Attribution before metrics.** A title failure, a seller cancellation, or the
operator's own underwriting error is excluded from the buyer's numbers. A disputed
attribution is excluded pending review, never assigned to the convenient party.

**Distinguish craft from defect.** A one-off human edit is craft. The same edit on
the fifth deal is a defect in the source, and the proposal targets the specific
file — a policy threshold, a prompt, a calculation, an adapter, a stage contract.

**Every proposal needs evidence and a target path.** "The comps feel high" is not a
proposal. "`comp_policy.yaml:preferred_bands.sale_age_months` produced comps that
overstated ARV by a mean of 6% across these nine closings" is.

**Nothing ships on prose.** A change proposal requires regression evidence against
the stage fixtures before implementation.

**Close the obligations too:** opt-outs applied, retention scheduled, vendor
deletion propagated, document retention set, buyer performance updated.
