# Apify Control Plane

This folder defines which Actors may be discovered, tested, and promoted; how runs are executed; what each source may be used for; and how schema/cost/retention failures stop the pipeline.

## Production path

1. Generate Actor input from approved `target_market.yaml` plus a reviewed task template.
2. Start through the REST API or official client using bearer-token authentication.
3. Record an internal idempotency key, input hash, Actor/task/build, risk profile, and caps.
4. Wait by webhook or polling.
5. Retrieve all dataset pages from `defaultDatasetId`.
6. Persist the exact input and raw dataset in private object storage.
7. Verify count/hash, fingerprint schema, run contract tests, then normalize.
8. Quarantine drift or anomalies. Never silently adapt production mappings.

## MCP path

MCP is for discovery, details, bounded experiments, output/log inspection, and incident response. Production agents should receive an explicit small tool set. A discovered Actor remains disabled until human promotion.

## Files

- `actors.yaml`: seed Actor identities and promotion state.
- `runtime_policy.yaml`: execution, timeout, retry, cost, storage, and tool rules.
- `source_risk_profiles.yaml`: Tier A–D treatment.
- `task_templates/`: versioned input templates; placeholders must be materialized from target-market configuration.
- `schema_snapshots/`: approved input/output schema fingerprints and samples.
- `mcp.example.json`: secret-free client configuration examples.
