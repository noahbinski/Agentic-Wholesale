# Implementation Status

Last verified against baseline commit `be85d27`.

This file contains no hidden temporary bypasses. Where something is not built,
it says so and says what it would take.

## Verification

| Command | Result |
|---|---|
| `python -m engine.cli doctor` | ok — 3 WARN findings, all pre-existing |
| `python -m pytest tests/ -q` | **1093 passed** (baseline 1082; the extra 11 are the repository's own documentation tests parametrising over the new `docs/ui/` files) |
| `cd services/application_api && pytest tests/ -q` | **181 passed** |
| `pnpm --filter @wholesale-os/web typecheck` | clean, `strict` + `noUncheckedIndexedAccess` |
| `pnpm --filter @wholesale-os/web test` | **53 passed** |
| `pnpm --filter @wholesale-os/web build` | 25 routes, 103–106 kB first-load JS |
| `pnpm --filter @wholesale-os/web test:e2e` | **114 passed** (desktop + mobile, 32 axe checks) |
| `python scripts/secret_scan.py` | clean |
| `python scripts/bundle_budget.py` | met for 25 routes |

The three `doctor` warnings are the repository's own, present before this build
and unchanged by it: two cost-model reconciliation gaps between
`transaction_costs.yaml` and `exit_models.yaml`, and the cost book awaiting
title-partner confirmation. They are surfaced in the interface rather than
suppressed.

## What is built and working

| Area | State |
|---|---|
| Application API adapter boundary | Complete for every capability the repository can support today |
| Engine adapter | doctor, market gate, asset scope, source gate, tool allowlist, schema list, artifact validation, config hashing, review freshness — all with parity tests |
| Capability service | All 20 capabilities resolved from what is actually connected |
| Taxonomy registries | 162 reason codes, 32 deal states, 14 roles, 26 permission rows, 6 separation pairs — parsed, never transcribed |
| Configuration Studio | Catalog, drafts, revisions, ETag concurrency, schema + semantic validation, diff, version bump, atomic promotion with restore-on-failure |
| Market and Compliance Console | Readiness checklist (24 items, 8 groups), engine gate verbatim, configuration render with provenance |
| Source Operations Console | Registry, Actors, task templates, per-purpose gate decisions, contact and display rights, promotion checklist |
| Setup and diagnostics | Milestones derived from live capability; real doctor execution |
| Connections | Connector metadata, one-way secret status, non-mutating Apify test |
| Design system | Tokens, 18 primitives, AA-verified |
| Demo mode | Watermarked synthetic fixtures demonstrating conflict, hypotheses, absent scores, blocked-but-visible leads |
| Security | Startup refusals, nonce CSP, no-store on sensitive routes, SSRF guard, redaction |
| CI | Baseline, boundaries, API, web, client drift, e2e, containers |

## What is not built, and what it needs

Each of these reports `NOT_CONFIGURED` with its adapter and remediation. None is
stubbed with a fabricated success.

| Capability | Missing | Required to build it |
|---|---|---|
| `DATABASE_READ` / `WRITE`, `PII_READ`, `AUDIT_READ` / `WRITE` | PostgreSQL connection and pools | A bootstrapped database applying `data_model/*.sql` unchanged; per-role pools; startup verification of schema checksum, roles, and RLS |
| `OBJECT_READ` / `WRITE` | Object-store client | S3-compatible private versioned bucket; hash verification before content is presented as its referenced artifact |
| `WORKFLOW_START` / `SIGNAL` | Durable executor | A deployed runtime per `orchestration/architecture.md`; a `WorkflowPort` that maps requests, signals, and events without reproducing the pseudocode |
| `APIFY_BOUNDED_SAMPLE` / `PRODUCTION_RUN` | Source promotion, then a durable runtime | Promotion checklist evidence and an approver; then idempotency reservation and unknown-outcome reconciliation |
| `MODEL_CALL` | Provider adapter and evaluated profile | Gateway, OpenAI, Anthropic, or a reviewed OpenAI-compatible endpoint; a structured-output probe; recorded regression evidence |
| `HUMAN_SEND_ADAPTER` | Phase 1 release gate, certified channel policy, reviewed send adapter | Blocked deliberately: building contact before audit produces a system that can contact people before it can explain why |
| `ESIGN_ADAPTER` | Certified state pack, object storage, reviewed adapter | Delivery and signature remain human-only actions outside this application |

## Surfaces against their contracts

`app/SURFACES.md` remains authoritative.

| # | Surface | State |
|---:|---|---|
| 1 | Market and Compliance Console | **Built** for readiness, configuration, and gate. Activation is `NOT_CONFIGURED` — it needs two approving identities through the approval service and a durable runtime. No control is rendered. |
| 2 | Source Operations Console | **Built** for governance, rights, promotion, and gate decisions. Runs, spend, quality, and quarantine need `DATABASE_READ`. |
| 3 | Lead Inbox | **Built** against synthetic fixtures in demo mode; needs `DATABASE_READ` for real records. Conflict preservation, fact/hypothesis separation, absent scores, and blocked-but-visible leads are all implemented and tested. |
| 4 | Deal Dossier | **Shell built** — header, stage rail, twelve tabs with per-tab availability. Tab content needs `DATABASE_READ` and `PII_READ`. |
| 5 | Comp Workbench | **Not built.** Needs comp artifacts from canonical state. The engine adapter methods it would call exist. |
| 6 | Outreach Queue | **Not built**, by design. Phase 1 release gate is not met, and no send adapter exists. The route explains this and renders no send or opt-out control. |
| 7 | Offer and Contract Workbench | **Not built.** Needs a certified state pack, object storage, and an e-sign adapter. |
| 8 | Buyer Graph and Disposition | **Not built.** Needs `DATABASE_READ`. |
| 9 | Transaction Timeline | **Not built.** Per-deal surface; needs `DATABASE_READ`. Wire controls documented; no wire detail is ever storable or displayable. |
| 10 | Audit and Semantic Trace | **Not built.** Needs `AUDIT_READ`. The chain it would render is documented on the route. |

Surfaces 5 and 8–10 depend on the same connection: PostgreSQL. Connecting a
verified database is the single largest unlock in this list.

## Deviations from the plan

| Plan item | What was done | Why |
|---|---|---|
| "Generate TypeScript types and client functions from OpenAPI" | Done for paths, envelope, and problem document. Read-model payloads are typed by view projections in `packages/api-client/src/views.ts`. | Read models return composed dictionaries, which OpenAPI can only type as `unknown`. `services/application_api/tests/test_ui_contract.py` asserts every key the projections name is actually present, so a rename fails a test rather than blanking a cell. Recorded as D-011. |
| Static CSP header in `next.config` | Per-request nonce in `middleware.ts` | A static header would have to allow `'unsafe-inline'`, which also permits any injected inline script. The nonce permits exactly the framework's own bootstrap. |
| TanStack Query / Table, Radix, React Hook Form, AJV | Not added | Nothing built so far needs them: pages are server components, tables are static reads, and the only form is the draft action set. They remain the right choices when the Comp Workbench and the field-level Studio editor arrive. Adding them now would be unused weight in every bundle. |
| Storybook | Not added | The plan permits skipping it rather than carrying a second build system. Component behaviour is covered by 53 tests. |

## Known gaps in what is built

Stated plainly rather than left to be discovered.

1. **Authentication is development-only.** OIDC is specified and refused-into in
   production, but no OIDC flow is implemented. Production will not start
   without it, so this cannot ship silently.
2. **`DEGRADED` for a configured database is not yet verified.** A URL is
   present but startup does not check the schema checksum, roles, and RLS. The
   capability says exactly that rather than claiming `AVAILABLE`.
3. **`EncryptedFileSecretStore` refuses to operate.** It validates its
   preconditions — explicit key, safe file permissions, not production — and
   then reports that no cryptographic backend is connected, rather than shipping
   hand-rolled encryption.
4. **No `ReferenceLocalWorkflowPort` operations are wired.** The port exists and
   can record deterministic local jobs; nothing currently routes through it.
5. **Model provider probes are not implemented.** A credential's presence is
   reported as `CONFIGURED_UNTESTED`, never as healthy.
6. **No visual regression suite.** Accessibility, behaviour, and static guards
   are covered; pixel comparison is not.
7. **No backup and restore exercise has been run.** The runbook is not written,
   and this build must not be described as production-ready until it is.

## Release blockers

Before any public release describes this as open source:

- [ ] The repository owner selects and adds an OSI-compatible **licence**. Not
      the agent's decision, and nothing in this build assumes one.
- [ ] `CONTRIBUTING.md`, `SECURITY.md`, and a code of conduct.
- [ ] A demonstrated backup and restore test.
- [ ] A manual keyboard and screen-reader pass.
- [ ] A manual security review.
