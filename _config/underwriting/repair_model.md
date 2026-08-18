# Repair Model — Scope Rules and Evidence Standard

Canonical values: `repair_model.yaml`. The unit-cost bands shipped in that file are national order-of-magnitude placeholders. They exist so the engine runs and the tests pass. They are **not** a local cost book.

## Before the first binding offer

`local_cost_index` must be set from real local evidence: contractor bids, a subscribed cost database, or the operator's own completed-project history in the activated market. Until `local_cost_index.approved_by` is populated, every repair estimate carries the `PLACEHOLDER_COSTS` warning and the market's binding-offer gate should treat it as insufficient.

## Two modes, deliberately separated

**Screening band** — dollars per square foot by condition profile. Fast, cheap, and only ever used to triage a lead queue. It is labeled `SCREENING_ESTIMATE_NOT_A_SCOPE` and the engine refuses to attach it to a binding offer.

**Component scope** — line items with quantity, unit cost band, condition factor, markups, and contingency. This is the only estimate that supports an offer. It must name, per component, the specific evidence it rests on.

Mixing the two is the classic failure: a per-square-foot number gets quoted in a negotiation, the buyer walks the property, and the deal retrades. The engine keeps them in separate fields for exactly that reason.

## Contingency is inversely proportional to evidence

`contingency_percent_by_evidence` is the honest part of the model. A 50% reserve on a no-evidence property is not pessimism; it is an accurate statement about what is unknown. Reducing the reserve requires producing the evidence, not adjusting the assumption.

Where evidence quality differs by component — an inspection report covering the roof and nothing else — the engine applies the per-component evidence tier, then takes the weighted contingency. It does not apply the best available tier across the whole scope.

## Order of operations

Components → condition factor → general conditions → permits → overhead and profit → contingency. The order is fixed in `markups.order_of_application` because applying contingency before overhead understates the reserve.

## Condition profile assignment

The profile is assigned deterministically from evidence, then explained by the model. A listing remark ("needs TLC", "cash only", "sold as-is") is a signal that raises the floor of the plausible profile range; it does not by itself set the profile. `UNKNOWN` is a real profile and blocks binding offers.

## Structural work

Anything in the `STRUCTURAL` profile, plus `FOUNDATION_REPAIR` and `FRAMING_REPAIR` line items, requires a professional opinion before the estimate can support an offer. The model may summarize the engineer's report. It may not substitute for one, and it may not characterize a foundation issue as cosmetic because photos look acceptable.

## What the model may and may not do

May: propose a scope from photos and remarks with explicit uncertainty; classify observed conditions into components; list which missing evidence would most narrow the range; reconcile a contractor bid against the modeled scope and flag differences.

May not: assert a condition it cannot see; drop a component because including it kills the deal; present a screening band as a scope; reduce contingency without new evidence; describe itself as an inspector, appraiser, engineer, or contractor.
