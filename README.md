# Wholesaling OS — Apify-Enabled Edition

Version 2.0. An **ICM-aligned control plane, deterministic engine, and data model**
for human-governed U.S. residential real-estate wholesaling in one activated market.

This is not a production application, legal advice, or permission to scrape any
source. It adapts the Wholesaling OS architecture around two launch constraints:

1. the first deployment is one precisely configured state, metro, property class, and exit strategy — not "nationwide"; and
2. listing and preliminary market data may be collected through approved Apify Actors because licensed MLS/RESO and premium listing API access are not available at launch.

Apify is a technical execution layer. Each Actor still requires an identity, a
source-risk profile, a purpose, a field policy, a retention rule, a cost ceiling, a
schema contract, an adapter, a corroboration requirement, human approval, and a
fallback. **Actor availability is never permission.**

## Quick start

```bash
pip install -r requirements.txt
python -m engine.cli doctor
python -m pytest tests/ -q
```

`doctor` verifies the workspace is internally consistent. The suite verifies
behaviour. Both should be clean before anything else.

## Operator application

An optional, additive operator console lives in `apps/web`, with a narrow
application boundary in `services/application_api`. It renders canonical state
and calls this engine; it decides nothing the engine decides and stores no second
copy of any fact.

```bash
pip install -e "services/application_api[dev]"
pnpm install --frozen-lockfile
make api-dev     # terminal 1
make dev         # terminal 2
```

A fresh clone opens to a console that reports **nothing is configured** — no
market, no approved source, no database, no durable workflow runtime, no model
gateway. That is correct, not a setup failure, and every unavailable capability
names the adapter it needs and what its absence costs.

Running the console changes nothing about whether a market may be worked, a
source may be run, or a person may be contacted. Those remain governed by the
evidence, approvals, and stage gates described below. See
[`docs/ui/README.md`](docs/ui/README.md), and
[`docs/ui/IMPLEMENTATION_STATUS.md`](docs/ui/IMPLEMENTATION_STATUS.md) for
exactly what is and is not built.

## What is here

| Area | Contents |
|---|---|
| `CLAUDE.md`, `CONTEXT.md` | Layer 0 identity and rules; Layer 1 workflow routing |
| `stages/` | Nineteen numbered stage contracts, each with stage-local references |
| `_config/` | Layer 3 policy: market, Apify, sources, compliance, underwriting, scoring, signals, buyers, outreach, contracts, security |
| `shared/` | Schemas, taxonomies, runbooks, prompt contracts, glossary, canonical-source map |
| `engine/` | The deterministic engine — gates, resolution, underwriting, scoring, eligibility, validation |
| `data_model/` | PostgreSQL DDL, row-level security, retention, design notes |
| `orchestration/` | Architecture, event registry and catalog, tool allowlist, idempotency, approvals |
| `integrations/apify/` | Client, per-Actor adapters, webhook contract |
| `app/` | Application surface contracts |
| `tests/` | Regression suite, golden-deal scenarios, synthetic Apify fixtures |
| `docs/` | Architecture, the acquisition method and its value map, acceptance criteria, rollout, metrics, failure modes, team |
| `setup/market_selection/` | The pre-Stage-00 deep-research workflow |

## Getting to a first market

1. Read `CLAUDE.md`, root `CONTEXT.md`, and `docs/ARCHITECTURE.md`.
2. Run the deep-research brief in `setup/market_selection/deep_research_prompt.md` in a research-capable chat.
3. Save the proposal into `setup/market_selection/output/` as `target_market.proposed.yaml`.
4. Review it, then promote only approved facts into `_config/market/target_market.yaml`.
5. Resolve every supplied Actor in `_config/apify/actors.yaml`. `oK6j2USS803j7db5K` is intentionally blocked until discovered — see `shared/runbooks/unknown_actor_discovery.md`.
6. Run a capped Actor bakeoff and save schema snapshots before any production promotion.
7. Complete one counsel-certified policy pack. Every applicability in `_config/contracts/disclosure_matrix.yaml` must be resolved in writing; `UNRESOLVED` blocks activation.
8. Obtain written confirmation from a title or closing partner for the primary **and** fallback exits.
9. Set `_config/market/target_market.yaml:underwriting.market_regime` with evidence, an approver, and a date. It is null on purpose (see the comment at `target_market.yaml:51-55`); until it is set no discount factor resolves and the offer rule blocks with `ECONOMICS.MARKET_REGIME_UNSET` rather than falling back to the 0.70 baseline.
10. Validate the minimum buyer-liquidity threshold with current buy boxes and issuer-verified funding.
11. Run Stage 00. Stage 01 is blocked until it passes.

`docs/ROLLOUT.md` has the full phase plan with exit criteria.
`docs/STRATEGY_ALIGNMENT.md` has the acquisition method the engine runs, every
constant, its canonical home, and the three operator inputs still outstanding.

## Integration decision

**Production** — Apify REST API or official client, preferably saved Actor Tasks,
asynchronous run lifecycle, webhook or bounded polling, immediate dataset snapshot,
schema contract tests, deterministic per-Actor adapters.

**Operator and research** — scoped Apify MCP for Actor discovery, current schemas,
bounded samples, output and log inspection, and incident debugging.

**Later stages** — consume canonical records and raw-object references. They never
receive general-purpose scraping access.

## The rules that shape everything

**One fact, one home.** Every editable fact has exactly one canonical location.
Stage artifacts and UI views render it; they are never independent truth. See
`shared/CANONICAL_SOURCES.md`.

**Absence is never permission.** A blank review date is expired. An unknown DNC
status blocks. An empty footprint includes nothing. An unresolved disclosure
applicability blocks activation.

**Stops are successes.** Insufficient comps, a dry buyer cell, or an expired pack
produce a `blocked` result with reason codes and the specific missing evidence — not
a wider range and not an improvised answer.

**Controls live as low as possible.** Where a rule can be an absent capability or a
database constraint, it is one — those cannot be forgotten in a code path. There is
no send, sign, wire, payment, state-write, or arbitrary-Actor function anywhere in
this codebase. See `docs/FAILURE_MODES.md`.

**Evidence travels with values.** Every material derived field carries its sources,
field paths, versions, and confidence. Model output without evidence pointers is a
draft, not a fact.

**Humans hold the consequential authority.** Market activation, source enablement,
first contact, offers, signatures, buyer selection, settlement, and money movement
are human acts, bound to an exact artifact hash and expiring.

## Boundary

A product, operations, and compliance architecture — not legal advice, not a
fifty-state legal opinion, and not a substitute for a licensed real-estate attorney,
title or closing professional, broker, or regulator. Every market must be activated
through a dated, counsel-certified policy pack before the system may source,
contact, contract, market, or close there.

Local `output/` folders are development and review artifacts, ignored by Git except
`.gitkeep`. Operational truth belongs in the systems named in
`shared/CANONICAL_SOURCES.md`.
