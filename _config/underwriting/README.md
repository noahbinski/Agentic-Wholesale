# Underwriting Reference Pack

Deterministic math lives in `engine/underwriting/`. The numbers that math consumes live here.

| File | Canonical for |
|---|---|
| `offer_model.yaml` | The offer rule: discount factor by market regime, target fee band, buyer profit floor, five-step sequence |
| `offer_model.md` | Why there are two price ceilings and which one controls |
| `comp_policy.yaml` | Comp candidate filters, adjustment limits, minimum evidence, corroboration standard |
| `comp_policy.md` | Why each rule exists, exception procedure, reviewer checklist |
| `repair_model.yaml` | Component unit-cost bands, condition factors, markups, contingency |
| `repair_model.md` | Scope classification rules and evidence requirements |
| `exit_models.yaml` | Flip and rental buyer-economics parameters, fee floors, reserve rules |
| `exit_models.md` | Formula derivation and the residual-fee rule |
| `transaction_costs.yaml` | Closing, holding, and resale cost **line items** by role |

## Two files, one set of buyer costs

`exit_models.yaml` carries one rolled-up percentage per buyer cost category.
`transaction_costs.yaml` carries the line items behind it. That is a duplication
this workspace forbids elsewhere, so `engine/underwriting/cost_model.py`
reconciles them on every load rather than leaving the answer to whichever file a
reader happens to open:

- **Competing percentages** — two estimates of one quantity. The **higher** wins.
  An unconfirmed cost book must never produce a more aggressive offer than either
  of its own sources.
- **Fixed dollar line items** — lender junk fees, survey, inspection. The
  rolled-up percentage never included them, so they are added, not compared.
- **`<line>_computed_separately: true`** — excludes a line from its roll-up
  because another model already charges it. Loan interest and origination points
  are charged on the drawn loan in `exit_models.yaml:flip_buyer.financing`;
  counting them here would bill one loan twice.

Every disagreement is recorded on the exit-analysis artifact and reported by
`python -m engine.cli doctor`. While any category is unreconciled, or while
`confirmed_by_title_partner` is false, a **final** underwriting is blocked with
`ECONOMICS.COST_MODEL_UNRECONCILED` or
`ECONOMICS.COSTS_NOT_CONFIRMED_BY_TITLE_PARTNER`. Preliminary ranking still runs
— the same posture the repair model takes toward uncalibrated unit costs.

The shipped defaults disagree on purpose: nobody has confirmed them. Closing the
gaps is the title-partner conversation in
`_config/compliance/states/_template/title_closing_practice.md`, not an edit that
makes the warning go away.

## Ordering rule

Underwriting always runs in this order. Reordering changes the answer.

1. Establish property identity and physical facts (Stage 02/03/10 output) with confidence.
2. Select comps under `comp_policy.yaml`. Fail closed on insufficient evidence.
3. Produce low / base / high ARV or stabilized rent.
4. Produce low / base / high repair from `repair_model.yaml`.
5. Apply `transaction_costs.yaml` to the **buyer's** side to get buyer MAO.
6. Subtract target fee and wholesaler reserve to get maximum contract price.
7. Compare exits; the controlling value is the lowest defensible one.
8. Run the offer rule in `offer_model.yaml`. Under the shipped
   `reconciliation_with_exit_model.mode: RULE_CONTROLS_WITH_STRESS_WARNING`, the
   rule ceiling sets the offer and step 7 keeps the gates. A rule ceiling more
   than `warn_when_rule_exceeds_base_case_by_percent` above the base-case buyer
   ceiling is recorded as `ECONOMICS.OFFER_ABOVE_STRESS_CEILING`, not capped.
   `LOWER_OF_BOTH` is the alternative posture, not the default.

The assignment fee is the residual at step 6 and a target input at step 8. Both
are true: step 6 asks what a buyer can pay, step 8 asks what we are willing to
offer. Neither lets the fee inflate the contract price — the rule deducts the
target fee at its own step 4, and the realized fee is whatever survives the
controlling ceiling. `offer_model.md` has the argument.

## Confidence and abstention

Every output is a range plus a confidence label. `Low` confidence is a valid, publishable result. A single point estimate with no range is a defect and must fail validation.

An LLM may explain a comp, a repair scope, or a sensitivity. It may not create a sale, adjust a number, or resolve a conflict between sources.

## Calibration

`exit_models.yaml` parameters (`target_profit_percent_of_arv`, `uncertainty_reserve_percent`, buyer return thresholds) start as conservative policy defaults. They are replaced with market-observed values only after Stage 18 has enough closed and failed outcomes, through a reviewed version bump — never by an in-run adjustment.
