# Strategy Alignment

The workflow implements a specific, working wholesaling methodology. This file
is the map: every number and rule in that methodology, where it now lives, and —
where the two differ — why.

The source is a practitioner framework written for a person working by hand:
pull comps, estimate rehab, compute an offer, call the seller, sign, assign. The
workflow's job is to run that method at volume without changing what the method
says. The stage sequence was already the same six phases; what changed here is
the arithmetic inside them.

Read this alongside `_config/underwriting/offer_model.md`, which carries the
argument behind the two structural decisions in it.

## Every value and its canonical home

### Valuation

| Rule | Value | Canonical home |
|---|---|---|
| Comp radius | ≤ 0.5 miles | `comp_policy.yaml:strict_bands.radius_miles` |
| Comp recency | ≤ 90 days | `comp_policy.yaml:strict_bands.sale_age_days` |
| Comp recency, shifting rates | 30–60 days | `comp_policy.yaml:strict_bands.sale_age_days_by_regime.VOLATILE_RATES` |
| Square footage tolerance | ± 15% | `comp_policy.yaml:strict_bands.living_area_sqft_percent` |
| Bedroom and bathroom match | exact | `comp_policy.yaml:strict_bands.bedrooms_delta`, `.bathrooms_delta` |
| Same school district / neighborhood | required | `comp_policy.yaml:strict_bands.require_same_submarket` |
| Comp count | 3–5 | `comp_policy.yaml:comp_count` |
| Renovated top-of-market comps only | grade rules; see §2 | `comp_policy.yaml:renovation_grade` |

### Repair

| Rule | Value | Canonical home |
|---|---|---|
| Cosmetic multiplier | $25.00 / sq ft | `repair_model.yaml:strategy_multipliers.usd_per_sqft.COSMETIC` |
| Gut / structural multiplier | $50.00 / sq ft | `repair_model.yaml:strategy_multipliers.usd_per_sqft.GUT_OR_STRUCTURAL` |
| Repair = sq ft × multiplier | formula | `engine/underwriting/repair.py:strategy_offer_estimate` |

### Offer

| Rule | Value | Canonical home |
|---|---|---|
| MAO formula | `(ARV × factor) − repairs − fee` | `offer_model.yaml:formula` |
| Discount factor, baseline | 0.70 | `offer_model.yaml:discount_factor.regimes.STANDARD` |
| Discount factor, cold market | 0.65 | `...regimes.COLD_OR_DECLINING` |
| Discount factor, hot Tier-1 | 0.75–0.80 | `...regimes.HOT_TIER_1` (0.78) and `.hot_market_range` |
| Target assignment fee | $10,000–$25,000 | `offer_model.yaml:desired_wholesale_fee` |
| Buyer net profit floor | $30,000 | `offer_model.yaml:buyer_pressure_test.minimum_buyer_net_profit_usd` |
| Failed test → lower the price | action | `offer_model.yaml:buyer_pressure_test.action_when_failed` |
| Five-step sequence | steps 1–5 | `offer_model.yaml:sequence`, emitted per deal as `RuleOffer.steps` |

### Contract and disposition

| Rule | Value | Canonical home |
|---|---|---|
| Inspection contingency | 14–30 days, target 21 | `deal_terms.yaml:inspection_contingency` |
| Cancellation notice before expiry | ≥ 48 hours | `deal_terms.yaml:inspection_contingency.cancellation_notice_lead_days` |
| Seller-side earnest money | $100–$500, nominal | `deal_terms.yaml:seller_side_earnest_money` |
| Assignee non-refundable deposit | $2,500–$5,000, or 10% | `deal_terms.yaml:assignee_deposit` |
| Buyer proof of funds | bank statement or hard-money pre-approval | `deal_terms.yaml:buyer_verification` |
| Assignment clause present | required | `deal_terms.yaml:assignment_clause` |
| Double close where assignment is restricted | substitute | `deal_terms.yaml:assignment_clause.substitute_when_prohibited` |

The method states the assignee deposit two ways: at its buyer-vetting section as
a dollar range *or* ten percent of the purchase price, and in its transaction
table and 60-day roadmap as the dollar range alone.
`deal_terms.yaml:assignee_deposit.basis_rule` resolves that as
`HIGHER_OF_TARGET_USD_AND_PERCENT`, because the deposit exists to make a buyer's
word cost something and a flat $5,000 stops doing that as the price rises — on a
$300,000 assignment the percentage basis is $30,000. Below the resulting figure
is a named waiver with an approver, not a default.

### Decision-making

| Rule | Where it acts |
|---|---|
| Four negotiation pillars — motivation, timeline, condition, price | `deal_score_model.yaml:features.seller_motivation_pillars` |
| Buyer margin above the floor | `deal_score_model.yaml:features.buyer_profit_headroom` |
| Comp discipline as a scored quantity | `deal_score_model.yaml:features.comp_strict_band_compliance` |
| Automated MAO cross-checked against real buyer appetite | `offer_model.yaml:offer_discrepancy_control`, enforced at final underwriting by `offer_model.evaluate_offer_discrepancy_control` |
| Creative finance pivot on a rejected cash offer | `offer_model.yaml:creative_finance_pivot` |
| Inspection window closing with no assignee | `shared/runbooks/inspection_window_expiry.md` |

