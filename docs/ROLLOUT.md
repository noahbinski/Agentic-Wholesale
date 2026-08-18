# Rollout Plan

Six phases. Each has exit criteria that must be evidenced before the next begins.
The ordering is deliberate: the system can explain and audit itself before it can
contact anyone, and it can find buyers before it takes acquisition risk.

---

## Phase 0 — Market research, Actor bakeoff, buyer validation, certification

No recurring production sweeps and no outbound automation. Sample Actor runs for
research only, under explicit item and charge caps.

**Exit criteria**

- 12–20 candidate markets compared through the weighted rubric, each score carrying dated evidence.
- One state, metro, county/ZIP footprint, property class, lane, primary exit, fallback exit, buyer archetype, price/ARV band, and pilot budget selected.
- `target_market.yaml` valid, versioned, approved, and hashed.
- All four supplied Actor IDs resolved or explicitly disabled.
- Selected Actors tested with representative market samples.
- Actor identities, inputs, outputs, builds, costs, schema fingerprints, adapters, risk tiers, retention rules, and fallbacks registered.
- API/Task production path and scoped MCP operator path both tested.
- Raw dataset persistence, pagination, hashing, quarantine, and schema-drift controls proven.
- Counsel-certified state and local market pack, with every disclosure applicability resolved in writing.
- Entity, license, and registration posture complete and verified with the issuing authority.
- Title or closing partner supports the intended assignment and fallback lane, in writing.
- That partner's actual fee schedule replaces the placeholder defaults in `_config/underwriting/transaction_costs.yaml`, `confirmed_by_title_partner` is set, and every category reconciles with the rolled-up percentages in `_config/underwriting/exit_models.yaml`. Until then `python -m engine.cli doctor` reports the gaps and final underwriting refuses to produce a binding offer.
- `local_cost_index` in `_config/underwriting/repair_model.yaml` carries a value, a source, and an approver. This is the switch that lets repair estimates support a binding offer, so the flip parameters in `exit_models.yaml` must have had a practitioner review before it is set.
- `underwriting.market_regime` in `_config/market/target_market.yaml` is set to one of `COLD_OR_DECLINING | STANDARD | HOT_TIER_1 | VOLATILE_RATES`, with `market_regime_evidence`, `market_regime_approved_by`, and `market_regime_as_of` filled in. It ships null, and null blocks: `offer_model.yaml:discount_factor.unset_regime_action` is `BLOCK`, so the offer rule refuses to price with `ECONOMICS.MARKET_REGIME_UNSET` rather than falling back to the 0.70 baseline, because an unstated market is not a normal market. The regime also selects the comp recency window — `VOLATILE_RATES` tightens `comp_policy.yaml:strict_bands.sale_age_days_by_regime` from 90 to 60 days — so it is a valuation decision, not only a pricing one.
- Approved contracts, disclosures, advertising, outreach, DNC, and recording policies.
- Minimum verified-buyer threshold met with current buy boxes and issuer-verified funding.
- Golden fixtures and market, source, and policy tests passing.
- Thirty-day pilot success criteria, kill criteria, and total spend ceiling approved.

**Gate.** Stage 00 activation, signed by the principal and the compliance owner as separate identities.

---

## Phase 1 — Research and underwriting workbench

**Build.** Apify API/Task ingestion with source-risk gates, raw snapshots, schema
contracts, and cross-source reconciliation. Normalization, dedup, and provenance.
Property and listing timeline. Comp workbench with the strict-band count gate. Three
repair estimate kinds — screening band, per-square-foot multiplier, component scope —
with their differing offer powers. Exit models. The practitioner offer rule and its
buyer pressure test. Buyer-liquidity score. Human lead-review queue. Audit trace.

**No automated consumer contact.** None. The capability is not built yet.

**Measure.** Underwriter agreement with the engine's comp selection and ranges.
False-positive rate in the queue. Data cost per underwritable opportunity. Buyer-fit
quality.

**Exit criteria**

- An operator can trace any displayed number to its source record and raw object.
- Comp sets survive review by someone who knows the market, and disagreements are catalogued.
- Cost per underwritable opportunity is known and inside the pilot budget.
- Schema drift has been triggered deliberately and quarantined correctly.
- Liquidity heat map reflects real interviewed buyers, not stated interest.
- An underwriter reproduces the engine's MAO by hand from the five recorded steps (`offer_model.yaml:sequence`, steps 1-5, emitted per deal as `RuleOffer.steps`), on ten properties, and agrees on all five intermediate values — not only the final number.
- Both ceilings are recorded on every deal — the rule ceiling and the base-case buyer ceiling — with `offer_ceiling_basis` naming which controlled, and the divergence percentage recorded whenever the rule sits above the base case by more than `reconciliation_with_exit_model.warn_when_rule_exceeds_base_case_by_percent`. An operator can say which controlled and by how much.
- The buyer pressure test has been observed lowering an offer, and the amount it lowered it by is recorded as `OFFER_REDUCED_BY_BUYER_TEST`. A pressure test that has never bound in a phase has not been demonstrated.

