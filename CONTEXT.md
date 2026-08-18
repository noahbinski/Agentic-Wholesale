# Layer 1 — Workflow Routing

## Purpose

Route market research, source operations, or a deal to the correct numbered stage
while loading only the context that stage requires.

## Stage map

| Order | Folder | Job |
|---:|---|---|
| 00 | `00_market_activation` | Market Selection, Configuration, and Policy Certification |
| 01 | `01_source_ingestion` | Apify and External Source Ingestion |
| 02 | `02_normalize_and_resolve` | Normalization, Entity Resolution, and Cross-Source Deduplication |
| 03 | `03_property_owner_enrichment` | Property, Ownership, and Contact Enrichment |
| 04 | `04_signal_extraction` | Deal Signal Extraction and Motivation Hypothesis |
| 05 | `05_preliminary_underwriting` | Preliminary Underwriting and Comp-Candidate Validation |
| 06 | `06_deal_liquidity_scoring` | Deal and Buyer-Liquidity Scoring |
| 07 | `07_contact_eligibility_compliance` | Contact Eligibility and Compliance Gate |
| 08 | `08_outreach_planning` | Outreach Planning and Draft Generation |
| 09 | `09_conversation_intake` | Conversation Intake and Triage |
| 10 | `10_seller_property_verification` | Seller, Authority, and Property Verification |
| 11 | `11_final_underwriting_offer_strategy` | Final Underwriting and Offer Strategy |
| 12 | `12_offer_approval_delivery` | Offer Approval and Delivery |
| 13 | `13_contract_execution_intake` | Contract Execution and Intake |
| 14 | `14_due_diligence_title` | Due Diligence, Title, and Access |
| 15 | `15_buyer_matching` | Verified Buyer Matching |
| 16 | `16_disposition_offer_collection` | Disposition Marketing and Buyer Offer Collection |
| 17 | `17_closing_transaction_coordination` | Assignment/Double-Close and Transaction Coordination |
| 18 | `18_reconciliation_postmortem` | Closing Reconciliation, Postmortem, and Source Improvement |

Each stage folder holds its `CONTEXT.md` (Layer 2), a `references/` directory
(stage-local Layer 3), and an `output/` directory for local development artifacts.

## Pre-stage setup route

Use `setup/market_selection/` before Stage 00 when the first market is not yet
selected. That research workflow **proposes** configuration; it cannot activate a
market.

## Shared Layer 3 references

**Policy and configuration** — `_config/README.md` is the index.

- `_config/identity.md`, `risk_appetite.md`, `approval_matrix.md`
- `_config/market/`, `apify/`, `data_sources/`, `compliance/`
- `_config/underwriting/`, `scoring/`, `signals/`, `buyers/`, `outreach/`, `contracts/`, `security/`

**Shared vocabulary and contracts**

- `shared/CANONICAL_SOURCES.md` — one fact, one home
- `shared/glossary.md` — terms as this system uses them
- `shared/schemas/` — artifact contracts (`README.md` maps them to stages)
- `shared/taxonomies/` — statuses, state machine, reason codes, property types, listing statuses, roles
- `shared/runbooks/` — indexed by trigger in `README.md`
- `shared/prompts/` — the agent system contract and the untrusted-content wrapper

**Implementation**

- `engine/` — the deterministic engine (gates, resolution, underwriting, scoring, eligibility, validation)
- `integrations/apify/` — client, adapters, webhook contract
- `data_model/` — PostgreSQL DDL, RLS, retention, design notes
- `orchestration/` — architecture, events, tool allowlist, idempotency, approvals
- `app/` — application surface contracts
- `tests/` — regression suite and golden-deal fixtures
- `docs/` — architecture, acceptance, rollout, metrics, failure modes, team

## Routing rules

- Begin a new operating footprint with market-selection research, then Stage 00.
- Begin a scheduled or operator-approved source run with Stage 01 **only after** Stage 00 is approved and the configuration hash matches the activation record.
- User-submitted, already-captured records may enter Stage 02 only when a source envelope and a permitted-use decision exist.
- Do not advance if the current stage reports `blocked`, `needs_human`, `quarantined`, or `failed`. Returning one of those is a successful outcome, not a failure to route around.
- Re-run only stages whose declared inputs changed. Preserve prior artifacts and versions; a correction creates a new version linked to what it supersedes.
- Branches are selected by deterministic policy and state, never by an unconstrained model decision.
- All external actions require an idempotency key and a current approval or eligibility token where applicable.
- A discovered Actor is not a production source until registry, schema, adapter, contract-test, cost, retention, risk, and approval requirements all pass.

## Verifying the workspace

```bash
python -m engine.cli doctor
```

Confirms every configuration file parses and is versioned, every schema is valid and
closed, no stage grants a never-granted tool, the unresolved Actor is still blocked,
and no source is enabled without a recorded approver.

```bash
python -m pytest tests/ -q
```

The regression suite, including the golden-deal scenarios in
`tests/fixtures/golden_deals/`.
