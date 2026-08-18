# Stage 01 — Apify and External Source Ingestion: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/apify/` — actors, runtime policy, task templates, schema snapshots
- `_config/data_sources/registry.yaml` — purpose, rights, fields, retention, fallback
- `shared/schemas/apify_run_manifest.schema.json`, `source_record.schema.json`
- `integrations/apify/` — client, adapters, webhook contract
- `engine/policy/source_gate.py`, `engine/validation/contract_tests.py`

## What belongs here

Per-Actor field contracts, bakeoff notes, quarantine investigations, and cost
observations. Approved schema snapshots live in `_config/apify/schema_snapshots/`;
what belongs here is the reasoning that produced them.

## Stage-local aids

**Pre-run checklist.** All of these are enforced in code; the list is for the
operator reviewing a new task:

- [ ] Market `APPROVED` and configuration hash matches the activation record
- [ ] Actor resolved, production-enabled, build pinned or recorded
- [ ] Source registry permits this purpose, today, with an unexpired terms review
- [ ] Input materialized from `target_market.yaml` — no hand-edited geography or URL
- [ ] Item, charge, timeout, and memory caps present
- [ ] Idempotency key generated and persisted **before** the external call
- [ ] Input SHA-256 recorded before the run starts

**On a timeout.** Reconcile by Apify run ID before doing anything else. A timed-out
HTTP request has an unknown outcome, never a failed one. Retrying blindly creates a
duplicate run and a duplicate charge.

**On any block, CAPTCHA, or auth wall.** Stop. Record it. Route to the source owner.
Never design around it — see `shared/runbooks/source_terms_change.md`.
