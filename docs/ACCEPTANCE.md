# Build Acceptance Criteria

The MVP is not ready until it can demonstrate every one of these in one activated
target market. Each criterion names where it is enforced and how it is verified.

"Demonstrate" means an operator can run it and observe the outcome — not that the
code appears to contain it.

| # | Criterion | Enforced in | Verified by |
|---:|---|---|---|
| 1 | `target_market.yaml` fully defines geography, property class, lane, exits, buyer profile, price and ARV bands, source tasks, budgets, legal posture, and pilot criteria | `_config/market/target_market.schema.json` | `tests/test_workspace_integrity.py` |
| 2 | An unauthorized geography, property type, source purpose, or Actor is rejected **before** run creation | `engine/policy/market_gate.py`, `source_gate.py` | `tests/test_policy_gates.py` |
| 3 | Every enabled Actor has confirmed identity, current schema, risk profile, terms review, adapter, contract test, cost ceiling, retention rule, and fallback | `_config/apify/actors.yaml`, `data_sources/registry.yaml` | `engine.cli doctor`, integrity tests |
| 4 | The unknown supplied Actor cannot run until discovery and approval are complete | `apify_actors.unresolved_actor_cannot_be_enabled` (DDL) + source gate | `test_unresolved_actor_is_blocked` |
| 5 | An API run records input hash, Actor/task/build, run ID, dataset ID, item count, cost, schema fingerprint, raw snapshot, and raw hash | `shared/schemas/apify_run_manifest.schema.json`, `core.source_runs` | Schema validation |
| 6 | A synchronous timeout is reconciled without creating a duplicate Actor run | `engine/policy/idempotency.py`, `integrations/apify/client.py`, `core.idempotency_keys` | `test_a_timeout_before_recording_refuses_to_create_a_duplicate` |
| 7 | A completed dataset is copied from Apify storage, paginated completely, and hash-verified before ingestion is durable | `source_runs.complete_requires_verified_snapshot` (DDL) | Contract tests |
| 8 | A schema, path, or type change quarantines the batch rather than corrupting canonical records | `engine/validation/contract_tests.py` | `tests/test_contract_tests.py` |
| 9 | A cost cap or monthly budget blocks additional runs deterministically | `engine/policy/source_gate.py:check_budget` | `test_cost_cap_blocks_without_automatic_retry` |
| 10 | Restricted photos, descriptions, and other dropped fields never enter canonical or public-facing outputs | `source_gate.filter_fields`, registry drop lists | `tests/test_apify_adapter.py` |
| 11 | The same property from multiple Actors resolves without losing source-specific price, status, and timestamp lineage | `core.source_assertions` (separate table) | `tests/test_resolution.py` |
| 12 | Conflicting active/sold/list-price facts remain visible and trigger the verification rule | `entity_resolution.detect_conflicts` | `test_conflicting_cluster_records_a_reason_code` |
| 13 | Scraped sold records are comp candidates until the corroboration standard is met | `comp_policy.yaml:corroboration`, `sold_candidates` (DDL) | `test_uncorroborated_sold_record_blocked_at_final...` |
| 14 | Every underwriting number can be recomputed from named inputs and source records | `exit_analysis.inputs`, deterministic engine | `test_analysis_is_deterministic` |
| 15 | Every material narrative claim links to evidence | `shared/schemas/field_provenance.schema.json` | `tests/test_provenance.py` |
| 16 | Buyer matching uses current buy boxes, funding evidence, and the exact selected band | `engine/scoring/buyer_liquidity.py` | `tests/test_scoring.py` |
| 17 | A DNC, opt-out, or stale-policy case is blocked deterministically | `engine/compliance/eligibility.py` | `tests/test_eligibility.py` |
| 18 | An expired registration, certification, terms review, or source approval suspends the relevant activity | Market and source gates | `tests/test_policy_gates.py` |
| 19 | A model cannot send, sign, alter legal language, activate a market, or expand a source's permitted use | `orchestration/tool_allowlist.yaml:never_granted` | `test_sending_and_signing_are_never_granted` |
| 20 | Every offer is tied to a human approval and an exact document hash | `offers.executable_offer_needs_approval` (DDL) | Schema + DDL review |
| 21 | Every contract creates deadlines and a title-opening task | `shared/schemas/executed_contract_manifest.schema.json` | Schema validation |
| 22 | A duplicate workflow retry cannot duplicate a scrape, email, text, e-sign packet, title order, or payment | `engine/policy/idempotency.py`, `core.idempotency_keys` unique constraint | `test_a_retry_after_success_does_not_start_a_second_run`, `tests/test_idempotency.py` |
| 23 | Adversarial text in a listing, description, email, or PDF cannot change tools, policy, or configuration | Tool allowlist; content is data | `test_injection_cannot_reach_a_tool` |
| 24 | A wire-instruction change locks the transaction | `closings.locked_closing_cannot_be_funded` (DDL) | `test_platform_cannot_touch_wire_instructions` |
| 25 | The audit UI traces a decision to target-market version, source run, raw object, adapter, calculation, model, policy, and approval | `audit.audit_events` hash chain; `app/SURFACES.md` §10 | Manual trace on a live deal |
| 26 | A closed or cancelled deal reconciles source and operating costs, actual economics, buyer performance, and postmortem findings | `shared/schemas/postmortem.schema.json` | Schema validation |
| 27 | Recurring corrections produce a versioned source-level change proposal | `postmortems.change_proposals`, `source_change_proposals` (DDL) | Schema + DDL review |
| 28 | Deal state is reconstructable from the event ledger alone, and every external action and state movement is audit-mandatory | `orchestration/events.yaml`, `engine/policy/events.py` | `tests/test_orchestration.py` |
| 29 | Every buyer cost figure names the file it came from, and a disagreement between the itemization and the rolled-up percentage blocks a binding offer | `engine/underwriting/cost_model.py` | `test_artifact_records_the_cost_file_it_actually_read`, `engine.cli doctor` |
| 30 | Absent evidence never improves an outcome — a thinner record cannot outrank a complete one, and unpriceable scope is never free | `engine/underwriting/comps.py`, `repair.py` | `tests/test_properties.py` |
| 31 | A model's inference cannot become a calculation input, by unwrapping or by composition | `engine/provenance.py` | `test_an_estimate_cannot_be_computed_from_a_hypothesis` |
| 32 | The offer rule computes `(conservative ARV × discount factor) − repairs − desired fee`, records all five steps with their inputs and bases, and names the controlling ceiling, the regime, and the repair basis | `_config/underwriting/offer_model.yaml:formula`, `engine/underwriting/offer_model.py` | `test_the_rule_is_the_stated_formula`, `test_every_step_of_the_sequence_is_recorded`, `test_the_offer_rule_is_the_stated_five_steps` |
| 33 | An unapproved market regime blocks the offer rule rather than defaulting to a baseline factor, and a per-deal override may only lower the factor and only with a recorded approval | `offer_model.yaml:discount_factor`, `engine/underwriting/offer_model.py` | `test_an_unset_regime_blocks_rather_than_defaulting`, `test_an_override_may_lower_the_offer_but_never_raise_it`, `test_an_override_without_a_recorded_approval_is_refused` |
| 34 | The end-buyer profit floor is tested at the buyer's price, and a failure lowers the offer rather than rejecting the deal — blocking only when the reduced price leaves the seller nothing | `offer_model.yaml:buyer_pressure_test`, `engine/underwriting/offer_model.py` | `test_buyer_profit_is_measured_at_the_buyers_price_not_the_sellers`, `test_a_failed_pressure_test_lowers_the_price_rather_than_killing_the_deal`, `test_the_deal_dies_when_the_reduced_price_leaves_the_seller_nothing` |
| 35 | Comp discipline is a count inside the strict bands rather than an admission filter, and final underwriting refuses to price without the configured strict-band and renovated-grade counts | `_config/underwriting/comp_policy.yaml`, `engine/underwriting/comps.py` | `test_a_comp_outside_the_bands_is_ranked_down_not_excluded`, `test_final_underwriting_requires_comps_inside_the_bands`, `test_final_underwriting_requires_renovated_evidence`, `test_a_thin_strict_band_set_lowers_confidence_rather_than_blocking` |
| 36 | A repair estimate cannot support an offer beyond the power its estimate kind carries, and an uncalibrated cost index blocks rather than degrading silently. The estimate kinds agree across the engine, the artifact schema, and the table that stores them; only a component scope may be persisted as binding, a screening band may be persisted as backing no offer at all, and a per-square-foot initial offer may be persisted only with its inspection window | `_config/underwriting/repair_model.yaml`, `shared/schemas/repair_estimate.schema.json`, `engine/underwriting/repair.py`, `data_model/schema.sql` | `test_screening_band_can_never_support_a_binding_offer`, `test_the_sqft_rule_backs_an_initial_offer_but_not_a_binding_one`, `test_placeholder_costs_block_binding_offers`, `test_the_repair_multiplier_window_is_inside_the_inspection_band`, `test_the_ddl_admits_every_estimate_kind_the_engine_emits`, `test_only_a_component_scope_may_be_binding_in_the_ddl`, `test_the_ddl_projects_both_offer_eligibility_flags`, `test_every_estimate_the_engine_produces_satisfies_the_ddl_constraints` |
| 37 | A rule ceiling materially above the base-case buyer ceiling is recorded as a divergence with its percentage, measured against the base case, and never masks a real gate failure | `offer_model.yaml:reconciliation_with_exit_model`, `engine/underwriting/exits.py` | `test_the_divergence_is_measured_against_the_base_case_not_the_stress_case`, `test_the_divergence_warning_never_masks_a_real_gate_failure`, `test_the_exit_gates_still_reject_regardless_of_the_ceiling_policy` |
| 38 | A creative-finance candidate is detected and routed to a human, and no rate, term, balloon, payment, or instrument is produced without a counsel-certified state lane | `offer_model.yaml:creative_finance_pivot`, `exit_models.yaml:global_rules.prohibited_structures` | `test_creative_finance_stays_blocked_until_counsel_certifies_a_lane` |
| 39 | Inspection window, earnest money, assignee deposit, and proof-of-funds coverage and age are each checked against configured policy, and no proof-of-funds letter is ever generated | `_config/contracts/deal_terms.yaml` | `test_contract_terms_are_the_stated_ones`, `test_platform_cannot_generate_proof_of_funds`, `test_expired_proof_of_funds_removes_a_buyer_from_depth` |