## Where the implementation differs, and why

Six places. Each is a deliberate decision, not a gap.

### 1. The rule prices the offer; the exit model keeps the gate

The method produces one number. This system also computes what the end buyer can
pay given the full cost stack, and the two are combined deliberately rather than
by taking the smaller.

The method itself asks for the check at step 5 — verify the remaining margin
leaves the buyer $30,000 — and names the failure it prevents: an automated MAO
that outruns real cash bids in a hyper-local submarket. Having the buyer's
arithmetic already built made that check exact rather than a rule of thumb about
a rule of thumb.

What it did **not** justify was capping the offer with the workspace's stressed
blend, which pairs low ARV with high rehab over an eight-month hold. That number
sits so far below the rule that using it as a cap would make the method
decorative. So the rule sets the price, the stressed number keeps its existing
job of rejecting deals through `approval_gates`, and a material gap between the
offer and *base-case* buyer economics is recorded as a warning. Full argument in
`_config/underwriting/offer_model.md`.

Two related corrections fell out of building this. The buyer's margin is measured
at the **buyer's** price, not the seller's — testing at the seller's price
credits the buyer with the assignment fee as margin they never receive, which on
a $15,000 fee is half the floor. And the offer ceiling rounds **down**: rounding a
maximum to nearest can raise it above what the arithmetic supports.

Empirically the rule is usually the stricter of the two at 0.70. The check binds
on cheap properties and in hot markets.

### 2. The strict comp bands rank rather than exclude

0.5 miles and 90 days are the definition of a good comp here, not an admission
filter. A comp at 0.7 miles is used, ranked lower, and counted separately.

Hard-excluding at 0.5 miles starves a rural or low-turnover submarket and returns
a blocked deal where an honest wider-radius answer at lower confidence was
available. What enforces the discipline instead is a **count**: at final
underwriting, three of the comps must sit inside the strict bands, and the offer
does not go out otherwise. Preliminary underwriting requires one, because its job
is to rank and queue rather than to price.

Outer admission ceilings were tightened toward the discipline without collapsing
onto it — 3.0 → 2.0 miles, 18 → 12 months, ±35% → ±30% on size.

Renovation grade works the same way. The method says use only fully renovated,
top-of-market sales; here a dated sale is admissible and ranked lower — weighted
0.45 against 1.0 for a renovated sale — and only a distressed or teardown sale is
excluded outright. The discipline is again enforced by a count:
`min_renovated_grade_comps`, two at final underwriting and none at preliminary.
Requiring an all-renovated set would block valuation wherever renovation grade is
not a structured field in the source data, which is most of it. Preliminary
underwriting ranks and queues rather than prices, so it does not require
renovated evidence at all.

### 3. Anything above cosmetic uses the structural multiplier

The scale is binary: $25 cosmetic, $50 gut. The internal condition ladder has
five rungs, and MODERATE and HEAVY sit between the two anchors.

They map to $50, not to an interpolated value. Interpolating would lower the
repair number on the strength of a guess, and a lower repair number raises the
offer. That is the one direction a repair estimate must never fail toward.
Configurable at `repair_model.yaml:strategy_multipliers.condition_profile_to_multiplier`.

### 4. The per-sqft estimate backs an initial offer, not a binding one

The method uses the multipliers to make offers, and that is now supported —
previously every per-sqft figure was screening-only and barred from all offers.

What makes it safe is not the multiplier's accuracy. It is the inspection
contingency: the offer is cancellable while the estimate is corrected. So the
permission is explicitly tied to that window. Releasing the contingency or going
hard still requires a component scope with real evidence.

Three estimate kinds now exist, with different powers:

| Kind | Initial offer | Binding |
|---|---|---|
| `SCREENING_BAND` | no | no |
| `STRATEGY_SQFT_MULTIPLIER` | yes, with a ≥14-day contingency | no |
| `COMPONENT_SCOPE` | yes | yes, with sufficient evidence |

A data defect — an uncatalogued component, a total that fails the plausibility
ceiling — blocks both, because no contingency length fixes a number that is
simply wrong.

### 5. Creative finance is detected and routed, not executed

Subject-to, seller financing, and hybrid takeovers are a real part of the method
and a real way to convert a seller who rejects the cash number.

They are also the highest-exposure thing in it. Subject-to leaves a mortgage in
the seller's name; seller financing quotes rates and terms; both touch lending
and disclosure rules the cash assignment lane does not.

So the stage contract has the agent name the applicable trigger from
`offer_model.yaml:creative_finance_pivot.candidate_triggers` in
`offer_strategy.md` and route it to a person for approval
(`stages/11_final_underwriting_offer_strategy/CONTEXT.md`). Detection is a stage
instruction recorded in prose, not deterministic engine code and not yet a typed
artifact field. The refusal to structure, price, paper, or execute one is the
enforced half: `exit_models.yaml:global_rules.prohibited_structures`. Execution
unlocks per state through a counsel-certified product lane —
`offer_model.yaml:creative_finance_pivot.execution_requires`. This is the same
posture the workspace already took toward every prohibited structure; what
changed is that the pivot is now visible instead of a dead end.

