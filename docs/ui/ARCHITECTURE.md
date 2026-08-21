# Application Architecture

The repository is an operating-system specification with a deterministic control
layer. It has no HTTP service, no durable workflow runtime, and no model gateway.
A frontend alone would therefore have nothing truthful to call.

This build adds three things and nothing else:

1. **`apps/web`** — a Next.js App Router operator console.
2. **`services/application_api`** — a FastAPI adapter boundary that imports the
   existing Python engine and reads canonical records.
3. **Explicit ports** for the runtimes the repository specifies but does not
   implement, each defaulting to a truthful *unavailable* state.

```
browser ──HTTP/JSON──▶ application_api ──import──▶ engine/            (deterministic)
                              │        ──read────▶ _config/**         (canonical policy)
                              │        ──read────▶ shared/taxonomies  (vocabulary)
                              │        ──port────▶ PostgreSQL         (canonical state)
                              │        ──port────▶ ObjectStore        (evidence)
                              │        ──port────▶ WorkflowPort       (durable execution)
                              │        ──port────▶ ModelGatewayPort   (cognitive stages)
                              └──────────port────▶ ApifyPort          (approved source runs)
```

The browser never imports Python, runs a shell command, reads repository files,
connects to PostgreSQL, or calls Apify or a model provider.

## Why an adapter boundary rather than a BFF that "knows" the domain

Every domain decision in this system already has a canonical home. The API's job
is transport, authorization, scoping, and presentation assembly. It computes
nothing that `engine/` computes.

Concretely:

- `EngineAdapter` calls `engine.policy.market_gate.check_market()` and returns
  its reason codes verbatim. It does not decide what makes a market ready.
- `ConfigCatalog` reads `_config/**` through `engine.config`, so the app and a
  stage see byte-identical policy and identical `sha256_of(parsed_content)`.
- `ReasonCodeRegistry` parses `shared/taxonomies/reason_codes.md`. A code the
  taxonomy does not define cannot be rendered with an explanation.

A parity test asserts the API result equals the direct engine result for every
exposed deterministic operation. If the API ever starts deciding, that test fails.

## Runtime modes

| Mode | Identity | Secrets | External effects |
|---|---|---|---|
| `DEMO` | synthetic local principal, permanent banner | none accepted | none possible; no route can reach a provider |
| `LOCAL_CONNECTED` | local-dev identity permitted only when `APP_ENV=development` | environment, or opt-in encrypted local file | bounded, explicitly configured, operator-initiated |
| `PRODUCTION` | managed OIDC + MFA required | external manager required | only through connected, verified adapters |

Startup fails rather than degrades: `PRODUCTION` with local-dev identity, or with
the encrypted local secret store, refuses to boot.

## Capability, permission, and policy are three separate gates

A control renders only when **all** of these hold:

1. the installation has the adapter capability (`system/capabilities`);
2. the user holds the role and scope (`AuthorizationService`);
3. the canonical policy permits the action (`engine/` gates);
4. the workflow state permits it;
5. required approvals and evidence exist;
6. no hard stop is active.

They are never collapsed into one grey disabled button. `NOT_CONFIGURED` is an
installation fact. `BLOCKED_BY_POLICY` is a decision with a reason code.
`UNSUPPORTED` means the capability does not exist and no override is coming.

## Ports and their default implementations

| Port | Default today | Upgrade path |
|---|---|---|
| `WorkflowPort` | `UnavailableWorkflowPort` — every durable operation returns `NOT_CONFIGURED` | `ReferenceLocalWorkflowPort` for deterministic/read-only jobs, then a real durable adapter |
| `ModelGatewayPort` | not configured; cognitive stages report `MODEL_NOT_CONFIGURED` | gateway / OpenAI / Anthropic / reviewed OpenAI-compatible adapter |
| `ApifyPort` | wraps the existing `integrations/apify/client.py`; discovery reads only | bounded sample, then production runs once a durable workflow exists |
| `ObjectStore` | not configured | S3-compatible private bucket with hash verification |
| `SecretStore` | `EnvironmentSecretStore` (read status only, never the value) | encrypted local file, then external manager |
| `DatabasePort` | not configured; canonical-state routes return `503` with capability metadata | PostgreSQL 15+/PostGIS applying `data_model/schema.sql` unchanged |

A port returning `NOT_CONFIGURED` is the correct, complete behaviour. It is never
stubbed with a fabricated success.

## What is canonical, and where

| Fact | Canonical home | The app's relationship to it |
|---|---|---|
| Policy and strategy | `_config/**` | reads; promotes an approved draft atomically; never edits in place |
| Calculations and gates | `engine/**` | calls; never reimplements |
| Vocabulary | `shared/taxonomies/**` | parses into runtime registries |
| Artifact shape | `shared/schemas/**` | validates against; never redefines |
| Operational state | PostgreSQL per `data_model/schema.sql` | reads through scoped pools; never auto-migrates |
| Evidence bytes | private object storage | references by URI + hash; never re-hosts publicly |
| Drafts | `local_data/config_drafts/` | explicitly non-canonical until promotion |

The application owns only: UI preferences, connector metadata and secret
*references*, capability health snapshots, demo fixtures, and build metadata.

See `CONFIGURATION_LIFECYCLE.md`, `SECURITY_MODEL.md`, and `DESIGN_SYSTEM.md`.