---

## Phase 2 — Compliance-gated CRM and outreach preparation

**Build.** Consent, DNC, and suppression system. Contact eligibility. Approved
drafts. Human send queue. Conversation capture. Fact and commitment ledger.
Immediate opt-out. Offer approval packet.

**Constraints.** Low volume. Manual, live, human calls and individually composed
emails only. No AI voice, no automated texts, no bulk sending, no vendor campaigns.

**Exit criteria**

- Every send passes four independent gates, and each has been observed to block.
- Opt-out propagates to every channel and vendor in seconds, verified by test.
- Zero contacts after suppression across the phase.
- Eligibility expiry has been observed dropping a queued message.
- Conversation claims stay separated from verified facts under real use.

---

## Phase 3 — Contract, diligence, buyer, and closing operations

**Build.** Approved document fill and e-sign integration. Contract extraction and
deadlines. Title and escrow opening. Diligence issue register. Buyer matching and
offer matrix. Assignment and double-close workflows. Settlement reconciliation.
Postmortems and source-change proposals.

**Exit criteria**

- A full deal closes end to end with a complete audit trail.
- Clause diff has caught a real counterparty change and routed it to counsel.
- Every deadline fired its warning window with the right owner.
- A wire-change drill has been run and the lock held.
- Settlement reconciled to the approved envelope within the variance threshold.
- Stage 18 produced at least one evidenced change proposal.

---

## Phase 4 — Calibrated scaling

Only after enough closed **and** failed outcomes to fit anything.

**Build.** Calibrated probability and ranking models, with held-out evaluation.
Provider spend optimization. Safe parallelism. Routine follow-ups within policy.
The second market, through the full activation process. Cohort comparison by market
and source.

**Exit criteria**

- Calibration passes held-out evaluation, and the score is labeled as calibrated only then.
- The second market activates without reusing the first market's certification.
- Cohort comparison shows contribution, not volume.

---

## Phase 5 — Additional lanes

Each is a **new product lane** with its own certification, contract set, regression
fixtures, and buyer pool — not a configuration toggle:

commercial and multifamily · referrals and JV structures · novation · seller
finance · subject-to and wraps · direct acquisition and fix-and-flip ·
institutional buyer programs.

`_config/underwriting/exit_models.yaml:global_rules.prohibited_structures` keeps
them off until that work is done.

---

## Stopping rules

The pilot stops, not slows, on any of:

- A critical compliance defect (see `METRICS.md`).
- A kill criterion in `target_market.yaml:pilot.kill_criteria`.
- The total pilot spend ceiling reached.
- Buyer depth falling below the activation threshold.
- Loss of the title partner, counsel, or a required credential.
- A source terms change that removes a critical purpose with no approved fallback.
- Realized end-buyer net profit landing below the $30,000 floor (`offer_model.yaml:buyer_pressure_test.minimum_buyer_net_profit_usd`) on a majority of closes, once the minimum denominator is reached. The floor is a default from the method, not a measurement of this market — `STRATEGY_ALIGNMENT.md` says so at the point it lists what is still required from the operator. A persistent miss means the discount factor or the cost book is wrong, and continuing to price on it manufactures unassignable contracts.
- `ECONOMICS.OFFER_ABOVE_STRESS_CEILING` firing on a majority of priced deals. The warning is calibrated to be rare — 15% above the base-case buyer ceiling, `offer_model.yaml:reconciliation_with_exit_model`. If it is normal, the rule and buyer economics disagree systematically and one of them is wrong. Stop and reconcile before pricing more deals; do not silence the warning, and do not switch the mode to `LOWER_OF_BOTH` as a way of making it stop.
- Assignment failure concentrated in deals priced off a `STRATEGY_SQFT_MULTIPLIER` estimate rather than a component scope. That is the signal that the local $25/$50 multipliers are wrong, and the fix is `repair_model.yaml:local_cost_index`, not a wider inspection window.

Stopping is a decision the plan anticipates, not a failure of it. The kill criteria
were approved in Phase 0 precisely so the decision is not made under pressure.
