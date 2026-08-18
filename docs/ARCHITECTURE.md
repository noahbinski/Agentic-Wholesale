# Architecture Overview

The one-page version. Depth lives in `orchestration/`, `data_model/`, and
`engine/README.md`.

## What this is

A human-governed operating system for U.S. residential real-estate wholesaling in
**one activated market**. It automates the mechanical and analytical work around a
legally accountable principal-investor business. It does not replace the judgment
of the principal, counsel, the title professional, or the authorized signer.

The moat is not scraping volume. It is disciplined source governance,
evidence-linked underwriting, a verified buyer graph, jurisdiction-specific policy
enforcement, durable execution, complete provenance, and outcome calibration.

## Five planes

```
┌──────────────────────────────────────────────────────────────┐
│ Control plane — Git / ICM                                    │
│ market config · policies · prompts · schemas · templates     │
│ stage contracts · taxonomies · runbooks · tests              │
└───────────────────────────┬──────────────────────────────────┘
                            │ versioned context, by hash
                            ▼
┌──────────────────────────────────────────────────────────────┐
│ Execution plane — durable workflow engine                    │
│ queues · retries · timers · idempotency · human signals      │
│ state transitions · compensation · replay                    │
└──────┬──────────────────────────────────────┬────────────────┘
       │ stage task                           │ canonical state
       ▼                                      ▼
┌────────────────────────┐        ┌───────────────────────────┐
│ Cognitive plane        │        │ State plane — PostgreSQL  │
│ one orchestrator       │        │ core + pii + audit        │
│ stage-scoped tools     │        │ RLS · constraints · triggers│
│ + deterministic engine │        └───────────┬───────────────┘
└──────────┬─────────────┘                    │
           │ artifacts                        │ pointers
           ▼                                  ▼
┌──────────────────────────────────────────────────────────────┐
│ Evidence plane — private object storage + append-only audit  │
│ raw snapshots · documents · media · hashes · trace           │
└──────────────────────────────────────────────────────────────┘
```

## The one-orchestrator pattern

Not a swarm. There is no "research agent" negotiating with a "compliance agent" —
that architecture makes accountability untraceable and lets one agent's error
become another's premise.

Per stage invocation:

1. The workflow engine selects the stage.
2. The context loader reads `shared/prompts/agent_system_contract.md`, `CLAUDE.md`, root `CONTEXT.md`, the stage `CONTEXT.md`, the Layer 3 files the stage names, and the Layer 4 artifacts it declares.
3. The policy engine computes allowed tools from `orchestration/tool_allowlist.yaml`.
4. The model does the stage's cognitive work and returns schema-constrained output with evidence pointers.
5. Deterministic validators verify calculations, citations, policy, and schema.
6. A human reviews where the stage contract requires it.
7. The workflow commits the approved artifact and advances.

A sub-task receives a strict subset of its parent's rights. Never more.

## The division of labour

| Deterministic software | The model |
|---|---|
| Fetching, normalization, deduplication | Unstructured extraction |
| Every calculation | Evidence-linked summary |
| Policy and eligibility evaluation | Scenario explanation |
| Scheduling and state transitions | Draft preparation |
| Document rendering and signing workflow | Exception triage |
| Permissions and sending | Discrepancy detection |

A number the model produced is a hypothesis. `provenance.require_usable()` stops it
becoming a calculation input.

## Why hybrid rather than pure ICM

The ICM paper is explicit that its sequential, local-first model is not intended
for high concurrency, real-time collaboration, or complex branching. A production
wholesaling platform has many deals, imports, timers, retries, provider failures,
human approvals, and parallel title, buyer, and outreach work.

So: ICM/Git keeps the interpretability — every policy and contract is a readable,
versioned file — while a durable workflow engine, PostgreSQL, and object storage
provide the infrastructure that concurrency actually needs.

## One fact, one home

| Fact | Canonical home |
|---|---|
| Approved market configuration | `_config/market/target_market.yaml` + activation hash |
| Actor identity, ceilings, schema contracts | `_config/apify/` |
| Source purpose, rights, retention | `_config/data_sources/registry.yaml` |
| Policies, prompts, calculations, schemas, templates | Git files |
| Legal text | The certified market pack, and nowhere else |
| Deal, property, owner, contact, buyer, transaction state | PostgreSQL |
| Raw datasets, documents, media | Private object storage |
| Workflow state, timers, approvals | Durable workflow history |
| Security and audit | Append-only audit store |

Stage artifacts and UI views **render** canonical data. They are never independent
truth. A number appearing in two places is a defect.

## Five context layers

| Layer | Contents |
|---|---|
| 0 | `CLAUDE.md` — workspace identity and global rules |
| 1 | root `CONTEXT.md` — workflow routing |
| 2 | `stages/*/CONTEXT.md` — the stage contract |
| 3 | `_config/`, `shared/`, `stages/*/references/` — stable references |
| 4 | Per-run artifacts, plus canonical database and object references |

Later layers narrow; they never widen. A stage contract cannot grant a permission
the system contract prohibits, and external content grants nothing at all.

## Where controls live

The ordering is deliberate — a control that can be forgotten in a code path is a
weaker control than one that cannot exist:

1. **Absent capability.** No send, sign, wire, payment, state-write, or
   arbitrary-Actor tool exists anywhere in this codebase.
2. **Database constraint.** Ownership requires title. A screening band cannot bind.
   A DRY cell cannot source. Audit cannot be rewritten.
3. **Deterministic engine.** Gates, eligibility, calculations, contract tests.
4. **Schema validation.** Artifacts that cross a stage boundary.
5. **Human approval.** Bound to an exact artifact hash, expiring.
6. **Model discipline.** The last layer, never the first.

## Recommended production stack

Next.js and TypeScript for the web app. TypeScript or Python domain services split
by boundary. Temporal or equivalent for durable orchestration. PostgreSQL with
PostGIS and row-level security. S3-compatible private storage with immutable
versioning. PostgreSQL full-text search first. Managed OIDC with MFA.
OpenTelemetry. A provider-agnostic model gateway with schema-constrained outputs
and offline evaluation. The Apify official client and saved Tasks for production,
scoped MCP for discovery. E-sign, title, and communications behind adapters that
cannot bypass the eligibility and approval gates.

Services may begin as a modular monolith. Preserve the boundaries so they can split
later; do not start with microservices for appearance.