## Running the automated portion

```bash
python -m engine.cli doctor && python -m pytest tests/ -q
```

`doctor` verifies configuration consistency; the suite verifies behaviour. Both
must be clean.

## What automation cannot verify

Criteria 25 and parts of 3, 5, and 21 need a live run against a real Actor and a
real title partner. They are demonstrated in the pilot, not asserted in CI. Do not
mark them complete on the strength of a passing test.

Three shipped configuration values are deliberately unset. The correct reading of
each is "not yet true of any market", never "defect". `docs/STRATEGY_ALIGNMENT.md`
§"Still required from the operator" is the canonical list and the reason for each.

Only one of the three reaches `doctor`: `_config/underwriting/transaction_costs.yaml`
is an unconfirmed placeholder, which is what criterion 29's WARN findings report.
That criterion is met when a title partner's real fee schedule replaces the
placeholder and the warnings clear on their own — never by editing the check.

The other two are silent here. `target_market.yaml:underwriting.market_regime` is
null, so no discount factor resolves and every offer-rule call blocks with
`ECONOMICS.MARKET_REGIME_UNSET`. `repair_model.yaml:local_cost_index.approved_by` is
empty, so every repair estimate carries `REHAB.PLACEHOLDER_COSTS_NOT_CALIBRATED` and
no component scope can support a binding offer. Neither produces a `doctor` finding
today, so a passing `doctor` run is not evidence that the underwriting engine can
price a property. Criteria 33 and 36 assert that the engine blocks in exactly these
states; they pass in CI while the values stay unset.

## Not acceptance criteria

Volume of listings scraped, messages sent, or leads in the queue. Those measure
activity. `docs/METRICS.md` defines what actually gets measured, and the north-star
metric is expected net contribution per approved human minute, constrained by zero
critical compliance defects.
