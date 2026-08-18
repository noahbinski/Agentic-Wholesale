# Apify Integration Adapter

This folder is a reference implementation for the Stage 01 deterministic service. It intentionally does not contain market selection, legal conclusions, scraping-circumvention logic, contact decisions, or an automatic “use any Actor” function.

## Responsibilities

- call only an approved Actor/task;
- use bearer-token authentication;
- enforce item, charge, timeout, build, and market-purpose controls;
- reserve an idempotency key **before** contacting the provider;
- reconcile an unresolved key rather than creating a second run;
- persist run identity before waiting;
- retrieve all dataset pages;
- create, hash, and re-verify a raw snapshot;
- emit an Apify run manifest;
- route through an explicit Actor adapter;
- quarantine schema drift or unsupported actors.

## The ordering that matters

Apify has no idempotency header, so a timed-out start request has an **unknown**
outcome — not a failed one. `start_approved_run` therefore reserves the key first
and records the run ID immediately after creation. A crash between those two points
leaves the key unresolved, and the next attempt refuses to create anything until a
human reconciles against the provider's run list.

Retrying a start request without that protocol is how one sweep becomes two paid
runs against the same input. `tests/test_idempotency.py` holds the sequence.

`gate_approved` is a parameter rather than something this module computes.
Authorization lives in `engine/policy/source_gate.py`; an execution path that grows
its own permission logic is an execution path that will eventually disagree with the
gate.

## Non-responsibilities

- deciding whether a portal's terms permit the use;
- evading CAPTCHA, blocks, authentication, or source controls;
- treating output as verified ownership or sale evidence;
- exposing photos/descriptions publicly;
- initiating outreach.

Install development dependencies with `pip install -r requirements.txt`. The
provider SDK is imported lazily, so the run protocol is testable without it.

Production replaces `InMemoryLedger` with the `core.idempotency_keys` table, local
file persistence with private object storage, and this CLI with a durable workflow
whose activities are the same keyed steps. `run_task.py` is a reference flow, not a
scheduler: its ledger is process-local, so a rerun of the script cannot reconcile
against a previous one.