### 6. The four pillars are scored, not sequenced

The method has an ordering rule: the pillars before the numbers, and the seller's
absolute baseline price floor before an initial offer.

Here the pillars are recorded at stage 09 and scored at
`deal_score_model.yaml:features.seller_motivation_pillars`, but they never gate
offer construction or delivery. A hard ordering gate would block the on-market
lane the method itself describes, where the counterparty is a listing agent and
no seller-stated floor exists.

What substitutes is the human gate.
`stages/11_final_underwriting_offer_strategy/CONTEXT.md` has the acquisitions
lead approve price and terms, and `stages/12_offer_approval_delivery/CONTEXT.md`
requires an authorized human to send every offer.

## What is deliberately not implemented

- **Volume outreach targets, and the automated channels the method uses to hit
  them** (500+ skip-traced contacts daily, 5 offers daily, automated SMS,
  multi-line and predictive dialers). The targets are operator throughput goals.
  Contact volume in this system is constrained by per-channel eligibility,
  frequency caps, and calling windows in `_config/outreach/`, and a daily target
  cannot override a consent decision. The automated channels themselves are
  blocked at the platform level — see the channel defaults table in
  `_config/outreach/channel_policy.md`, which also states what each one would
  require to be enabled. Manual calling, manually left voicemail, individually
  composed email, and physical mail remain available, so the method's cold-call
  and direct-mail lanes are implemented; only their automated substitutes are not.
- **Specific vendor tooling.** Named platforms are one way to source the data.
  The registry in `_config/data_sources/registry.yaml` is source-agnostic and
  gates on rights rather than on brand.
- **Off-market list and skip-trace sourcing.** The four distress list types and
  skip-traced owner contact are defined as consuming signals in
  `_config/signals/signal_taxonomy.yaml` (`PROBATE_OR_ESTATE_INSTRUMENT`,
  `PRE_FORECLOSURE_FILING`, `TAX_DELINQUENCY`, `CODE_VIOLATION_OPEN`,
  `UTILITY_SHUTOFF_OR_VACANCY_INDICATOR`), but no county recorder, court,
  assessor, municipal, vacancy, or skip-trace source is registered in
  `_config/data_sources/registry.yaml`, and no registered source permits contact
  use. That is deliberate: a source entry requires a named approver, terms
  version, review date, and geography, none of which exist before a market is
  chosen. Registering them is a Stage 00 task with the Stage 03 privacy gate over
  new contact vendors, and its own retention and DNC posture. The signals are
  ready; the sources are the market's to add.
- **The disposition channel brands.** Proprietary buyer-matching software,
  institutional desks, and investor communities are three ways to reach the same
  verified buyer graph. `_config/buyers/` and `_config/outreach/channel_policy.md`
  gate on buyer verification and channel eligibility rather than on venue.
- **Proof-of-funds letter generation.** A POF letter asserts liquid capital that
  has to exist. The system records one issued by a funder; it never generates,
  signs, or forwards one. See `deal_terms.yaml:buyer_verification`.
- **Subscription tiers.** Pricing of the source program, not part of the method.
- **The 60-day implementation matrix and its capital rule** (the Phase 1–4
  day-banded sequencing and the reinvestment of 40% of assignment revenue into
  marketing and acquisition VAs). These govern how an operator builds and funds
  the business, not how the workflow prices or processes a deal. The deal-level
  values inside those phases — the $25/$50 repair multipliers, the MAO formula,
  the 21–30 day inspection contingency, the $2,500+ assignee deposit — are
  implemented and mapped in the tables above; the named platforms are covered by
  the vendor-tooling bullet and the daily contact and offer counts by the
  volume-outreach bullet. What remains is the schedule and the capital
  allocation. The workspace's own rollout gate sequence is a different artifact
  with different gates: the blueprint's `# 16. MVP and rollout plan` (Phase 0–5)
  plus `_config/market/target_market.yaml` activation. The two are not
  interchangeable.

## Still required from the operator

The numbers above are the method's defaults. Three of them are not yet true of
any specific market, and the workspace ships blocked until they are:

1. **Market regime.** `target_market.yaml:underwriting.market_regime` is null,
   so no discount factor resolves and the offer rule blocks. Setting it is a
   judgement about the local market with evidence and an approver attached.
2. **Local rehab costs.** The $25/$50 multipliers and the component catalog are
   national-order-of-magnitude placeholders. `repair_model.yaml:local_cost_index`
   is the switch, and it stays unapproved until local contractor pricing backs it.
3. **Transaction costs.** `transaction_costs.yaml` is unconfirmed by a title
   partner, which is why binding offers stay blocked and `doctor` reports it on
   every run.

The fee band, the $30,000 buyer floor, and the discount factors are worth
back-testing against ten to twenty closed local deals before they are trusted at
volume. They are defaults from a method that works, not measurements of your
market.
