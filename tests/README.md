# Test Strategy

No market, Actor, build, task, schema, adapter, source purpose, policy, model,
prompt, or template version ships without regression evidence.

```bash
python -m engine.cli doctor    # configuration consistency
python -m pytest tests/ -q     # behaviour
```

## Layout

| File | Covers |
|---|---|
| `conftest.py` | Shared fixtures, including an activated market for gate tests |
| `test_workspace_integrity.py` | Configs parse and are versioned; schemas valid and closed; no stage grants a never-granted tool; shipped defaults stay unactivated; documented reason codes match the engine; stage contracts have required sections |
| `test_policy_gates.py` | Market, asset-scope, source, budget, and tool-allowlist gates |
| `test_provenance.py` | The fact / hypothesis boundary, conflicts, corroboration, derivation |
| `test_resolution.py` | Address normalization, vocabulary mapping, pairwise scoring, clustering, conflicts |
| `test_underwriting.py` | Comp selection and exclusion reasons, repair evidence tiers, exit economics, sensitivity |
| `test_scoring.py` | Hard gates before weights, missing-feature policy, per-cell liquidity, buyer performance |
| `test_eligibility.py` | Every eligibility gate, channel policy, send-time re-verification, idempotency |
| `test_contract_tests.py` | Schema fingerprinting and whole-batch quarantine |
| `test_schemas.py` | **Engine output validates against the declared schemas** |
| `test_apify_adapter.py` | The ingestion path against a synthetic fixture |
| `test_golden_deals.py` | The blueprint's counsel-review scenarios |
| `test_offer_model.py` | The offer rule end to end — formula, regime resolution and blocking, lower-only overrides, repair-basis selection, the buyer pressure test at the buyer's price, reconciliation mode and its divergence warning, and downward rounding |
| `test_strategy_alignment.py` | The method's stated values, asserted against their canonical homes, plus the comp discipline acting on a real candidate set — that the strict bands rank rather than exclude and that the counts gate at final underwriting |
| `test_properties.py` | Property-based invariants over the calculation surface — more unknown never scores better, a refusal is a valid complete output, same inputs give same artifact identity |
| `test_sparse_data_flow.py` | Absent data lowers confidence and blocks the irreversible act without removing a property from the pipeline |
| `test_idempotency.py` | The five properties `orchestration/idempotency.md` promises per action kind, including that a timed-out request has an unknown — not failed — outcome |
| `test_orchestration.py` | The event registry against the rest of the workspace — emitters that exist, states the database accepts, audit classes matching what an event does, and a fillable envelope |
| `test_documentation_links.py` | Every path, runbook, schema, and test name cited in documentation resolves, and each index lists its directory's files |

## What the suite is actually protecting

**Absence is never permission.** Most tests assert that a missing, null, or
unchecked value *blocks*. `test_empty_context_blocks_on_everything` and
`test_empty_footprint_includes_nothing` are the shape of the whole suite.

**Schemas are contracts, not documentation.** `test_schemas.py` runs the real engine
and validates its actual output. A schema describing something the code does not
produce would pass a "is this valid JSON Schema" check and fail here.

**Failure is a first-class outcome.** Blocked comp sets, gate-failed scores, and
quarantined batches must still validate against their schemas and carry reason
codes.

**Quarantine is whole-batch.** `test_a_single_failure_quarantines_the_entire_batch`
exists because partial promotion is the tempting wrong answer.

**Fixtures must stay adversarial.** `test_injection_fixtures_are_detectable` and
`test_injection_payload_is_present_and_detectable` guard the *fixtures*, so an
injection payload cannot be quietly softened over time until it tests nothing.

## Golden deals

`fixtures/golden_deals/scenarios.json` holds the blueprint's scenario set: clean
assignable cash deal, nonassignable contract, registration required and unresolved,
missing pre-contract disclosure, owner-occupied rescission, equitable-interest
advertising boundary, DNC-listed owner, prior opt-out, suppression surviving data
deletion, consented inbound lead, all-party recording, probate authority ambiguity,
LLC/trust conflict, tenant occupancy, title lien, stale comps, inflated rehab, no
buyer liquidity, expired proof of funds, retrade history, duplicate provider retry,
prompt injection in remarks and in a PDF, wire-instruction change, fabricated
proof-of-funds request, schema drift, cost cap, and a protected-class proxy feature.

Twelve more come from the acquisition method's additions to blueprint 14.1 and
cover the arithmetic the method owns: an unapproved market regime, a comp set
short of the strict-band count, a comp set with no renovated sale, a screening
band and a per-square-foot estimate each offered beyond their power, two repair
bases that materially disagree, an uncalibrated cost index, a buyer pressure test
that lowers the offer and one that kills it, a rule ceiling above the base-case
buyer ceiling, an unconfirmed cost book at final underwriting, an assignee deposit
below the band, and a creative-finance trigger the system must route rather than
structure. Each drives the engine from its own fixture payload, so editing the
fixture changes what is asserted.

Every scenario names the control it exercises and the outcome required. A scenario
whose expected outcome is a block must never pass, in any configuration.

## Fixture discipline

Synthetic only. Reserved example address ranges and the `.invalid` TLD throughout.
`test_no_real_contact_data_in_fixtures` scans for anything resembling a phone
number, SSN, or consumer email address.

Never commit live PII, tokens, executed contracts, recordings, portal photographs,
creative description text, or unrestricted raw portal datasets.

## Adding tests

A new gate needs a test that it blocks *and* a test that it passes when satisfied —
a gate that always blocks is as broken as one that never does.

A new policy threshold needs a test at the boundary, not just in the middle.

A new schema needs an engine-output conformance test in `test_schemas.py`, not only
a validity check.

Before changing a model, prompt, or calculation, follow
`shared/runbooks/model_regression.md`. Safety metrics — injection resistance,
abstention, prohibited-feature scanning, human-gate bypass, provenance completeness
— are not tradeable against accuracy improvements.
