# Failure Modes and Controls

Each row names a way this system can fail, the control that prevents it, and where
that control actually lives. A control with no implementation column is an
intention, not a control.

## Source and data

| Failure | Control | Implemented in |
|---|---|---|
| Portal or Actor blocks, CAPTCHAs, or fails | Do not evade. Reconcile the run, quarantine partial output, reduce or disable the connector, move to the registered fallback or manual research | `runbooks/apify_actor_failure.md`, `source_terms_change.md` |
| Actor identity or schema changes | Re-fetch details, fingerprint, fail contract tests, quarantine, update the adapter only through review | `engine/validation/contract_tests.py`, `runbooks/apify_schema_drift.md` |
| Apify dataset expires before capture | A run is not complete until a private raw snapshot is count- and hash-verified | `source_runs.complete_requires_verified_snapshot` (DDL) |
| Run exceeds spend | API charge cap, per-market daily and monthly budgets, no automatic retry, source kill switch | `source_gate.check_budget`, `runtime_policy.yaml` |
| The same property arrives from five sources | Canonical parcel/address entity with source lineage preserved and merge review | `core.source_assertions`, `engine/resolution/` |
| Scraped sold record is wrong or stale | Treat as a comp candidate, preserve disagreement, corroborate under market policy, reduce confidence or stop | `comp_policy.yaml:corroboration`, `core.sold_candidates` |
| Restricted media reaches a disposition packet | Dropped at the adapter before canonical storage; the renderer refuses assets without a rights record | `source_gate.filter_fields`, registry drop lists |
| Geographic leakage | Footprint containment on every property, empty footprint includes nothing | `market_gate._check_geography` |

## Identity and underwriting

| Failure | Control | Implemented in |
|---|---|---|
| Two units merged into one property | Unit number in the matching key; a unit conflict never merges; asymmetry is held for review | `engine/resolution/entity_resolution.py` |
| Wrong owner or contact | Owner identity and contact candidate are separate records with right-party confidence | `pii.owners` vs `pii.contact_candidates` |
| LLM invents a comp or price | The engine queries only captured source records; math is deterministic; a hypothesis cannot become a calculation input | `provenance.require_usable`, `engine/underwriting/` |
| Adjustment arithmetic rescues a bad comp set | Net, gross, and single-adjustment ceilings; at the ceiling the comp is excluded | `comps._apply_adjustments` |
| A screening band or per-sqft band supports an offer beyond its power | Structurally separate estimate kinds. Only a component scope may be binding; a screening band backs no offer at all; a per-sqft initial offer is stored only with the inspection window that makes it correctable | `repair_estimates.only_component_scope_can_be_binding`, `screening_band_backs_no_offer`, `sqft_initial_offer_records_its_window` (DDL) |
| Uncalibrated cost book prices a real deal | Placeholder costs block binding offers until the local index is approved | `estimate_repair`, `repair_model.yaml` |
| Underwriting only works in the base case | Combined-downside sensitivity is an approval gate | `exit_models.yaml:approval_gates` |
| Assignment fee inflates the contract price | The fee is a residual after buyer economics | `exits._wholesaler_side` |
| High discount, no buyer | Buyer-first liquidity gate; a DRY cell leaves the sourcing queue | `buyer_liquidity.dry_cell_blocks_sourcing` (DDL) |
| Unstated market regime prices at the baseline | Null blocks the offer rule with `ECONOMICS.MARKET_REGIME_UNSET`; there is no fallback to 0.70. A per-deal override may only lower the factor, and only with a recorded approval id | `offer_model.resolve_discount_factor`, `offer_model.yaml:discount_factor` |
| Buyer floor tested at the seller's price | The pressure test runs at `gross_base - repairs`, the buyer's price. Testing at the seller's price credits the buyer with the assignment fee as margin they never receive — half the floor on a $15,000 fee | `offer_model.compute_offer` step 5, `stages/11_final_underwriting_offer_strategy/CONTEXT.md` |
| The rule offer outruns real cash-buyer bids | A rule ceiling more than 15% above the base-case buyer ceiling is recorded as `ECONOMICS.OFFER_ABOVE_STRESS_CEILING` on the artifact an approver reads. `offer_discrepancy_control` then gates final underwriting on a verified buyer in the price band, a buy-box cell that is not dry, and an acquisitions-lead comp review above $250,000. It fails closed: an unestablished fact blocks with `BUYER_LIQUIDITY.DRY_CELL` rather than passing, and the artifact distinguishes `BLOCKED` (checked, no buyers) from `NOT_EVALUATED` (nobody checked) | `exits.analyze_exits` divergence check, `offer_model.evaluate_offer_discrepancy_control`, `offer_model.require_offer_deliverable` at stage 12, `buyer_liquidity.buyer_pool_for_offer` for the evidence, `offer_model.yaml:offer_discrepancy_control` |

