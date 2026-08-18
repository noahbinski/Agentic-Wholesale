# Metrics and Unit Economics

## North-star metric

**Expected net contribution per approved human minute, constrained by zero critical
compliance defects.**

Both halves matter. The constraint is not a tiebreaker — a period with a critical
compliance defect has no valid score, however profitable it was.

Explicitly **not** north-star metrics: listings scraped, messages sent, leads in the
queue, properties in the database, or Actor runs completed. Those measure activity,
and optimizing them produces a system that is busy and unprofitable.

## The funnel

```
source record
  → canonical property
  → economically screened
  → contact eligible
  → contacted
  → engaged
  → verified
  → offered
  → contracted
  → disposition-ready
  → buyer selected
  → closed
```

Track conversion **and elapsed time** at every transition, cut by market, source,
signal, operator, buyer lane, and model version. A conversion rate without a time
dimension hides the deals that technically advanced but took four months.

## Expected contribution

```
Expected contribution per screened lead =
    P(eligible)
  × P(engaged | eligible)
  × P(qualified | engaged)
  × P(contract | qualified)
  × P(close | contract)
  × expected net fee
  − variable data, contact, and operations cost
```

Net fee is gross assignment or double-close proceeds minus data, communications,
legal, title and closing, funding, earnest money lost, inspection, transaction
coordinator, contractor, travel and access, and allocated labor.

**Scale a source or market only when the conservative confidence interval of
contribution is positive** after cancellations, title failures, buyer failures, and
refunds. A positive point estimate on twelve deals is not evidence.

## Source economics

Measured per source, because a source that produces volume cheaply and
opportunities expensively is a cost centre wearing a growth costume.

| Metric | Why |
|---|---|
| Cost per raw record | The number that looks best and means least |
| Cost per canonical property | After dedup — often 2–4× the raw cost |
| Cost per underwritable opportunity | After screening; the first honest number |
| Cost per offer | After eligibility and verification |
| Cost per closed deal | The only one that pays for anything |
| Field completeness by required path | Predicts downstream blocks |
| Duplicate rate within and across sources | Drives the canonical-property multiplier |
| Geographic leakage rate | Wasted spend and a footprint risk |
| Schema stability (fingerprint changes per quarter) | Maintenance burden |
| Quarantine rate and mean time to release | Operational drag |
| Contribution to corroborated comps | Whether it supports binding offers at all |

## Buyer liquidity

| Metric | Notes |
|---|---|
| Verified buyers per buy-box cell | The depth number that gates sourcing |
| Proof-of-funds freshness distribution | Stale funding silently empties a cell |
| Response and bid rate | Observed behaviour, not stated interest |
| Match-to-offer and offer-to-close rate | |
| Deposit failure rate | Leading indicator of a bad buyer |
| Retrade rate and mean retrade amount | Prices into expected value |
| Time to close | Distinguishes buyers who bid from buyers who close |
| Backup-buyer rescue rate | Whether the backup requirement is working |
| Concentration by buyer | Single-buyer dependence is a market risk |

## Underwriting calibration

Predicted versus actual on every terminal deal, closed and failed:

