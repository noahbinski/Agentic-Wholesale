# Deterministic Engine

Everything here is deterministic: same inputs, same outputs, byte for byte. No module calls a model. The orchestrating agent explains what these modules compute; it never supplies a value to one.

## The division

**Deterministic software owns** retrieval, normalization, deduplication, every calculation, policy and eligibility evaluation, scheduling, state transitions, document rendering, and sending.

**The model owns** unstructured extraction, evidence-linked summary, scenario explanation, draft preparation, exception triage, and discrepancy detection.

A number produced by a model is a hypothesis. It can be displayed with its evidence; it cannot become an input to anything in this package. `provenance.require_usable()` enforces that boundary at the point of use, and `Fact.computed()` enforces it at the point of composition — a hypothesis cannot be folded into an estimate and thereby laundered into a usable value. To derive a number from an inference for display, `Fact.derived_hypothesis()` keeps it a hypothesis.

## Modules

| Module | Responsibility |
|---|---|
| `config` | Loads and caches Layer 3 YAML. `require()` treats a missing value as a block, never as "no restriction". |
| `provenance` | `Fact` — value plus status, evidence tier, source records, versions, confidence, and conflicts. |
| `errors` | `Stop` (a structured refusal) and the reason-code constants. |
| `policy.market_gate` | Market activation, configuration hash, credentials, footprint containment, asset scope. |
| `policy.source_gate` | Source authorization, purpose, terms freshness, field policy, downstream-use rights, budget. |
| `policy.tool_allowlist` | Per-stage tool grants. `never_granted` wins over everything. |
| `policy.events` | The event registry, checked against real stages and the database's own deal-state enum. |
| `policy.idempotency` | Keys for every external action, and the reserve-before-call protocol that survives a crash. |
| `resolution.address` | US address normalization and the stable matching key. |
| `resolution.entity_resolution` | Blocking, pairwise scoring, clustering, conflict detection, vocabulary mapping. |
| `underwriting.comps` | Candidate filtering with reason codes, bounded adjustment, low/base/high valuation. |
| `underwriting.repair` | Screening band and component scope, with contingency sized to evidence. |
| `underwriting.cost_model` | Buyer costs reconciled between `transaction_costs.yaml` and `exit_models.yaml`. |
| `underwriting.exits` | Buyer MAO, maximum contract price, sensitivity, approval gates. |
| `scoring.deal_score` | Hard gates then weighted features. Not a probability. |
| `scoring.buyer_liquidity` | Per-cell depth, heat levels, demand score, buyer performance. |
| `compliance.eligibility` | Signed expiring contact decisions, and send-time re-verification. |
| `validation.schema_validator` | JSON Schema validation and reason-code checking. |
| `validation.contract_tests` | Actor schema fingerprinting and the quarantine decision. |

## Design rules

**Fail closed.** A missing required value is a block. `check_review_date` treats a blank review date as expired. `evaluate_eligibility` treats every unknown field as a failure. Absence is never permission.

**Stops are successes.** `Stop` is a first-class return. Insufficient comps, a dry buyer cell, or an expired pack produce a stop with reason codes and the specific missing evidence — not a wider range and not an improvised answer.

**Collect all failures.** Gates accumulate rather than short-circuit, so an operator sees the whole picture instead of fixing one thing at a time. The one exception is `score_deal`, where the model's own ordering stops at the first gate failure by design.

**Reason codes everywhere.** Every refusal carries a code from `shared/taxonomies/reason_codes.md`. `validation.schema_validator.validate_reason_codes` checks artifacts for codes outside that list.

**Versions travel with values.** Every artifact records the policy, calculation, adapter, model, and prompt versions it consumed, so a decision can be replayed against the configuration that produced it.

## What is absent

There is no send function, no signing function, no payment function, no wire function, no state-writing function, and no arbitrary-Actor runner. Those capabilities are not disabled — they were never written. A prompt injection has nothing to reach for.

## Running it

```bash
python -m engine.cli doctor
```

`doctor` verifies every config file parses, every schema is valid and closed, no stage grants a never-granted tool, every registered event names a real emitter and a state the database accepts, the unresolved seed Actor is still blocked, no source is enabled without an approver, and the buyer cost model reconciles. Exit code 1 means a finding; 2 means the workspace could not be read.

WARN findings do not fail the run. They are the things that are honestly unresolved — an unconfirmed cost book, two cost files that disagree — and they stay visible rather than being tidied away.

```bash
python -m engine.cli check-source --source-id apify_redfin_4jJYDiYfxmj89iQh2 --purpose ACTIVE_DISCOVERY
python -m engine.cli check-tool --stage 04_signal_extraction --tool apify_start_approved_run
python -m engine.cli validate --schema comp_set.schema.json --file artifact.json
python -m engine.cli underwrite --file inputs.json --stage FINAL
```

Install with `pip install -r requirements.txt` from the repository root. Tests live in `tests/` and run with `pytest`; `tests/test_properties.py` states the engine's invariants as properties and lets Hypothesis hunt for counterexamples.

## Extending

Adding a gate means adding it to the relevant YAML **and** registering an implementation. `score_deal` blocks on a gate with no registered implementation — a gate that cannot be evaluated is not a gate that passes.

Changing a threshold is a version bump in `_config/`, plus regression evidence per `shared/runbooks/model_regression.md`. Editing a constant in this package instead is a defect: the value has one canonical home, and it is not here.