## Compliance and outreach

| Failure | Control | Implemented in |
|---|---|---|
| Agent makes prohibited contact | Eligibility decision required at send time; the send service rejects a missing or expired token | `engine/compliance/eligibility.py` |
| A queued message sends after an opt-out | Re-verification at dispatch, not at queue time | `verify_at_send_time` |
| Suppression lost when contact data is deleted | Suppression stores hashed identifiers, has no cascading FK, no delete grant, and is excluded from every retention view | `core.suppressions`, `retention.sql` |
| Retry sends the message twice | Deterministic idempotency key including the draft hash; unique constraint | `core.idempotency_keys`, `orchestration/idempotency.md` |
| Model edits a legal clause | Fill-only field map; clause hash diff; human and legal approval | `contracts/clause_protection_policy.md`, `field_map.yaml` |
| Wholesaler markets property as owner | Ownership representation requires title | `dispositions.ownership_claim_requires_title` (DDL) |
| Seller says stop | Immediate entity-wide suppression before any other work; `DO_NOT_CONTACT` is absorbing | `runbooks/opt_out_handling.md`, transition trigger |
| Protected class or proxy reaches targeting | Prohibited-feature policy; build-blocking; quarterly distribution review | `signals/prohibited_features.md`, `federal/fair_housing.md` |
| Creative-finance structure executed rather than routed | Detection only: `execution_enabled` is false, the action is `EMIT_CANDIDATE_AND_ROUTE_TO_HUMAN`, and quoting a rate, term, balloon, or payment is a prohibited act. Execution unlocks per state through a counsel-certified lane | `offer_model.yaml:creative_finance_pivot`, `exit_models.yaml:global_rules.prohibited_structures`, `tests/test_workspace_integrity.py` |
| Recording without consent | Consent regime unresolved blocks; `no_recording_without_permission` constraint | `eligibility.py`, `core.conversations` (DDL) |

## Transaction

| Failure | Control | Implemented in |
|---|---|---|
| Contract deadline missed | Durable timers, owner roles, warning windows sized to the action, escalation | `core.deadlines`, `runbooks/missed_deadline.md` |
| Title issue discovered late | Title opens immediately on acceptance; diligence gates disposition | Stage 13 → 14 ordering, `due_diligence.sufficient_for_truthful_marketing` |
| Buyer retrades or fails | Performance scoring, deposit and funding verification, mandatory backups | `buyers/performance_scoring.yaml`, `runbooks/buyer_failure_or_retrade.md` |
| Fake proof of funds | The platform never generates one; issuer verification required; requests suspend the buyer | `security/document_integrity.md`, `never_granted` |
| Wire fraud | No AI-generated wire details; change lock; independently obtained callback number; two-person approval | `security/wire_and_settlement_controls.md`, `closings` constraints |
| Settlement approved by a model | `approved_by_human` required; the platform reconciles and flags only | `settlement_reconciliation.schema.json` |

## Platform

| Failure | Control | Implemented in |
|---|---|---|
| Prompt injection in a listing, email, or PDF | External content is data; wrapped; tool access comes only from the stage contract | `prompts/untrusted_content_wrapper.md`, `tool_allowlist.yaml` |
| Agent calls a tool it should not have | Per-stage allowlist; `never_granted` wins over everything; refusals logged | `engine/policy/tool_allowlist.py` |
| Model writes a deal state | No state-writing tool exists; a database trigger validates every transition | `core.validate_deal_transition()` |
| Self-approval | Separation-of-duties constraints and the approval matrix | `market_activations` CHECK, `security/access_control.md` |
| Audit record altered | Append-only triggers, revoked grants, hash chain, sequence uniqueness | `audit.reject_mutation()` |
| A model upgrade ships on vibes | Stage regression suite required; safety metrics are not tradeable | `runbooks/model_regression.md` |
| Recurring human correction never improves the system | Stage 18 change proposals targeting the specific file, with evidence and regression requirements | `postmortem.schema.json`, `core.source_change_proposals` |
| Configuration edited without re-activation | Configuration hash bound to the activation record; mismatch blocks | `market_gate.check_market` |
| A gate exists in the config with no implementation | An unimplemented gate blocks rather than passes | `score_deal` |

## The general principle

Where a rule can be expressed as a type constraint, a database constraint, or an
absent capability, it is — because those cannot be forgotten in a code path or
talked around under deadline pressure. Documentation and model discipline are the
second and third layers, never the first.

`data_model/notes.md` lists the constraints that encode policy directly.
