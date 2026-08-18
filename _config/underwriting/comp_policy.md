# Comp Policy — Rationale and Review Checklist

Canonical values: `comp_policy.yaml`. This file explains the rules and tells a reviewer what to look at. It deliberately contains no thresholds.

## Why the policy is shaped this way

**Candidate generation is broad; selection is narrow.** A wide net plus recorded exclusions produces an auditable comp set. A narrow net produces a comp set that looks clean because the disagreeing evidence was never retrieved.

**Every exclusion carries a reason code.** "The model picked these five" is not a comp set. The artifact must show which candidates were considered and why each was dropped, using the codes in `exclusion_reason_codes`.

**Adjustments are capped.** Uncapped adjustments let arithmetic rescue a comp set that should have failed. When total gross adjustment exceeds the ceiling, the honest result is *insufficient comparable evidence*, not an adjusted value.

**Scraped sold records are candidates, never sale facts.** A portal's sold price and date are what the portal displays, sourced from a pipeline the operator cannot audit. Preliminary underwriting may use them with reduced confidence. A binding offer may not, unless the corroboration standard is met by a genuinely independent source. Two portals that both re-publish the same upstream feed are one source, not two.

**Failure is a valid output.** When minimum evidence is unmet, Stage 05 or 11 returns `blocked` with the missing-evidence list. It does not widen the range until something passes.

## Reviewer checklist

Before approving a comp set:

- [ ] Every included comp resolves to a `source_record_id` and a raw object pointer.
- [ ] Every excluded candidate has exactly one primary reason code.
- [ ] No comp is the subject property under a different address normalization.
- [ ] No two comps are the same sale from two sources.
- [ ] Sold price and date for each final comp meet the corroboration standard, or the deal is flagged preliminary-only.
- [ ] Condition adjustments name the specific photo, remark, inspection note, or bid they rest on.
- [ ] Time adjustment cites a dated index or trend, not a general impression of the market.
- [ ] Concession status is known, or the confidence penalty was applied.
- [ ] The dispersion check passed; if it did not, the exception names why the outliers are genuinely comparable.
- [ ] The offer ceiling was computed from the conservative case, not the base or high case.

## Exception procedure

An exception is a named, expiring approval against one deal and one rule — never a standing policy change. Route recurring exceptions to Stage 18 as a source-change proposal against this file. Three exceptions for the same rule in one market is evidence the rule is wrong, not evidence that exceptions work.

Some rules cannot be excepted at all; `exceptions.exceptions_prohibited_for` lists them. Those require a version bump with counsel or acquisitions-lead sign-off.

## What the model may and may not do

May: explain why a comp was included or excluded; summarize condition evidence; identify which missing fact would most change the range; flag a suspected duplicate or a suspicious sale.

May not: create a comparable sale; alter a price, date, or square footage; decide that a corroboration requirement does not apply; select a comp set outside the deterministic filter output; resolve a source conflict by preferring the more convenient value.
