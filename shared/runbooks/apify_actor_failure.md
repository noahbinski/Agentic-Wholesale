# Runbook — Apify Actor Failure

## Trigger

An approved run is `FAILED`, `ABORTED`, `TIMED-OUT`, stuck beyond SLA, or produces no usable dataset.

## Immediate controls

1. Stop downstream promotion; keep the deal/source batch in `SOURCE_HOLD`.
2. Reconcile by Apify run ID before retrying. Never start a duplicate blindly.
3. Preserve input hash, build, task, logs, status message, cost, dataset ID, timestamps, and provider request IDs.
4. Classify: transient provider failure, bad input, source-site change/block, budget cap, schema issue, permission/policy issue, or unknown.

## Recovery

- Retry only approved transient classes with bounded exponential backoff and the same idempotency key.
- For bad input, correct the saved Task/template through review and create a new version.
- For source-site block, CAPTCHA, authentication change, or terms warning, stop. Do not design circumvention.
- Activate the registered fallback only when its purpose, market, and budget are approved.
- Notify the operator when coverage or freshness falls below the market minimum.

## Closeout

Record root cause, cost, lost coverage, fallback used, affected records, final disposition, and any source-level change proposal.
