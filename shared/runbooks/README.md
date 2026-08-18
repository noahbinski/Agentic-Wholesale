# Runbooks

Each file is a named trigger, an immediate containment step, an assessment, a response, and a closeout. They are written to be followed under pressure by whoever is on hand.

## Source and data

| Runbook | Trigger |
|---|---|
| `apify_actor_failure.md` | A run failed, aborted, timed out, or produced no usable dataset |
| `apify_schema_drift.md` | Fingerprint mismatch, missing paths, type changes, rate breaches |
| `apify_cost_overrun.md` | A run, daily, monthly, item, or charge limit reached |
| `apify_dataset_retention_loss.md` | Provider dataset expired or a snapshot is missing |
| `unknown_actor_discovery.md` | An Actor whose identity or schema is unverified |
| `source_terms_change.md` | Terms, access posture, pricing, or permitted use changed |
| `provider_outage.md` | A dependency is unavailable |

## Deal and transaction

| Runbook | Trigger |
|---|---|
| `missed_deadline.md` | A registered deadline is past due or at risk |
| `inspection_window_expiry.md` | Inspection contingency closing with no executed assignment |
| `title_defect.md` | Title exception, lien, or authority problem |
| `buyer_failure_or_retrade.md` | Buyer retrades, misses a deposit, or fails |
| `wire_fraud.md` | Wire instruction change or domain anomaly |

## Compliance and privacy

| Runbook | Trigger |
|---|---|
| `opt_out_handling.md` | Any request to stop contact |
| `duplicate_contact_prevention.md` | Duplicate-send risk |
| `data_subject_request.md` | Access, correction, deletion, or opt-out request |
| `policy_expiry.md` | Policy pack or credential expired |
| `market_suspension.md` | Any market-level dependency lapsed |

## Platform

| Runbook | Trigger |
|---|---|
| `prompt_injection.md` | Instructions embedded in external content |
| `security_incident.md` | Credential exposure, unauthorized access, control failure |
| `model_regression.md` | Model, prompt, or calculation change or degradation |

## Common shape

1. **Contain before diagnosing.** Stop the bleeding, then understand it.
2. **Preserve evidence** before cleanup. Logs, hashes, versions, and the exact artifacts.
3. **Never circumvent.** A block, CAPTCHA, or access control is a stop, never a problem to route around.
4. **Escalate rather than improvise** on legal, authority, capacity, or money-adjacent questions.
5. **Fix the mechanism, not the instance.** A correction that leaves the gap open guarantees a repeat.
6. **Close out with a record** — cause, impact, resolution — and route systemic findings to Stage 18 as versioned change proposals.
