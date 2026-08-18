# Hybrid ICM + Durable Execution — Apify Edition

## Control plane

- ICM/Git holds the target-market schema/configuration, Actor/source registry, stage contracts, prompts, policies, field/retention rules, schemas, adapters, templates, tests, and runbooks.
- Numbered stages define cognitive and review boundaries; Layer 3 references remain stable and Layer 4 artifacts are per-run.

## Execution plane

- A durable workflow engine coordinates source schedules/runs, waits, retries, timers, approvals, deal workflows, cancellations, and recovery.
- PostgreSQL stores canonical market, source, Actor/task/run, property assertion, opportunity, contact, buyer, offer, contract, and transaction state.
- Private object storage preserves raw Actor inputs/datasets, documents, media, and generated reports by immutable hash.
- Append-only audit records every external action, policy/configuration/model/adapter version, approval, override, and state transition.

## Apify boundary

- Production uses saved Actor Tasks or explicitly approved Actor inputs through the asynchronous REST API/official client.
- Scoped MCP is an operator/research interface for discovery, details, bounded tests, output/log inspection, and debugging.
- Stage 01 alone receives Apify execution capability. Downstream stages receive canonical records and evidence references.
- Every run is bound to one approved market, source, purpose, task/build/schema/adapter, cost ceiling, retention policy, and idempotency key.
- A successful provider status is not sufficient: the system must snapshot, hash, contract-test, field-filter, quality-test, and promote the run.

## Failure isolation

- `SOURCE_HOLD`: transient provider/source freshness problem.
- `QUARANTINED`: schema/quality/rights/identity uncertainty; no downstream promotion.
- `MARKET_SUSPENDED`: critical policy/source/buyer/title assumption expired or failed.
- Fallbacks are explicit source-purpose pairs, never arbitrary substitute scrapers.
