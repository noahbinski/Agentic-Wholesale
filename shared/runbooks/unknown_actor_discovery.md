# Runbook — Unknown Apify Actor Discovery

Use this for Actor `oK6j2USS803j7db5K` or any Actor whose public identity/schema cannot be verified.

1. Fetch Actor details through authenticated Apify Actor detail API or scoped MCP `fetch-actor-details`.
2. Record canonical username/name, owner, description, current version/build, pricing, input schema, output/storage behavior, permissions, and update history.
3. Do not run it merely to learn what it is unless a bounded discovery run is separately approved.
4. Review the underlying source site and intended data use.
5. Save schema snapshots and capped sample results.
6. Assign a source-risk tier and explicit purposes/prohibited uses.
7. Build a source-specific adapter and golden fixture tests.
8. Complete cost/quality bakeoff and human approval.
9. Until all steps pass, keep `status: UNRESOLVED`, `risk_tier: D`, and production disabled.

Never infer an Actor's identity from its ID, URL slug, output resemblance, or another actor's documentation.