| Metric | Target behaviour |
|---|---|
| ARV error, mean and distribution | Centered near zero; a persistent bias is a parameter defect |
| Rehab error by evidence tier | Error should shrink as evidence improves; if it does not, the tiers are wrong |
| Contract price versus final | |
| Predicted versus actual fee | |
| Actual within predicted range, % | The honest test of whether the ranges mean anything |
| Days to contract and to close versus predicted | |
| Cure cost versus diligence estimate | |
| Realized end-buyer net profit versus the $30,000 floor | Distribution, not mean. The floor is a default from the method; a distribution centred below it means the discount factor is too high for this market |
| Discount factor implied by closed deals (`buyer purchase price + repairs` / ARV) | Compared against the configured factor for the recorded regime (`offer_model.yaml:discount_factor.regimes`). A persistent gap is a regime misclassification, not noise |
| `RuleOffer.controlling_basis` distribution — `RULE_MAO` versus `BUYER_PRESSURE_TEST` | How often the pressure test actually binds, and by how much. Never binding means the floor is too low to matter; always binding means the rule factor is wrong |
| `base_case_divergence_percent` distribution, and the `ECONOMICS.OFFER_ABOVE_STRESS_CEILING` rate | Feeds the stopping rule. Also the honest test of the 15% threshold at `offer_model.yaml:162` |
| ARV error split by `within_strict_bands_count` | The only measurement that can justify or retire the 0.5-mile / 90-day / ±15% bands. If error does not fall as the count rises, the discipline is ceremony |
| Per-square-foot estimate versus the eventual component scope, and versus actual rehab | Calibrates `local_cost_index` and decides whether $25/$50 is right locally. This is the evidence that lets the placeholder be approved |
| Initial offers priced off `STRATEGY_SQFT_MULTIPLIER` that were later retraded or cancelled inside the inspection window | Whether the contingency is doing the job the sqft permission rests on |

A parameter is recalibrated through Stage 18 with a versioned proposal and
regression evidence — never by an in-run adjustment, and never on a handful of
deals.

## Compliance

Reviewed at least monthly, and any critical defect is escalated immediately.

| Metric | Threshold behaviour |
|---|---|
| Policy pack age and days to review date | Warning window sized to renewal lead time |
| Credential days to expiry | Same |
| DNC and opt-out blocks | Expected to be non-zero; zero suggests the check is not running |
| Time from opt-out to full propagation | Measured in seconds |
| Contact after suppression | **Must be zero.** Any occurrence is a critical defect |
| Outreach exceptions and overrides | Rising counts mean the policy is wrong or being worked around |
| Disclosure completion and timing accuracy | |
| Source-rights blocks | |
| Complaint rate | |
| Recording-consent failures | **Must be zero** |
| Duplicate-contact incidents | **Must be zero** |
| Unauthorized template or version attempts | |
| Geographic and property distribution of sourced, contacted, offered, contracted | Reviewed quarterly for disparate targeting |
| Creative-finance candidates emitted, and their routing outcome | Detection is a stage instruction, enabled at `offer_model.yaml:creative_finance_pivot.detection_enabled: true`; execution is not (`execution_enabled: false`). A candidate that was acted on rather than routed is a critical defect |

## Critical compliance defects

Any of these voids the north-star metric for the period and opens an incident:

- Contact after suppression or opt-out.
- Contact on a DNC-listed number with no recorded basis.
- Recording without the required consent.
- A required disclosure missed or delivered out of order.
- Operating on an expired credential, certification, or policy pack.
- Prohibited data reaching canonical storage or model context.
- A protected characteristic or proxy reaching a targeting or pricing path.
- A wire control bypassed.
- A document altered, backdated, or misrepresented.
- A rate, term, balloon, payment, or instrument quoted for a creative-finance
  structure with no counsel-certified state lane.
  (`offer_model.yaml:creative_finance_pivot.prohibited_without_certification`,
  lines 209-212.)

## Model and cost

Per stage: factual extraction accuracy, evidence-link accuracy, hallucination and
unsupported-claim rate, abstention rate, injection resistance, human-edit rate,
cost, and latency. A rising human-edit rate on one artifact is the earliest signal
that a prompt or policy is wrong — it shows up well before the outcome metrics move.

## Reporting cadence

| Cadence | Contents |
|---|---|
| Daily | Source run status, cost against budget, quarantine queue, blocked actions |
| Weekly | Funnel conversion and time, buyer liquidity by cell, outreach and compliance counters |
| Monthly | Unit economics by source and market, predicted-versus-actual calibration, model metrics |
| Quarterly | Fair-housing distribution review, access review, vendor review, policy pack and credential horizon |
| Per terminal deal | Stage 18 postmortem |

Every report shows denominators. A rate without one is not a measurement.
