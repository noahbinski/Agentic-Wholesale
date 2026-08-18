# Layer 2 — 01 Apify and External Source Ingestion

## Objective

Execute only approved, market-scoped data runs; immediately preserve immutable evidence; enforce source purpose/risk/field/retention/cost/schema policy; and emit preliminary source records for Stage 02 without claiming they are verified facts.

## Inputs

### Layer 3 — stable references

- `../../_config/market/target_market.yaml`
- `../../_config/apify/actors.yaml`
- `../../_config/apify/runtime_policy.yaml`
- `../../_config/apify/source_risk_profiles.yaml`
- `../../_config/apify/task_templates/`
- `../../_config/apify/schema_snapshots/`
- `../../_config/data_sources/registry.yaml`
- `../../shared/schemas/apify_run_manifest.schema.json`
- `../../shared/schemas/source_record.schema.json`
- `../../integrations/apify/`
- `./references/README.md` — per-Actor field contracts, bakeoff notes, and quarantine investigations

### Layer 4 — working artifacts

- active market activation and hashes;
- approved source-run request containing market, source, Actor/task, purpose, geography, filters, cadence, item/cost/time caps, configuration hash, approval token, and idempotency key;
- current Actor details/build/schema where discovery or revalidation is required;
- provider run/webhook/poll response and dataset output.

## Deterministic Process

### Preflight

1. Validate active market and exact configuration hash.
2. Resolve Actor ID to one active registry entry; `oK6j2USS803j7db5K` is blocked until discovered and approved.
3. Validate market, purpose, source-risk acceptance, terms/review dates, field allowlist, retention, display/redistribution/contact-use restrictions, adapter, schema snapshot, fallback, and operator approval.
4. Materialize the saved Task/template from approved target-market parameters; reject arbitrary geography or unreviewed URLs.
5. Enforce per-run/daily/monthly item, compute, total-charge, timeout, concurrency, and cadence ceilings.
6. Produce and persist input SHA-256 and run-intent record before any external call.

### Execution

7. For production, start the approved Actor/Task asynchronously through the API/official client. Store Actor/task/build/run IDs before waiting.
8. Reconcile existing run state before every retry. Use webhook or bounded polling; never hold a synchronous agent tool call open for a long production run.
9. On success, obtain the default dataset ID and immediately stream all pages to private object storage.
10. Count and hash the raw snapshot; preserve provider metadata, logs/reference, timing, usage/cost, task/build, exact input, and terms/registry versions.
11. Compute schema fingerprint and run contract tests before normalization.
12. Apply the named source-specific adapter and field policy. Preserve rejected items and reasons.
13. Emit source records with preliminary/unverified status and an Apify run manifest.

### MCP use

Scoped MCP is permitted for Actor discovery/details, bounded sample calls, current schema inspection, output/log retrieval, and incident diagnosis. It is not the default recurring production scheduler and must not expose unrelated Actors or unrestricted call tools to downstream stages.

## Agent Process

- Inspect bounded samples and logs for anomalies, missing coverage, suspicious status/price semantics, and potential schema drift.
- Explain source limitations and recommend quarantine/fallback/escalation; never design access-control evasion.
- Classify fields as discovery facts, comp candidates, media/creative content, contact data, or unsupported values for deterministic policy enforcement.

## Outputs

- `source_run_intent.json`
- `apify_run_manifest.json`
- immutable raw dataset object and SHA-256
- `source_records.jsonl`
- `rejected_items.jsonl`
- `schema_and_quality_report.json`
- `cost_and_coverage_report.json`
- `ingestion_quality_report.json`
- `stage_result.json`

## Verify

- Provider item count, local/object count, pagination, and hashes reconcile.
- Run/Actor/task/build/input/dataset/market/purpose identities are complete.
- Observed schema matches the approved fingerprint/contract.
- No prohibited field was promoted; retained raw content follows the approved retention tier.
- Every canonical candidate links to the exact raw item/evidence path.
- Duplicate-run and duplicate-item controls pass.
- Coverage, null, duplicate, out-of-market, error, and cost rates are within thresholds.
- Sold records are labeled comp candidates, not verified sale facts.

## Stop Conditions

- Market inactive or hash mismatch.
- Actor/source/task/purpose not approved, expired, suspended, Tier D, unresolved, or outside geography.
- Source terms/risk/downstream use not approved.
- CAPTCHA, authentication/access barrier, source block, or request for circumvention appears.
- Budget, cadence, concurrency, item, timeout, or total-charge cap reached.
- Run failure cannot be safely reconciled.
- Dataset unavailable before durable snapshot.
- Schema fingerprint/contract, adapter, count/hash, or quality checks fail.
- Unexpected contact/media/creative content cannot be safely minimized.

Return `blocked`, `quarantined`, or `needs_human`; do not promote partial or ambiguous output.

## Human Gate

Source owner approves new Actors/tasks/builds/schemas/adapters, new market-purpose pairs, rights/risk changes, cap increases, fallback activation outside policy, and quarantined-run release.

## Allowed Tools

Approved Apify API/official client or narrowly scoped MCP; object storage; schema validators; hashing; deterministic adapters; source/market registry reads; audit/event writes.

## Prohibited Actions

- General-purpose “run any Actor” behavior.
- CAPTCHA/access-control bypass, deceptive identity, credential misuse, or rotating around blocks.
- Treating portal output as permission to contact, publicize, resell, or reuse media/descriptions.
- Silently mapping changed fields or overwriting source-specific statuses/prices.
- Outreach, offers, contracts, legal conclusions, or money movement.

## Retry / SLA / Escalation

Retry only approved transient provider failures with bounded backoff and idempotent reconciliation. Do not automatically retry authorization, policy, budget, schema, quality, or human-decision failures. Immediately snapshot successful datasets; escalate critical-source freshness gaps according to the market runbook.

## Output location

Local development: `output/`. Production: PostgreSQL run/source records plus private raw-object references and append-only audit events.
