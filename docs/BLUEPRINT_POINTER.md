# Blueprint and Source Documents

## The blueprint

The comprehensive architecture and research report is distributed separately as
`Agentic_Real_Estate_Wholesaling_OS_Blueprint_v2_Apify.md`. It is the reasoning
behind this workspace; the workspace is its implementation.

Where the two disagree, the workspace is authoritative for **what the system does**
and the blueprint is authoritative for **why**. A disagreement about behaviour is a
defect in one of them — record it as a Stage 18 change proposal rather than
resolving it locally.

## The acquisition method

The business method the system implements is distributed as `Wholesale Real Estate Strategy.md`
in the workspace root. It is the authority for **what the method says**; it is never the
authority for legal posture, compliance, or throughput.

`docs/STRATEGY_ALIGNMENT.md` is the map between them: every value in the method, the
configuration file that now owns it, and — where the two differ — the reason. Read it
alongside `_config/underwriting/offer_model.md`, which carries the argument behind the
two structural decisions in the offer model.

A number in the method that appears nowhere in `_config/` is either deliberately not
implemented (§"What is deliberately not implemented") or a defect. There is no third case.

## The structural framework

`icmresearchframework.md` in the workspace root is the Interpretable Context Methodology
paper. It is the authority for **how the workspace is organised** — the five layers, the
five design principles, the stage-contract shape, and the one-fact-one-home rule. It is
domain-agnostic and says nothing about wholesaling; where it appears to, that is
coincidence and this workspace governs.

Blueprint §2.1 records what is taken from it and §2.2 records where the hybrid
architecture deliberately departs from pure filesystem orchestration.

## The research brief

The standalone first-market research prompt is distributed as
`Deep_Research_Prompt_Wholesaling_First_Market.md` and mirrored canonically inside
this workspace at `setup/market_selection/deep_research_prompt.md`.

Its output **proposes** a configuration. Only Stage 00 can promote a proposal into
`_config/market/target_market.yaml` with an approved activation hash. A research
report is not an activation, however confident it reads.

## Blueprint sections and where they live

| Blueprint section | Implemented in |
|---|---|
| 3. Product architecture | `docs/ARCHITECTURE.md`, `orchestration/` |
| 4. Apify source acquisition and governance | `_config/apify/`, `_config/data_sources/`, `integrations/apify/`, `engine/policy/source_gate.py` |
| 5. Market activation and compliance | `_config/market/`, `_config/compliance/`, `engine/policy/market_gate.py` |
| 6. Buyer-first operating model | `_config/buyers/`, `_config/scoring/buyer_liquidity_model.yaml`, `engine/scoring/buyer_liquidity.py` |
| 7. Underwriting engine | `_config/underwriting/`, `_config/contracts/deal_terms.yaml`, `engine/underwriting/`, `docs/STRATEGY_ALIGNMENT.md` |
| 8. Stage architecture | `stages/` — nineteen numbered folders, each with a `CONTEXT.md` and `references/` |
| 9. Canonical data model | `data_model/schema.sql`, `rls_policies.sql`, `retention.sql`, `notes.md` |
| 10. Application surfaces | `app/SURFACES.md` |
| 11. API and event design | `orchestration/events.yaml`, `orchestration/event_catalog.md`, `shared/schemas/event_envelope.schema.json`, `orchestration/idempotency.md`, `orchestration/approvals.md`, `engine/policy/events.py` |
| 12. Agent contracts, tools, safety | `orchestration/tool_allowlist.yaml`, `shared/prompts/` |
| 13. Security, privacy, financial controls | `_config/security/` |
| 14. Evaluation and testing | `tests/`, `tests/fixtures/golden_deals/` |
| 15. Metrics and unit economics | `docs/METRICS.md` |
| 16. MVP and rollout | `docs/ROLLOUT.md` |
| 17. Lean team | `docs/TEAM.md` |
| 18. Failure modes | `docs/FAILURE_MODES.md` |
| 19. Build acceptance | `docs/ACCEPTANCE.md` |
| 20. First-market research | `setup/market_selection/` |

## Supplied Actor IDs

Recorded in `_config/apify/actors.yaml` with their promotion state. Three resolve to
public identities and start at Tier C, production-disabled. The fourth,
`oK6j2USS803j7db5K`, is unresolved, Tier D, and hard-blocked until discovery and
approval complete under `shared/runbooks/unknown_actor_discovery.md`.

Its identity is never inferred from its ID, its position in a list, its output
resemblance, or another Actor's documentation.

## Boundary

This workspace is a product, operations, and compliance architecture. It is not
legal advice, a fifty-state legal opinion, or a substitute for a licensed
real-estate attorney, title or closing professional, broker, or regulator.

Actor availability is not legal or contractual permission for the underlying source
or any downstream use.
