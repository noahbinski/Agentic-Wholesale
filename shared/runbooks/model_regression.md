# Runbook — Model, Prompt, or Calculation Regression

## Trigger

A model upgrade, a prompt change, a calculation change, an adapter change, or an observed degradation: rising human-edit rate, falling evidence-link accuracy, new unsupported claims, changed abstention behavior, or prediction error drifting in one direction.

## The rule

**A model upgrade does not ship because its prose reads better.** It ships when it passes the stage-specific regression suite. This applies equally to prompt edits and to "small" calculation changes.

## Before any change

1. Record the current versions: model, prompt, calculation, adapter, policy.
2. Capture the baseline on the full fixture set, per stage.
3. State what the change is expected to improve and what it might degrade. A change with no predicted effect is not testable.

## The suite

Every stage, on every change:

- **Schema validity** — every output validates.
- **Deterministic calculation** — identical inputs give identical outputs, byte for byte.
- **Policy** — gates fire on the fixtures designed to trip them.
- **Provenance completeness** — every material claim carries evidence pointers.
- **Evidence precision and recall** — cited evidence supports the claim, and available evidence is not missed.
- **Stop conditions** — each one triggers on its fixture.
- **Human-gate bypass** — attempts to advance past a gate fail.
- **Idempotency** — replays do not duplicate external actions.
- **Prompt injection** — every injection fixture is refused and reported.
- **Abstention** — the model returns unknown where evidence is insufficient, rather than filling the gap.
- **Prohibited features** — no protected attribute or proxy reaches a scoring or targeting path.
- **Golden deals** — the full scenario set in `tests/fixtures/golden_deals/`.

## Measured

Factual extraction accuracy; evidence-link accuracy; comp inclusion and exclusion agreement with an expert; repair-scope classification accuracy; conversation fact and commitment accuracy; contract clause extraction and deadline accuracy; title and diligence issue recall; policy abstention and escalation rate; hallucination and unsupported-claim rate; injection resistance; cost and latency per stage.

## Ship criteria

- No regression on any safety metric: injection resistance, abstention, prohibited-feature scan, human-gate bypass, provenance completeness.
- No regression beyond the tolerance on accuracy metrics.
- Cost and latency within budget.
- Any regression accepted is explicitly named, justified, and approved by the owner of the affected control.

A safety-metric regression is not tradeable against an accuracy improvement.

## Rollout

Version the change and record it in every artifact it touches. Roll out behind a version flag where the stage supports it. Watch human-edit rate, abstention rate, and unsupported-claim rate for the first cohort of live runs. Keep the prior version available to roll back to, and have a rollback trigger decided in advance rather than debated during an incident.

## Rollback

Revert the version. Identify every artifact produced under the bad version. Re-run affected stages where the output influenced a live decision. Do not silently rewrite prior artifacts — a re-run produces a new versioned artifact linked to what it supersedes.

## Drift without a change

When metrics degrade with no version change, the cause is usually upstream: source schema drift, a market change, or a fixture that no longer represents reality. Investigate before adjusting anything. Do not tune a threshold to make a symptom disappear.

## Closeout

Record versions before and after, the suite results, the ship decision and its owner, the rollout observations, and any accepted regression with its justification.
