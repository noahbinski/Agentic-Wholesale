# Development

## Prerequisites

- Python 3.11+ (3.12 recommended)
- Node 20.11+ and pnpm 10
- Docker, only for the local connected mode

## Quick start — demo mode

Demo mode accepts no credentials, connects to nothing, and can reach no external
service. It exists so you can see what the interface does before deciding
whether to connect anything to it.

```bash
pip install -r requirements.txt
pip install -e "services/application_api[dev]"
pnpm install --frozen-lockfile
```

Then, in two terminals:

```bash
make api-dev
```

```bash
make dev
```

Open <http://localhost:3000>. Everything is watermarked synthetic. Addresses are
reserved examples and no contact endpoint resolves.

## What you should see, and why

A fresh installation reports that **nothing is configured**. That is correct,
not a setup failure:

- the shipped market configuration is blank and `DRAFT`;
- every registered source is disabled and every Actor is unpromoted;
- there is no database, no object storage, no durable workflow runtime, no model
  gateway, and no identity provider.

The interface says so, per capability, with the adapter each one needs and what
its absence costs. That is the product working as designed. A console that
looked ready in this state would be lying.

## Local connected mode

```bash
cp .env.application.example .env.application
# edit: APP_RUNTIME_MODE=LOCAL_CONNECTED, DATABASE_URL, ...

make local-bootstrap    # applies data_model/*.sql unchanged
make api-dev
make dev
```

`bootstrap_local.py` applies `schema.sql`, `rls_policies.sql`, and
`retention.sql` in documented order and records their checksums. It seeds no
market, no source approval, no buyer, no legal certification, and no title
evidence — those are operator responsibilities and the script will not fabricate
them.

## Verification

```bash
make verify
```

Runs, in order:

| Step | What it proves |
|---|---|
| `doctor` | The workspace's configuration is internally consistent |
| `engine-test` | The existing deterministic suite still passes |
| `api-lint`, `api-test` | The adapter boundary behaves, and decides nothing |
| `web-typecheck`, `web-test` | Components hold their contracts; no Class E control exists |
| `web-build` | The production build succeeds within budget |
| `check-boundaries` | No protected path changed |
| `secret-scan` | No credential shape is committed |

End-to-end and accessibility need both servers running:

```bash
make api-dev          # terminal 1
make dev              # terminal 2
make e2e              # terminal 3
```

The suite covers sixteen routes with axe, plus keyboard, focus, responsive, and
reduced-motion behaviour, and the honesty properties: preserved source conflict,
hypotheses distinct from facts, no score where a gate failed, blocked leads still
listed, no override control anywhere.

> **Do not run `next dev` and `next start` from the same checkout at once.** They
> share `.next/` and will corrupt each other's output. Stop one before starting
> the other.

## Layout

```
apps/web/                    Next.js App Router console
  app/                       Routes, all server components unless interaction requires otherwise
  components/                Feature composition
  lib/                       Server-side API access and navigation model
  tests/                     Vitest component and static guards
  tests/e2e/                 Playwright end-to-end and accessibility

services/application_api/    FastAPI adapter boundary
  app/engine_adapter/        The only path to engine/
  app/capabilities/          Capability resolution
  app/config_studio/         Catalog, drafts, validation, promotion
  app/read_models/           Query compositions for screens
  app/registries/            Taxonomies parsed from shared/
  app/secrets/               One-way secret metadata
  app/workflow/              WorkflowPort and its refusals
  app/demo/                  Synthetic fixtures, DEMO mode only

packages/ui/                 Design tokens and shared primitives
packages/api-client/         Generated OpenAPI types + typed endpoint functions
packages/config-ui-metadata/ Presentation metadata only

scripts/                     Generation, bootstrap, and CI guards
infra/docker/                Non-root images with health checks
```

## The rules that matter while writing code

**Never compute a domain value.** If a number needs deciding, it is decided by
`engine/`. The application formats it. `services/application_api/tests/test_engine_parity.py` asserts the
adapter's result equals a direct engine call for every exposed operation.

**Never transcribe a taxonomy.** Reason codes, deal states, and roles are parsed
from `shared/taxonomies/` at runtime and cached by content hash.

**Never render a control for something that cannot happen.** Not disabled —
absent. `apps/web/tests/never-available.test.ts` scans the source (with comments
and strings stripped, so documenting an absence is fine) and fails on any
override, bypass, bulk send, wire field, or arbitrary Actor runner.

**Never report an unknown as a zero.** `null` from a read model means unknown;
`UnknownValue` renders it as unknown with the reason. A dashboard where "no
deals" and "no database" look identical is worse than one that shows neither.

**Regenerate the client, never hand-edit it.**

```bash
make generate-api-client
```

CI re-runs the generator and fails on a diff.

## Adding a surface

1. Add or extend a read model in `services/application_api/app/read_models/`. It composes a query; it
   does not become a source of truth.
2. Expose it in a router under `services/application_api/app/api/v1/`, requiring the capability it needs
   with `get_capability_service().require(...)`.
3. Add its shape to `packages/api-client/src/views.ts` and a key assertion to
   `services/application_api/tests/test_ui_contract.py`, so a rename fails a test rather than blanking a
   cell.
4. Regenerate the client.
5. Build the page as a server component. Reach for `"use client"` only where an
   interaction genuinely requires it.
6. Register the route in `apps/web/lib/navigation.ts` with its capability.
7. Add the route to the axe list in `apps/web/tests/e2e/accessibility.spec.ts`.

## Troubleshooting

**"The application API is not reachable."** The API is not running, or
`APPLICATION_API_URL` points elsewhere. This is connectivity, not policy —
nothing about your configuration changed.

**A capability shows `DEGRADED` after configuring it.** A URL is not a
connection. Degraded means the setting is present but startup has not verified
the schema, roles, and row-level security behind it.

**Promotion refuses with a stale-version conflict.** The canonical file changed
after the draft was created. Re-base the draft and review the new diff — that is
the check doing its job.

**`doctor` passes but the market is still blocked.** Expected. `doctor` checks
configuration consistency. Legal, contractual, and economic readiness are
separate evidence with separate owners.
