# Protected Boundaries

The operator application is **additive**. It renders and adapts the existing
operating system; it does not restate, relax, or replace it.

This file is the contract the build is held to. `scripts/check_protected_boundaries.py`
enforces it in CI against a recorded baseline.

## Read-only paths

The application build must not modify any of the following. A change here is a
business-system change and requires the repository owner's separate authorization,
outside the UI/UX plan.

```text
CLAUDE.md
CONTEXT.md
WORKSPACE_MANIFEST.json
engine/**
stages/**
orchestration/**
data_model/schema.sql
data_model/rls_policies.sql
data_model/retention.sql
shared/schemas/**
shared/prompts/agent_system_contract.md
shared/taxonomies/**
shared/runbooks/**
_config/**
setup/market_selection/deep_research_prompt.md
tests/**
app/README.md
app/SURFACES.md
```

### The `_config/**` exception that is not an exception

The running Configuration Studio may write an operator-approved, validated,
approved draft into `_config/` as an **application feature at runtime**. That is
the operator promoting their own policy through the documented lifecycle.

It is categorically different from the implementation agent editing shipped
configuration values so a screen, demo, or test looks better. The build branch
carries **zero** changes to canonical strategy values. `git diff` against the
baseline commit proves it.

## Permitted additive paths

```text
apps/**
services/**
packages/**
infra/**
scripts/**
docs/ui/**
.github/**
compose.yaml
.env.application.example
package.json
pnpm-workspace.yaml
pnpm-lock.yaml
Makefile
local_data/**            (gitignored; local evidence and drafts only)
```

Targeted edits to existing files, each requiring a recorded decision in
`IMPLEMENTATION_DECISIONS.md`:

- `.gitignore` — add generated and local application paths;
- root `README.md` — add an application quick start that does not weaken the
  existing operating-system disclaimers.

## Behavioural boundaries

These are not path rules. They bind the code regardless of where it lives.

| Boundary | What the application must not do |
|---|---|
| Calculation | Reimplement any formula, threshold, discount factor, band, weight, or ceiling in TypeScript or in the API. Every number is computed by `engine/` and formatted by the app. |
| Reason codes | Maintain a second handwritten list. The registry is parsed from `shared/taxonomies/reason_codes.md` at runtime. |
| Gates | Render an override control for a hard gate, or degrade a block to a warning. |
| Statuses | Invent a deal state. The enumeration is `core.deal_status` in `data_model/schema.sql`, mirrored in `shared/taxonomies/statuses.md`. |
| Authority | Let the frontend supply authority as truth. Role, scope, hash, expiry, and separation of duties resolve server-side on every mutation. |
| Secrets | Return a stored secret value to the browser, log it, place it in a URL, or embed it in a bundle. |
| Capability | Infer capability from the presence of a token or URL. Capability comes from `GET /api/v1/system/capabilities`. |
| Honesty | Render a control for a capability that does not exist, or a progress percentage that is not measured. |

## Never-rendered controls (Class E)

No route, component, or endpoint may exist for:

- arbitrary Actor execution, arbitrary Actor input JSON, or an arbitrary URL fetch;
- source access-control, block, or CAPTCHA circumvention;
- policy or hard-gate override;
- model-granted approval, send, signature, payment, or wire;
- editing protected legal text;
- generating proof of funds;
- protected characteristics or their proxies as inputs or filters;
- editing or deleting an audit record;
- exiting `DO_NOT_CONTACT` through an ordinary deal action;
- storing or displaying wire or bank details.

A blocked-state explanation may say the capability does not exist. It must not
render a tempting disabled override button.
