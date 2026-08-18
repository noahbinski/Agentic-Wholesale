# Agentic Real Estate Wholesaling Operating System — Apify-Enabled Edition

**Research and architecture blueprint**  
**Version:** 2.0 — Apify-enabled, target-market-configured revision  
**Research current through:** 2026-08-15  
**Scope:** U.S. residential real-estate wholesaling; one-market-first operation; Apify-based listing and market-data acquisition through REST API and scoped MCP; on-market and controlled off-market lanes; assignment and double-close exits; human-governed agentic operations.

> **Boundary:** This is a product, operations, and compliance architecture—not legal advice, a fifty-state legal opinion, or a substitute for a licensed real-estate attorney, title/closing professional, broker, or regulator. Every market must be activated through a dated, counsel-certified policy pack before the system may source, contact, contract, market, or close there.

> **Version 2 adjustment:** The initial implementation does not assume licensed MLS/RESO or paid premium listing API access. It uses approved Apify Actors as a technically practical collection layer, with source-risk classification, private-use limits, immutable run provenance, cost ceilings, schema contracts, cross-source corroboration, and a replacement path. Actor availability does not itself create legal or contractual permission to scrape, retain, redisplay, resell, or contact from the underlying data.

## Executive decision

The viable product is **not an ungoverned portal-scraping bot that autonomously signs contracts**. It is a **Wholesaling Operating System** that uses Apify for controlled discovery while automating the mechanical and analytical work around a legally controlled principal-investor business:

1. run approved, cost-capped Apify Actors and other documented sources for one activated target market;
2. normalize and enrich it with provenance;
3. underwrite multiple exits with ranges and confidence;
4. rank opportunities by buyer liquidity and expected contribution;
5. enforce market, outreach, disclosure, and source-rights policies;
6. prepare outreach, conversations, offers, contracts, diligence, buyer matching, and closing work;
7. require human/legal approval at every action that creates a representation, contract, cancellation, advertising exposure, or movement of money;
8. learn from actual closes, cancellations, title failures, buyer retrades, and human edits.

The system can replace a large share of the *operational labor* of wholesaling. It should not replace the legally accountable judgment of the principal, attorney, title/closing professional, broker where required, or authorized signer.

The central product moat is not scraping volume. It is the combination of:

- disciplined source-risk governance, repeatable Apify ingestion, and replacement-ready adapters;
- conservative, evidence-linked underwriting;
- a verified buyer-liquidity graph;
- jurisdiction-specific policy enforcement;
- durable workflow execution;
- complete provenance and auditability;
- outcome-calibrated models and source-level learning.

## Three immediate corrections to the original concept

### 1. Use Apify as a controlled integration layer—not as a permission shortcut

The initial product may use Apify Actors because licensed MLS/RESO and premium listing APIs are not available or economical at launch. That is a legitimate technical architecture decision. It does not eliminate source terms, copyright, privacy, advertising, contact-use, retention, or data-quality risk.

The production design therefore permits **Tier C conditional portal scrapers** for private internal discovery and preliminary underwriting only after explicit operator review. Every Actor receives a recorded identity, purpose, source-risk tier, terms-review date, field allowlist/drop list, retention rule, cost ceiling, schema fingerprint, adapter, corroboration requirement, fallback, and kill switch.

The system does not design CAPTCHA bypass, credential misuse, identity deception, unauthorized authenticated access, or block-evasion behavior. When a source or Actor fails, the response is to quarantine, reduce scope, switch to an approved fallback, or disable it—not to hide the automation.

### 2. Do not make “nationwide” the first operating mode

Wholesaling rules are not uniform. Some states require registration or licensure; others impose precise disclosures, advertising language, timing, cancellation rights, or limits on marketing equitable interests. Local brokerage, MLS, foreclosure, home-equity-purchase, recording, telemarketing, privacy, and title practices add more variation.

“Nationwide” should mean **one reusable platform with market-gated activation**, not one generic workflow operating everywhere. Start with one state, one metro, one asset class, one primary exit, a counsel-certified packet, a title partner, and verified buyers. Add jurisdictions only after policy, data, contract, and regression tests pass.

### 3. Do not make the LLM the transaction engine

Use deterministic software for fetching, normalization, deduplication, calculations, compliance rules, scheduling, signing workflows, document versioning, permissions, and sending. Use an LLM for unstructured extraction, evidence-linked summaries, scenario explanation, draft preparation, exception triage, and discrepancy detection.

An LLM may recommend. It may not independently:

- activate a market;
- decide that an outreach restriction does not apply;
- send first contact, mass messages, automated texts, or AI/prerecorded voice;
- quote or modify binding terms outside an approval envelope;
- sign, amend, waive, cancel, or assign a contract;
- represent ownership, licensing, funding, title status, or legal conclusions;
- approve a settlement statement;
- create or change wire instructions;
- move money.

---

# 1. What the business actually is

## 1.1 Core wholesaling mechanics

A conventional wholesale transaction generally has two sides:

- **A–B contract:** the wholesaler, acting as a principal buyer, enters into a purchase contract with the seller.
- **B–C exit:** the wholesaler either assigns the contractual/equitable interest to an end buyer for a fee, or closes the A–B purchase and then resells through a second closing.

### Assignment

The end buyer takes the wholesaler's contractual position. The wholesaler does not take title. The assignment fee is the difference or separately stated consideration under the assignment agreement, subject to the purchase contract, state law, title/closing acceptance, disclosure, and settlement treatment.

### Double close

The wholesaler closes A–B and then closes B–C. This may address nonassignable contracts, seller/buyer preferences, fee confidentiality, or title requirements, but it introduces transaction funding, two closing-cost stacks, timing, title, and operational risk. It is not a universal workaround and must be accepted by counsel, funder, and closing professionals.

### What must be marketed

Where the wholesaler does not own title, the system must distinguish **marketing the contractual/equitable interest** from falsely marketing the real property as though owned. State law, the contract, listing agreement, MLS rules, and advertising rules determine what is permitted and what disclosures are required.

## 1.2 On-market and off-market lanes

### On-market lane

Potential signals include long days on market, repeated price reductions, back-on-market status, cash-only language, deferred maintenance, estate/probate language, failed financing, tenant/occupancy complexity, or a seller/listing agent explicitly open to investor terms. The workflow should contact the listing agent only through a documented, currently usable contact path and clearly state that the operator is a principal buyer/wholesaler—not impersonate an owner or licensed representative. A scraped agent field is a lead to verify, not proof that the field may be used for every channel.

The on-market lane requires special checks for:

- assignability and anti-assignment clauses;
- seller/listing-agent consent to access and marketing;
- portal/source terms, MLS-originated data, photo/description rights, and redisplay restrictions;
- earnest-money and option/inspection deadlines;
- property marketing versus interest marketing;
- agent commission and procuring-cause issues;
- whether a double close is economically and legally viable if assignment is not.

### Off-market lane

Potential source classes include authorized property/public-record providers, county records, tax delinquency, vacancy, absentee ownership, probate/estate, code/permit, foreclosure, failed listings, and user referrals. This lane creates more owner-contact, privacy, DNC/TCPA, distressed-seller, and right-party-contact risk.

Do not execute subject-to, wraps, seller-finance servicing, novations, or other creative-finance structures in the MVP. They introduce distinct mortgage, due-on-sale, insurance, servicing, consumer-protection, disclosure, and licensing questions. Treat each later as a separate market-certified lane.

Detection is in scope; execution is not. Where a seller rejects a cash offer on price, the system recognizes and records the creative-finance candidate against a named trigger—a low-rate senior lien with minimal equity, a free-and-clear owner who prefers income to a lump sum, or partial equity on favourable existing debt—and routes it to a human. It does not structure, price, paper, or execute one. The triggers, the routing action, and the acts prohibited without a counsel-certified state lane are set in `_config/underwriting/offer_model.yaml:creative_finance_pivot`; enforcement stays with `_config/underwriting/exit_models.yaml:global_rules.prohibited_structures`.

## 1.3 The real bottlenecks

The business is constrained less by listing discovery than by:

- defensible comps and condition-adjusted value;
- repair-cost uncertainty;
- seller/agent trust and truthful negotiation;
- contract assignability and required disclosures;
- title, authority, probate, liens, occupancy, access, and municipal issues;
- actual buyer liquidity at the underwritten price;
- deposit, funding, closing performance, and retrade risk;
- market-specific outreach and advertising compliance;
- process discipline across deadlines.

This is why the platform should be built buyer-first and policy-first, not scraper-first.

---

# 2. Research basis and ICM adaptation

## 2.1 What is taken directly from ICM

The attached Interpretable Context Methodology establishes five principles that fit this operating system:

1. **one stage, one job;**
2. **plain text as the interface;**
3. **layered, stage-specific context loading;**
4. **every intermediate output as a human edit surface;**
5. **configure the factory, not each product.**

The workspace uses the paper's five-layer model:

- **Layer 0:** `CLAUDE.md`—workspace identity and global routing;
- **Layer 1:** root `CONTEXT.md`—workflow map and shared resources;
- **Layer 2:** each stage's `CONTEXT.md`—inputs, process, outputs, verification, stop conditions, and gates;
- **Layer 3:** stable references in `_config/`, `shared/`, and stage `references/`;
- **Layer 4:** per-run artifacts, stored as structured JSON/Markdown plus canonical database/object references.

Numbered folders encode sequence. A stage consumes explicitly named inputs and writes an inspectable artifact. Human review gates are first-class state transitions. Recurring edits generate source-level changes, not merely one-off output patches.

The accompanying ICM documentation adds the operational rule **“one fact, one home.”** This blueprint applies it strictly:

| Fact type | Canonical home |
|---|---|
| Prompts, stage contracts, market packs, approved templates | Git/ICM reference files |
| Underwriting, scoring, and deal-term calculation policy | Versioned YAML under `_config/`; see §7.0 |
| Property, owner, contact, consent, deal, task, buyer, and transaction state | PostgreSQL |
| Contracts, title reports, photos, recordings, source snapshots | Object storage |
| Workflow execution history and signals | Durable workflow engine/event history |
| Security/audit records | Append-only audit store and database audit logs |
| Human-readable stage artifact | Generated view that references canonical IDs, versions, and hashes |

No policy should be copied into a prompt, database note, and UI string independently. The UI and stage artifacts render the canonical source.

## 2.2 Why pure filesystem orchestration is not enough

The ICM paper explicitly states that its pure sequential, local-first model is not intended for high concurrency, real-time multi-agent collaboration, or complex automated branching. A production wholesaling platform will have many deals, data imports, timers, retries, provider failures, human approvals, and parallel title/buyer/outreach tasks.

Therefore use a **hybrid architecture**:

- **ICM/Git = interpretable control plane.** Policies, prompts, templates, stage contracts, market packs, approved examples, review rules.
- **Durable workflow engine = execution plane.** Queues, retries, timers, idempotency, human signals, state transitions, parallel safe work, compensation, replay.
- **PostgreSQL = canonical operational state.** Structured, queryable, permissioned entities.
- **Object storage = canonical documents and raw evidence.** Immutable versions and hashes.
- **Single orchestrating agent = cognitive processor.** It receives only the current stage contract, allowed tools, Layer 3 references, and Layer 4 artifacts.

This keeps ICM's transparency while adding the infrastructure its own boundary analysis says a concurrent production system needs.

## 2.3 Richard Taylor/public-method relevance

The Hold My Hand Wholesale (HMHW) method associated with Richard Taylor's public channel and program materials is the business method this platform implements. It is a multi-channel workflow—on-market listings carrying distress signals and off-market distress lists alike—spanning sourcing, motivation-led qualification, quantitative underwriting, contract execution under an inspection contingency, buyer matching, and fee settlement. Its quantitative core is implemented directly: the discount-factor MAO rule (`_config/underwriting/offer_model.yaml:formula`), the per-square-foot rehab multipliers (`_config/underwriting/repair_model.yaml:strategy_multipliers.usd_per_sqft`), the strict comp discipline (`_config/underwriting/comp_policy.yaml:strict_bands`), the end-buyer profit floor (`_config/underwriting/offer_model.yaml:buyer_pressure_test`), the contractual safeguards (`_config/contracts/deal_terms.yaml`), and the four negotiation pillars (`_config/scoring/deal_score_model.yaml:features.seller_motivation_pillars`) all trace to it. `docs/STRATEGY_ALIGNMENT.md` maps each value to its canonical home and records every deliberate deviation.

What the platform does not take from the method is authority over anything legal, promotional, or unverified. Unverified revenue or success claims are not inputs. Where the method asserts an operational throughput target, the platform's compliance and consent controls govern instead. Where the method describes a creative-finance structure, the platform detects and routes it but does not execute it (`_config/underwriting/offer_model.yaml:creative_finance_pivot`). Every numeric constant taken from the method is a versioned default in `_config/`, requiring local calibration and a recorded approver before it governs a live market.

The platform's implementation is stricter than the method in seven respects:

- data source must be authorized;
- every listing and comp value has provenance;
- the buyer graph is verified before acquisition risk is taken;
- every contact has a channel-specific compliance decision;
- every offer uses an approved state template and human approval;
- every disposition markets the correct interest with required disclosures;
- every closing is reconciled and audited.

---

# 3. Product architecture

## 3.1 System diagram

```text
                   ┌───────────────────────────────────────┐
                   │ ICM / Git Control Plane               │
                   │ market packs • policies • prompts     │
                   │ schemas • templates • stage contracts │
                   └───────────────────┬───────────────────┘
                                       │ versioned context
                                       ▼
┌─────────────────┐     ┌─────────────────────────────────────────┐
│ Apify + External │────▶│ Durable Deal Workflow                   │
│ sources / tasks │     │ stages • timers • retries • approvals   │
│ public records  │     │ idempotency • compensation • replay     │
└─────────────────┘     └───────────┬──────────────┬──────────────┘
                                    │              │
                          stage task│              │canonical state
                                    ▼              ▼
                         ┌────────────────┐  ┌─────────────────────┐
                         │ Stage-scoped   │  │ PostgreSQL           │
                         │ AI Orchestrator│  │ deal/contact/buyer   │
                         │ + allowed tools│  │ consent/task/state    │
                         └───────┬────────┘  └──────────┬──────────┘
                                 │ artifacts            │ metadata
                                 ▼                      ▼
                          ┌────────────────────────────────────────┐
                          │ Object Storage + Audit/Provenance      │
                          │ raw snapshots • docs • media • hashes  │
                          └───────────────────┬────────────────────┘
                                              │
                                              ▼
                          ┌────────────────────────────────────────┐
                          │ Operator UI                            │
                          │ lead inbox • comp workbench • gates    │
                          │ outreach • contracts • buyer board     │
                          │ title/closing • audit trace            │
                          └────────────────────────────────────────┘
```

## 3.2 Recommended production stack

A concrete implementation can use:

- **Web app:** Next.js + TypeScript.
- **API/domain services:** TypeScript or Python, separated into property, underwriting, compliance, communications, contracts, buyers, and transactions.
- **Durable orchestration:** Temporal or an equivalent durable workflow system.
- **Canonical database:** PostgreSQL; Supabase is reasonable if row-level security, private schemas, service-role isolation, and audit configuration are handled correctly.
- **Geospatial:** PostGIS.
- **Object storage:** S3-compatible private buckets with signed access, immutable versioning for executed documents, and prompt capture of Apify inputs/datasets so platform retention is not the canonical archive.
- **Search:** PostgreSQL full text first; vector retrieval only for approved internal/reference content, not as canonical truth.
- **Auth:** managed OIDC with MFA; organization, role, market, and deal-level authorization.
- **Observability:** OpenTelemetry traces, structured logs, provider metrics, workflow history, and model-call records.
- **Model gateway:** provider-agnostic interface with schema-constrained outputs, prompt/model versions, cost/latency controls, and offline evaluation.
- **Apify integration:** official API/client and saved Actor Tasks for recurring production runs; scoped MCP for discovery, details, small tests, and incident investigation.
- **E-sign/title/communications:** adapters behind compliance and approval services; no provider call can bypass the eligibility and approval gates.

## 3.3 The one-orchestrator pattern

Do not create a swarm where “research agent,” “underwriter,” “negotiator,” and “compliance agent” negotiate among themselves. Use one orchestrator with stage-specific roles and optional bounded sub-tasks:

1. workflow engine selects the stage;
2. context loader reads `CLAUDE.md`, root `CONTEXT.md`, stage `CONTEXT.md`, named Layer 3 files, and current Layer 4 inputs;
3. policy engine computes allowed tools and actions;
4. model performs the stage's cognitive work and returns schema-constrained output plus evidence pointers;
5. deterministic validators verify calculations, citations, policy, and schema;
6. human reviews when the stage contract requires it;
7. workflow commits the approved artifact and advances.

Any sub-agent receives only a bounded sub-task, named source files, and no broader tool rights.

---

# 4. Apify-first source acquisition and data-governance architecture

The launch architecture assumes **no licensed MLS/RESO feed and no premium listing API**. Apify Actors become the practical collection layer for listing discovery and preliminary market research. That is an operating constraint, not a claim that the underlying portal has authorized every collection or downstream use.

The system therefore separates four questions that are often incorrectly collapsed:

1. **Can the Actor technically return data?**
2. **Does the source site's current contract or terms permit the proposed access?**
3. **May the business use, retain, contact from, display, or redistribute each field?**
4. **Is the data reliable enough for the decision being made?**

An Actor may pass question 1 and still fail questions 2–4. Every run is consequently gated by a source-risk decision, limited to a stated purpose, and preserved with complete provenance.

## 4.1 Confirmed seed Actor registry

The four console links supplied for this project are represented as immutable Actor IDs. Human-readable names are convenience labels and must be re-resolved before first use and after material Actor changes.

| Actor ID | Current public identity | Intended candidate role | Status |
|---|---|---|---|
| `4jJYDiYfxmj89iQh2` | `epctex/redfin-scraper` / Property Data Scraper for Redfin | Active, sold, and property-detail candidate data; cross-source status and comp support | `DISCOVERED_NOT_PRODUCTION_APPROVED` |
| `xas1WwMuduwEYiZob` | `epctex/homes-com-scraper` | Active/sold search and property-detail candidate data; second-source confirmation | `DISCOVERED_NOT_PRODUCTION_APPROVED` |
| `X46xKaa20oUA1fRiP` | `maxcopell/zillow-scraper` / Zillow Search Scraper | Broad listing discovery and market snapshots from filtered search URLs | `DISCOVERED_NOT_PRODUCTION_APPROVED` |
| `oK6j2USS803j7db5K` | Unresolved from public discovery | Unknown until authenticated Actor details are fetched | `DISCOVERY_REQUIRED` |

The unresolved Actor must be identified through one of these controlled paths before activation:

1. Apify MCP `fetch-actor-details` using the Actor ID;
2. authenticated Apify Actor-detail API;
3. the Actor's authenticated Console detail page;
4. operator-provided exported input/output schema.

The system must not infer an Actor's identity from its position in a list or reuse another Actor's schema.

## 4.2 Production integration decision: REST/API first, MCP second

### REST API and Actor Tasks — production default

Use the Apify API or official client for scheduled and repeatable ingestion. Stable market sweeps should be saved as Apify Tasks or versioned local task templates. The default production flow is asynchronous:

```text
scheduler or operator approval
→ create Apify run with cost/item/time ceilings
→ persist run ID and exact input hash
→ webhook or status poll reaches terminal state
→ retrieve defaultDatasetId output
→ snapshot raw output to private canonical storage
→ fingerprint schema and contract-test fields
→ normalize through Actor-specific adapter
→ deduplicate and cross-source reconcile
→ emit source.run.completed or source.run.quarantined
```

Use `Authorization: Bearer <token>` rather than putting tokens in URLs. Tokens are secret-managed, least-privileged where possible, and never logged. Each run receives:

- `maxItems` or equivalent Actor input limit;
- API-level `maxItems` for pay-per-result protection where supported;
- `maxTotalChargeUsd`;
- timeout and memory envelope;
- pinned or recorded Actor build;
- idempotency key generated by this application;
- market, source, purpose, and policy IDs;
- webhook correlation token or polling record.

The synchronous dataset endpoint is reserved for small tests and tightly bounded operator actions. Synchronous requests have a five-minute platform limit and should not be the basis of a long-running market sweep. A timed-out HTTP request does not necessarily mean the underlying run stopped, so the application must reconcile the run ID before retrying.

### Apify MCP — scoped operator and agent tool

Use MCP for:

- searching for candidate Actors;
- resolving `oK6j2USS803j7db5K`;
- fetching current Actor input/output schemas;
- one-off experiments;
- small operator-requested property or market samples;
- inspecting logs and output during an incident;
- evaluating a replacement Actor before registry approval.

The MCP toolset must be scoped. Recommended tools are:

```text
search-actors
fetch-actor-details
call-actor
get-actor-run
get-dataset-items or get-actor-output
get-actor-log
abort-actor-run
search-apify-docs
fetch-apify-docs
```

Do not expose unrestricted dynamic Actor discovery to the autonomous production workflow. An MCP-discovered Actor cannot enter recurring production until it has a source-risk profile, saved schema, cost ceiling, adapter, contract test, retention decision, and human approval.

### Situational matrix

| Activity | Preferred path | Reason |
|---|---|---|
| Recurring metro/ZIP sweep | API + saved Task | Reproducible input, cost controls, durable run IDs, easier webhook/polling |
| Scheduled listing refresh | API + saved Task | Idempotent automation and stable observability |
| Detail enrichment for selected properties | API | Batch control, retry, dataset persistence, adapter pipeline |
| Small manual property check | MCP or API sync | Fast operator interaction when the run is tightly bounded |
| Actor discovery and schema inspection | MCP | Designed for AI-assisted discovery and current schema retrieval |
| Unknown Actor resolution | MCP `fetch-actor-details`, then API confirmation | Avoids guessing while producing an auditable registry record |
| Incident debugging | MCP + Console + API run/log records | Human-readable investigation without changing the production path |
| Reprocessing previously captured data | Internal storage, not a new scrape | Deterministic and avoids unnecessary cost/source access |

## 4.3 Source-risk tiers

Every source receives one risk tier, one intended-use statement, and one approval owner.

| Tier | Definition | Default treatment |
|---|---|---|
| **A — Licensed or explicitly authorized** | Executed API/feed/export or written permission for the exact use | Production eligible within contract scope |
| **B — Government/open/public record** | Government or open data under documented terms | Production eligible after field, retention, and privacy review |
| **C — Conditional portal scraper** | Third-party Actor collecting a consumer portal without a direct data license | Private internal research only by default; minimized retention; no public redisplay/resale; operator accepts terms fragility; replacement path required |
| **D — Blocked** | Credential misuse, deceptive identity, unauthorized authenticated access, or access-control/CAPTCHA circumvention designed by this system | Never enabled |

The seed Redfin, Homes.com, and Zillow Actors begin as Tier C until the operator documents a different authorization basis. Apify's availability does not convert portal data into Tier A.

A Tier C source requires:

- explicit operator risk acceptance;
- current terms review date;
- intended internal use;
- excluded fields and uses;
- raw retention limit;
- no public redisplay of photos or creative descriptions by default;
- cross-source verification requirements;
- technical and data replacement plan;
- immediate kill switch.

Zillow's current terms expressly prohibit automated queries and scraping, including CAPTCHA bypass, and prohibit encouraging a third party to do so. The Zillow Actor must therefore be treated as contractually high-risk regardless of technical success. This blueprint does not instruct the system to evade blocks or access controls.

## 4.4 Actor-specific input and output contracts

### Redfin Actor

Current documented inputs include search terms or start URLs, `searchMode` values such as sale/rent/sold, result limits/page controls, detail groups, proxy configuration, and optional output mapping. The adapter must not assume every detail group is enabled. Maintain separate tasks for:

- active-listing discovery;
- sold-comp candidate discovery;
- detail enrichment of a filtered property set.

### Homes.com Actor

Current documented inputs include required `startUrls`, required proxy configuration, optional `endPage`, `maxItems`, and optional transformation functions. Prefer saved market URLs built and reviewed by an operator. Do not use arbitrary custom transformation code in production unless it is stored, reviewed, hashed, and tested as application code.

### Zillow Search Actor

Current usage is based on Zillow search URLs, often containing the portal's encoded filter state, plus extraction method and result limits. Store the canonical reviewed URL and a structured copy of the intended filters. A UI-generated URL can silently change, so the run manifest must retain both the exact URL and normalized target criteria.

### Unknown Actor

No task template, schedule, or adapter is permitted until discovery produces:

- canonical Actor name and owner;
- current input schema;
- output sample/schema;
- pricing model;
- source website;
- maintenance status;
- proposed role;
- source-risk tier;
- operator approval.

## 4.5 Actor Tasks and market parameterization

Do not hard-code one universal scrape. The target-market configuration is the source of the stable geographic and property parameters. Task generation converts that configuration into Actor-specific inputs.

Recommended task families:

```text
<market_slug>-redfin-active
<market_slug>-redfin-sold
<market_slug>-homes-active
<market_slug>-homes-sold
<market_slug>-zillow-active
<market_slug>-zillow-sold-if-supported
<market_slug>-detail-enrichment
```

Each task template contains only fields supported by the current Actor schema. The local registry records the Apify task ID, Actor ID, Actor build, template version, geographic intent, purpose, risk tier, refresh cadence, item cap, charge cap, and adapter version.

## 4.6 Run manifest and immutable snapshot

Every run writes an `apify_run_manifest.json` before any record enters the canonical database. Minimum fields:

```json
{
  "run_id": "internal UUID",
  "apify_run_id": "",
  "actor_id": "",
  "actor_name_at_run": "",
  "actor_build": "",
  "task_id": "",
  "market_id": "",
  "purpose": "ACTIVE_DISCOVERY|SOLD_CANDIDATES|DETAIL_ENRICHMENT|RESEARCH",
  "source_risk_profile_id": "",
  "terms_review_version": "",
  "input_hash": "",
  "input_object_pointer": "",
  "started_at": "",
  "finished_at": "",
  "status": "",
  "default_dataset_id": "",
  "dataset_item_count": 0,
  "dataset_schema_fingerprint": "",
  "raw_snapshot_pointer": "",
  "raw_snapshot_hash": "",
  "estimated_or_actual_cost_usd": 0,
  "adapter_version": "",
  "contract_test_status": "PASS|FAIL|QUARANTINED",
  "operator_approval_id": ""
}
```

Apify datasets are transport/storage, not the canonical archive. Copy the output promptly because unnamed storage may be subject to platform retention. The pipeline must verify object count and content hash before considering the snapshot durable.

## 4.7 Adapter, canonical schema, and schema drift

Each Actor has its own adapter:

```text
raw Actor item
→ lossless source envelope
→ field-type validation
→ source-specific mapping
→ canonical listing/property candidate
→ cross-source entity resolution
```

The source envelope preserves the raw record pointer and does not overwrite it. Canonical fields use source-neutral names. Unsupported or ambiguous fields remain `null` with a reason; they are not guessed.

Before production promotion, contract tests establish:

- required identifying fields;
- optional field inventory;
- accepted types and enum values;
- address and coordinate expectations;
- listing-status mapping;
- price/date normalization;
- property-type mapping;
- pagination/limit behavior;
- duplicate behavior;
- output count reconciliation.

A field disappearance, type change, nested-path change, or material enum expansion causes quarantine. The system may still archive the raw dataset, but it may not silently pass changed records into underwriting.

## 4.8 Cross-source confidence model

Scraped records are evidence candidates, not canonical truth. Material facts receive source confidence and corroboration requirements.

Examples:

- address and location: one high-confidence source plus successful normalization;
- active/listing status: newest portal record, but conflicting portal status triggers review;
- list price: timestamped per source; never collapse price history into one unattributed number;
- sold price/date: candidate only until supported by county, title, or another sufficiently independent source;
- square footage, lot, year built: preserve conflicts and source precedence;
- agent/broker details: verify freshness before contact;
- photos/descriptions: use for internal condition review only where accepted; do not automatically copy into disposition marketing.

Preliminary underwriting may use one source when confidence is explicitly reduced. Final offer approval requires the evidence standard in the activated market's policy and underwriting pack.

## 4.9 Cost, frequency, and spend controls

The scheduler calculates a run budget before execution:

```text
expected source records
× Actor pricing estimate
+ proxy/compute reserve
+ detail-enrichment allowance
≤ market/day and market/month budget
```

Controls include:

- run-level `maxTotalChargeUsd`;
- item caps by task;
- daily and monthly source budgets;
- source-specific circuit breakers;
- no automatic retry after a cost-cap failure;
- detail enrichment only after cheap discovery filtering;
- incremental refresh/diffing instead of re-detailing every property;
- cost per raw item, canonical property, underwritable opportunity, offer, and closed deal.

## 4.10 Source Authorization and Risk Gate

The former Source Authorization Gate is retained but broadened into a **Source Authorization and Risk Gate**. Every connector registry record contains:

- Actor/source identity and owner;
- source website and collection method;
- authorization or risk basis;
- terms version and review date;
- geographic and property coverage;
- intended purpose;
- allowed and prohibited fields;
- permitted internal uses;
- contact-use decision;
- display/redistribution/resale decision;
- retention/deletion rules;
- cadence, rate, and cost ceilings;
- schema fingerprint and adapter;
- cross-source verification requirement;
- fallback source;
- operator and legal/compliance approval;
- status: `DISCOVERY`, `TEST`, `ACTIVE`, `QUARANTINED`, `DISABLED`, or `BLOCKED`.

No run proceeds when the requested market, purpose, fields, or retention are outside the registry decision.

---

# 5. Market activation and legal/compliance control plane

## 5.0 Target-market configuration as a hard runtime dependency

The platform cannot run against an undefined “market.” Before Stage 01 can launch any Actor, Stage 00 must produce a versioned target-market configuration that precisely defines where, what, how, and for whom the system is sourcing.

The configuration is both a research deliverable and a runtime contract. It controls Actor task generation, property filtering, underwriting, buyer matching, compliance policy selection, title workflow, budgets, and stop conditions.

### Required target-market decisions

At minimum, the configuration must identify:

- one U.S. state;
- one metro or tightly bounded local market;
- included counties, cities, and ZIP codes;
- explicit geographic exclusions;
- one primary residential property class and excluded property types;
- target occupancy, age, size, price, ARV, and condition bands;
- on-market, off-market, or defined hybrid acquisition lane;
- one primary exit and one controlled fallback;
- buyer archetypes and verified-buyer threshold;
- comp and repair policies;
- source Actors, tasks, purposes, cadences, item caps, charge caps, and fallback sources;
- legal/licensing/registration posture;
- title or attorney-closing partner requirements;
- permitted pilot outreach channels;
- thirty-day pilot budget, metrics, kill criteria, and expansion criteria.

### Canonical configuration file

The one canonical home is:

```text
_config/market/target_market.yaml
```

Research output may propose a configuration, but only the approved file controls runtime behavior. Drafts, reports, and UI views reference its version and hash rather than duplicating its facts.

A condensed structure is:

```yaml
version: "1.0"
status: "DRAFT|RESEARCHED|COUNSEL_REVIEW|APPROVED|SUSPENDED"
market:
  state_code: ""
  metro_name: ""
  counties: []
  cities: []
  zip_codes: []
  excluded_areas: []
asset_scope:
  residential_property_class: ""
  allowed_property_types: []
  excluded_property_types: []
  price_range: { min: null, max: null }
  arv_range: { min: null, max: null }
  condition_profiles: []
strategy:
  acquisition_lane: "ON_MARKET|OFF_MARKET|HYBRID"
  primary_exit: "ASSIGNMENT|DOUBLE_CLOSE|OTHER"
  fallback_exit: ""
  buyer_archetypes: []
sources:
  production_mode: "ASYNC_APIFY_API"
  operator_mode: "SCOPED_APIFY_MCP"
  actors: []
legal_and_closing:
  policy_pack_id: ""
  counsel_certification_id: ""
  title_partner_id: ""
pilot:
  duration_days: 30
  budgets: {}
  success_criteria: []
  kill_criteria: []
```

The full JSON Schema and example file live in the scaffold under `_config/market/`.

### Market research before activation

Market selection is a distinct pre-activation workstream. It must compare at least 12 plausible markets using a weighted rubric covering:

- legal/licensing fit;
- verified buyer liquidity;
- spread and affordability;
- opportunity density;
- assignment/double-close and closing practice;
- Apify coverage, source quality, schema stability, and cost;
- competition and access;
- underwriting predictability;
- outreach burden;
- remote operability.

The separate `Deep_Research_Prompt_Wholesaling_First_Market.md` is designed to produce this analysis and a completed proposed YAML configuration. Its output is not self-activating. Counsel, title/closing partner, and the principal must verify the selected posture.

### Activation dependency graph

```text
deep market research
→ proposed target_market.yaml
→ Actor bakeoff in top candidates
→ verified buyer interviews and buy boxes
→ state/local policy pack and counsel review
→ title/closing partner acceptance
→ contracts/disclosures approved
→ source-risk approvals and task contract tests
→ Stage 00 activation
→ Stage 01 ingestion
```

A missing or stale dependency sets the market status to `SUSPENDED` and blocks new sourcing, outreach, offers, and disposition until the appropriate owner resolves it.


## 5.1 Policy-pack structure

Each state/local market pack contains:

```text
_config/compliance/states/<STATE>/
  market_policy.md
  wholesaling_status.md
  licensing_registration.md
  seller_disclosures.md
  buyer_disclosures.md
  advertising_interest_marketing.md
  outreach_phone_text_email_mail.md
  recording_transcription.md
  distressed_seller_foreclosure.md
  contract_assignment_double_close.md
  title_closing_practice.md
  privacy_retention_deletion.md
  local_overlays/
  attorney_approved_templates/
  certification.json
```

`certification.json` records jurisdiction, business model, asset scope, exits, sources/channels, counsel, effective date, review date, blocking issues, and signed approval hash.

## 5.2 Current examples demonstrating why gating is mandatory

These are examples, not a complete fifty-state matrix:

| Jurisdiction | Current verified example | System implication |
|---|---|---|
| Oregon | A residential property wholesaler must be registered or licensed; written disclosure is required to sellers, buyers, brokers, and in advertising, with serious consequences for noncompliance. | Registration credential, disclosure timing, advertising disclosure, cancellation/remedy logic, and template version are hard gates. |
| Connecticut | Effective July 1, 2026, wholesalers must register, pay the state fee, and provide a signed disclosure report to the original seller before contract execution. | Credential and seller disclosure must be validated before offer/contract stage. |
| Oklahoma | The state requires real-estate wholesalers to obtain a real-estate license and comply with license law. | Market cannot activate for an unlicensed operator. |
| Pennsylvania | Act 52 became effective in January 2025, brings wholesale transactions into the licensing framework and adds wholesale-contract/cancellation requirements. | License and state contract language/cancellation logic must be counsel-certified. |
| Maryland | Chapter 508, effective October 1, 2025, requires written assignment/equitable-interest disclosures and provides rescission/refund remedies for specified owner-occupied residential transactions. | Occupancy classification, pre-contract disclosures, and rescission handling are mandatory. |
| Texas | Wholesaling may be conducted without a license only within the statutory boundary; written disclosure of the nature of the equitable interest to seller and potential buyer is required, and offering the property as though owned can become unlicensed brokerage. | Role/interest disclosure, advertising copy, and brokerage-boundary checks are hard gates. |

The system must also address local rules, brokerage/MLS agreements, foreclosure and home-equity-purchase statutes, elderly/vulnerable-owner protections, attorney-closing requirements, and local marketing/licensing requirements.

## 5.3 Federal and cross-market controls

### Phone/text outreach

Treat cold consumer calls and texts as regulated by default. The system must support:

- National and state DNC scrubbing;
- entity-specific suppression;
- proof of consent or applicable exception;
- 31-day-or-better DNC refresh;
- local calling windows and frequency caps;
- phone-type and channel rules;
- identification and opt-out handling;
- immutable consent and suppression records;
- no AI/artificial/prerecorded voice absent the required consent/exemption;
- legal review before automated texts, prerecorded messages, ringless voicemail, predictive dialers, or mass campaigns.

A 2026 Ninth Circuit decision involving real-estate calls/texts illustrates that a message framed as buying property can still plausibly be a telephone solicitation where one purpose is driving brokerage services. The platform should not rely on clever script wording to avoid substance-based analysis.

### Email

Commercial email must use truthful headers/subjects, identify the sender/advertising nature as required, provide a physical address and working opt-out, honor opt-outs within the legal period, and monitor vendors. Sending responsibility cannot simply be outsourced.

### Fair housing and discrimination

Do not use race, color, national origin, religion, sex, familial status, disability, or related proxies to select leads, rank sellers, set prices, route opportunities, choose buyers, or decide who receives an offer. Geographic and property-economic strategies require documented, neutral business criteria and monitoring for disparate targeting patterns.

### RESPA/referral compensation

Do not create title, lender, appraisal, inspection, attorney, or settlement-service referral compensation merely because the platform can route business. RESPA Section 8 can prohibit kickbacks and unearned fee splits in covered transactions. Any provider compensation arrangement must be separately reviewed and tied to actual lawful services at reasonable value.

### Distressed sellers

Pre-foreclosure, probate, tax delinquency, owner-occupied distress, and similar signals should trigger extra disclosure, pressure-language restrictions, cooling-off/cancellation logic, and attorney review under the applicable state/local policy. The product should not optimize for exploiting personal vulnerability.

---

# 6. Buyer-first operating model

A wholesaler fails when a contract is not supported by real buyer demand. Build the buyer system before scaling acquisition.

## 6.1 Buyer profile

Each buyer record should include:

- verified legal/person identity and authorized contacts;
- markets and submarkets;
- asset types and excluded types;
- purchase price, ARV, rehab, age, size, bed/bath, lot, occupancy limits;
- strategy: flip, rental, BRRRR, development, owner-occupant, institutional;
- financing/cash source and proof-of-funds expiry;
- target cap rate, DSCR, rent, yield, margin, or profit rules;
- closing timeline and title/funder requirements;
- assignment/double-close preference;
- inspection/access requirements;
- deposit capacity;
- communication consent and channel;
- historical bids, wins, closes, failures, retrades, deposits, response time;
- performance score with evidence.

## 6.2 Reverse-wholesaling sequence

1. qualify buyers and buy boxes;
2. measure actual demand by zip/property class and price/rehab range;
3. source only within liquid lanes;
4. underwrite from the end buyer backward;
5. contract only with a credible fallback path;
6. match to multiple verified buyers;
7. select by expected close probability and net economics.

The platform should show a **liquidity heat map** and prohibit high-volume acquisition in a lane with no verified buyer depth.

---

# 7. Underwriting engine

## 7.0 Where underwriting policy lives

Every number in this section is a versioned configuration file, not prose. The engine loads the file; this document describes what the file decides and why. Changing a number means changing the file and its version, never editing a narrative. The authoritative mapping is `shared/CANONICAL_SOURCES.md`; the files this section governs are:

| Decision | Canonical home |
|---|---|
| Approved market regime | `_config/market/target_market.yaml:underwriting.market_regime` |
| Offer rule, discount factor, buyer pressure test, reconciliation mode, creative-finance posture | `_config/underwriting/offer_model.yaml` |
| Comp selection, strict bands, count gates, renovation grade, valuation output | `_config/underwriting/comp_policy.yaml` |
| Repair estimate kinds, multipliers, component catalog, evidence tiers | `_config/underwriting/repair_model.yaml` |
| Buyer exit economics, sensitivity cases, approval gates | `_config/underwriting/exit_models.yaml` |
| Buyer and operator transaction costs | `_config/underwriting/transaction_costs.yaml` |
| Inspection contingency, earnest money, assignee deposit, buyer verification, assignment clause | `_config/contracts/deal_terms.yaml` |
| Hard gates, feature weights, score bands, prohibited features | `_config/scoring/deal_score_model.yaml` |
| Buyer liquidity depth used by the §7.6 no-buyer-liquidity gate | `_config/scoring/buyer_liquidity_model.yaml` |

Each file carries a `status` field in its header. A status that marks the file uncalibrated or unconfirmed blocks production use and is a stop condition at the stage that consumes it, not a warning to be read past. Read the status from the file; it is not restated here.

The full mapping from the source method to these files, including every value deliberately not implemented and the reason, is `docs/STRATEGY_ALIGNMENT.md`. The argument behind the two structural decisions in the offer model is `_config/underwriting/offer_model.md`.

## 7.1 A calibrated discount factor, not a universal percentage

A single fixed percentage does not capture market velocity, financing, closing costs, property tax, insurance, holding time, selling cost, buyer profit requirements, rehab uncertainty, or rental economics. The system therefore runs two price engines against every deal and keeps them separate.

The practitioner rule produces the price an acquisitions rep may offer on the call:

```text
MAO = (Conservative ARV × discount factor)
      – estimated repair costs
      – desired assignment fee
```

The discount factor is a market-level fact, not a per-deal judgement. It is selected by the approved market regime recorded in `_config/market/target_market.yaml` and resolved through `_config/underwriting/offer_model.yaml`, which is the canonical home for the regime ladder and its values; the factor tightens in cold or declining markets and widens in high-velocity tier-1 markets, and under volatile rates the tightening is applied to the comp recency window rather than to price. An unapproved regime does not fall back to a baseline: it blocks the offer rule with `ECONOMICS.MARKET_REGIME_UNSET`. A per-deal override is permitted in the downward direction only, requires a named approver of the configured role and a recorded deal id, approved factor, and justification, and is refused with `PRICE_OUTSIDE_AUTHORITY` if it would raise the factor.

The rule runs as a five-step sequence, and every step is recorded on the artifact with its inputs, its output, and the basis it used: derive the conservative ARV from the comp set, select the discount factor from the approved regime, deduct the repair estimate, deduct the target assignment fee, and pressure-test the result against the end buyer's economics (§7.2).

The exit model in §7.2 remains the calibration authority: it prices what an end buyer can actually pay from a full cost stack, and it owns the approval gates regardless of which engine sets the price. Calibrate the factor against actual buyer bids and closes, and do not carry a factor into a second market without recalibrating it there.

## 7.2 Flip-buyer model

```text
Buyer MAO = Conservative ARV
            – Rehab
            – Holding and financing
            – Buyer acquisition/closing costs
            – Buyer resale costs
            – Buyer target profit
            – Uncertainty reserve

Wholesaler maximum contract price = Buyer MAO
                                    – Target assignment fee
                                    – Wholesaler contingency/cost reserve
```

Calculate low, base, and high cases. Three prices come out of this and each answers a different question: the **base-case ceiling** (buyer economics on today's estimate), the **stress ceiling** (the conservative blend—low ARV against high rehab and a long hold—which is what survives being wrong about the scope), and the **offer ceiling** (what may actually be offered).

The ARV the offer rule is built on is the conservative case, not the highest possible ARV and not the base case. `_config/underwriting/comp_policy.yaml` is its canonical definition.

**The buyer pressure test.** Before an offer leaves the system, the margin remaining to the end buyer is measured against a configured floor. It is measured at the **buyer's** price, not the seller's: testing at the seller's price credits the buyer with the assignment fee as margin they never receive, which on a mid-band fee is a large fraction of the floor. When the test fails, it lowers the price rather than rejecting the deal—the buyer's ceiling comes down to the price that yields the floor and the offer comes down with it one for one, because the fee sits between them. The deal dies only when the reduced price leaves the seller nothing, or implies a fee below the configured minimum, which happens when repairs have eaten the whole discount and is a real answer rather than a technicality. The offer ceiling always rounds **down**: rounding a maximum to nearest can raise it above what the arithmetic supports.

**Reconciliation.** The rule of §7.1 and the exit model answer different questions, so neither caps the other by default. The rule prices what to offer today, on today's estimate, under an inspection contingency that exists to correct that estimate; the stressed blend prices what would survive the estimate being wrong. In the shipped mode, `RULE_CONTROLS_WITH_STRESS_WARNING`, the rule ceiling sets the offer and the exit model keeps the gates. Where the rule ceiling exceeds the base-case buyer ceiling by more than the configured threshold, the divergence is recorded on the artifact as `ECONOMICS.OFFER_ABOVE_STRESS_CEILING` with its magnitude, and it means something concrete and actionable: this offer works if the repair estimate holds and stops working if it does not. That is a statement about the inspection period, and it is the operator's to act on. The divergence is measured against the base case rather than the stressed blend because a warning measured against the stress blend fires at triple digits on every sound deal, and a warning that always fires carries no information. `LOWER_OF_BOTH` is the alternative posture—fewer deals, each with more room to be wrong—and is a configuration choice, not the default.

Approval gates are always taken from the exit model and are unaffected by the mode. They reject the deal itself rather than adjusting its price: a minimum conservative fee, a non-negative combined-downside fee, a verified buyer in the price band, and a minimum comp confidence.

**Offer discrepancy control.** An automated MAO can outrun real cash-buyer bids in a hyper-local submarket. The control is not a smaller number; it is a named human check against the actual buyer pool for that buy-box cell before the offer is delivered, with manual comp review required above a configured price. Unverified cell liquidity yields `BUYER_LIQUIDITY.DRY_CELL`.

## 7.3 Rental-buyer model

Use:

- market and in-place rent;
- vacancy/credit loss;
- operating expenses and reserves;
- stabilized NOI;
- cap-rate value;
- debt service, DSCR, LTV, rate, points, and refinance constraints;
- rehab and lease-up;
- tax/insurance/HOA changes;
- buyer target cash-on-cash and total return.

The lower of value, debt capacity, and target-return capacity controls.

## 7.4 Comp policy

Candidate generation can be broad; final comp selection must be constrained by:

- same property type and legal use;
- geographic and neighborhood boundaries;
- sale recency and market movement;
- living area/lot/bed/bath similarity;
- condition and renovation level;
- arms-length status;
- occupancy/tenure when relevant;
- seller concessions and financing anomalies;
- source quality.

Every comp has an inclusion/exclusion reason. An LLM may explain but not invent a sale, adjustment, or property fact.

**Strict bands rank; they do not exclude.** The method's discipline—a tight radius, a short recency window, a narrow size tolerance, and matching bed and bath counts—is the definition of a good comp here, not an admission filter. A comp outside the strict bands but inside the outer admission ceiling is used, ranked lower, and counted separately. Hard-excluding at the strict radius starves a rural or low-turnover submarket and returns a blocked deal where an honest wider-radius answer at lower confidence was available.

What enforces the discipline instead is a **count**. Preliminary underwriting requires a configured minimum of comps inside the strict bands, because its job is to rank and queue rather than to price. Final underwriting requires a higher count plus a configured number of fully renovated sales, and the offer does not go out otherwise: ARV is a renovated value and has to be measured against renovated evidence. A set below the target but above the minimum reduces confidence and proceeds; a set below the minimum blocks with `COMPS.STRICT_BAND_COMPLIANCE_FAILED`. Both counts, the band definitions, the outer admission ceilings, and the renovation-grade rules live in `_config/underwriting/comp_policy.yaml`.

The recency window is regime-dependent: under volatile rates it tightens, which is where §7.1's factor holds steady and the discipline moves instead.

## 7.5 Repair estimation

Three estimate kinds exist, with three different powers. They are separate functions in the engine and separate variants in the schema so they cannot be confused, and the estimate kind travels with the number.

**Screening band.** A per-square-foot range by condition profile. Supports triage and queue ordering only. It backs no offer of any kind—neither initial nor binding—and is refused with `REHAB.SCREENING_BAND_NOT_VALID_FOR_OFFER`.

**Strategy per-square-foot multiplier.** A cosmetic multiplier and a gut-or-structural multiplier applied to living area and scaled by the local cost index. This exists so an offer can be made on day one without a contractor bid, and on an on-market listing it is usually the only basis available. It backs an initial offer and never a binding one, and it requires an inspection contingency of at least the configured minimum length—the window, not the multiplier's accuracy, is what makes the estimate defensible. Every condition profile above cosmetic, including unknown, maps to the structural multiplier; the scale is deliberately binary, because interpolating partial knowledge lowers the repair number on the strength of a guess, and a lower repair number raises the offer. That is the one direction a repair estimate must never fail toward.

**Component scope.** The versioned component model, applied in fixed order:

```text
scope item × quantity × local unit cost × condition factor
+ general conditions
+ permits/professional fees
+ contractor overhead/profit
+ contingency
```

Contingency is inversely proportional to evidence—thinnest on a written contractor bid, widest on listing remarks or nothing at all—and confidence follows from it. The overall evidence tier is the dollar-weighted tier across the scope, rounded down, not the best tier present: an inspection covering the roof says nothing about the foundation. Only a component scope with sufficient evidence can bind an offer.

A data defect—an uncatalogued component, or a total that fails the plausibility ceiling—blocks both initial and binding offers, because no contingency length fixes a number that is simply wrong. An uncalibrated `local_cost_index` blocks with `REHAB.PLACEHOLDER_COSTS_NOT_CALIBRATED` rather than degrading silently.

The multipliers, the component catalog, the contingency ladder, the evidence tiers, the condition-profile mapping, and the minimum contingency length are all configured in `_config/underwriting/repair_model.yaml`; the powers are enforced again at the schema boundary in `shared/schemas/repair_estimate.schema.json`.

## 7.6 Deal score

Hard gates first; weighted score second.

Hard gates include inactive jurisdiction, source-rights failure, prohibited contact, nonviable economics, inadequate comps, unresolved authority, nonassignable intended exit, no buyer liquidity, and disclosure/template failure. Two further gates mirror decisions the offer rule already made upstream, so a deal cannot be scored past a failure that has already stopped it: no approved market regime, and an offer rule that yields no price clearing the minimum fee after the buyer pressure test. Both pass when the value is absent, because scoring runs after preliminary underwriting and an unevaluated rule is not a failed one. The list is illustrative; the enumerated gates, their evaluation order, and their reason codes live in `_config/scoring/deal_score_model.yaml`.

The score is a weighted scale computed only when every hard gate passes, decomposable into named features whose declared weights sum to the scale total, because the queue bands are expressed on that same scale. Weights and band thresholds are versioned in `_config/scoring/deal_score_model.yaml`; do not restate them here. The load-bearing components are:

- expected net contribution;
- buyer profit headroom—what the end buyer clears above the pressure-test floor. This is the best single predictor of whether a contract is actually taken, which is why it is weighted above the operator's own margin ratio;
- buyer-match depth and close performance;
- conservative margin and downside survival across the sensitivity cases;
- comp confidence—corroboration and dispersion;
- comp strict-band compliance—the share of included comps inside the strict radius, recency, size, and bed/bath bands. Distinct from comp confidence: a set can be well corroborated, tightly clustered, and still be four sales from the wrong side of the boundary;
- repair confidence;
- seller motivation pillars—how many of motivation, timeline, condition, and price the seller has actually stated. Counts stated pillars only; an inferred motivation is a hypothesis, and a hypothesis is never a scoring input. This is the only component that measures the seller rather than the asset;
- motivation evidence quality, which is the tier of that evidence rather than its count;
- title/authority/occupancy risk;
- timeline fit;
- data freshness;
- legal/contract friction;
- required human minutes.

Train/calibrate only after enough closed and failed outcomes. Until then use transparent rules, not a fake predictive score.

## 7.7 Deal terms and contractual safeguards

The pricing model in §7.1–§7.5 rests on contract structure, not on estimate accuracy. Every value below is configured in `_config/contracts/deal_terms.yaml` and lives there only. No legal text originates in either place—each clause remains the counsel-certified template in `_config/compliance/states/<STATE>/attorney_approved_templates/`, and the system fills approved fields inside it.

**Inspection contingency.** Required for any initial offer, with a configured minimum, target, and maximum window. This window is what makes a per-square-foot repair estimate a defensible basis for a price: the contract is cancellable while the estimate is corrected. `_config/underwriting/repair_model.yaml` enforces the link—the multiplier basis in §7.5 requires a contingency of at least the configured minimum, and below it the offer needs component-level evidence instead. Cancellation notice is filed a configured number of days before expiry, and the system auto-flags earlier when no assignee is secured; letting the window lapse converts a cancellable contract into an obligation to purchase and forfeits the deposit with it. Runbook: `shared/runbooks/inspection_window_expiry.md`.

**Seller-side earnest money.** Nominal, held by the title partner or closing attorney, refundable within the inspection period. The operator never holds funds, and any amount above the configured maximum requires principal approval.

**Assignee deposit.** Non-refundable, held by the title partner or closing attorney, forfeiting to the operator on buyer default; the basis is the higher of the configured target amount and the configured percentage of purchase price, floored at the configured minimum. This is the primary control on disposition fall-through. Waiver requires principal approval with deal, buyer, justification, and approver recorded.

**Proof of funds.** Must cover the assignment purchase price and be no older than the configured window, as a bank statement, hard-money pre-approval, or title-partner-confirmed escrow balance. Unverified funding yields `FUNDING.PROOF_OF_FUNDS_UNVERIFIED`. The platform records a proof-of-funds letter issued by a funder or bank and never generates, signs, or forwards one—for the buyer or for itself. A POF letter asserts liquid capital that has to exist.

**Assignment clause.** Its presence is verified against the certified template by hash, not by reading for intent. Where assignment is restricted, the double close is the substitute, and it is only a real fallback when transactional funding is arranged, the title partner accepts the structure, and the second cost stack is in the model. Marketing of equitable interest stays blocked until the market pack answers it.

---

# 8. End-to-end stage architecture

Every stage contract must contain:

```markdown

## Objective

## Inputs (Layer 3 references and Layer 4 working artifacts)

## Deterministic Process

## Agent Process

## Outputs

## Verify

## Stop Conditions

## Human Gate

## Allowed Tools

## Prohibited Actions

## Retry / SLA / Escalation

## Provenance Requirements
```

The additional `Verify` section applies the ICM paper's proposed cross-stage consistency checks. `Stop Conditions` prevent the model from improvising through legal or economic ambiguity.

## 00. Market Selection, Configuration, and Policy Certification

**Objective:** Convert broad national opportunity into one precisely bounded, economically supportable, legally reviewed operating market before any recurring source run, outreach, offer, contract, or disposition activity occurs.

**Inputs**
- deep-research brief and current candidate-market report
- operator entity, capital, travel, time, and licensing constraints
- state/local law and regulator research
- title/closing-partner interviews
- verified-buyer interviews, buy boxes, and proof-of-funds evidence
- Apify Actor discovery details, sample runs, cost and data-quality bakeoff
- target-market JSON Schema and selection rubric
- proposed contract, disclosure, outreach, and advertising posture

**Deterministic work**
- Validate the proposed `target_market.yaml` against schema.
- Recompute the candidate-market weighted scores from cited inputs.
- Verify that the state, metro, counties, cities, ZIPs, property class, price/ARV bands, lane, exit, buyer threshold, source plan, budgets, and kill criteria are complete.
- Validate that every enabled Actor has a registry entry, risk tier, saved schema, input template, adapter, spend ceiling, retention rule, and fallback.
- Validate required policy-pack files, counsel certification, registrations/licenses, title/closing partner, contracts/disclosures, DNC access, and approved templates.
- Run market-pack, source-contract, underwriting, and workflow regression tests.

**Agent work**
- Conduct or synthesize the comparative market research using current primary sources.
- Explain why the recommended market beats the alternatives and identify sensitivity to buyer liquidity, legal fit, Actor costs, source outages, and compressed assignment fees.
- Summarize operating restrictions and unresolved questions without inventing legal conclusions.
- Prepare a market runbook, Actor role plan, buyer-validation plan, and thirty-day pilot packet.

**Outputs**
- `candidate_market_scorecard.md`
- `market_research_evidence.json`
- `target_market.proposed.yaml`
- `actor_bakeoff_report.md`
- `buyer_validation_report.md`
- `market_activation.json`
- `market_runbook.md`
- `unresolved_questions.md`

**Verify**
- At least 12 markets were compared unless an approver documented a narrower evidence-based universe.
- The recommended market has no unresolved hard disqualifier.
- Buyer evidence matches the exact proposed property and price band.
- Actor sample data covers the proposed footprint and survives contract tests.
- Assignment/double-close posture is confirmed by current legal review and the intended closing partner.
- Policy, target-market, source-registry, and approved-template hashes are recorded.
- The principal and designated legal/compliance owner signed the activation record.

**Stop conditions**
- No completed target-market configuration.
- No counsel-certified policy pack.
- Required registration or license is missing, expired, or unresolved.
- No title/closing partner supports the intended primary and fallback exit.
- Buyer depth does not meet the activation threshold.
- Seed source coverage is materially inadequate or unaffordable.
- Any Actor remains unidentified while being proposed for production.
- Source terms/risk decision, retention, or permitted use is unresolved.
- Contract, disclosure, outreach, or advertising posture is unclear.

**Human gate:** The principal selects the market; counsel/compliance certifies the operating posture; the title/closing partner confirms workflow support; the source owner approves each Actor; no agent may self-activate.

**Allowed tools:** Web research, Apify MCP discovery/detail tools, tightly capped sample Actor runs, public regulator/statute sources, internal calculation scripts, target-market schema validator.

**Prohibited actions:** Recurring production scrapes, consumer outreach, offers, contracts, public deal advertising, or money movement before activation.

**Retry / SLA / Escalation:** Research may be rerun when evidence changes. A failed policy/source test remains blocking. Material law, Actor, pricing, schema, source-terms, buyer-liquidity, or closing-partner changes trigger re-certification.

**Provenance requirements:** Every score, legal conclusion, buyer statistic, Actor metric, budget, and activation condition links to dated source evidence, sample-run IDs, calculation version, reviewer, and final configuration hash.

## 01. Apify and External Source Ingestion

**Objective:** Execute approved Apify Tasks or bounded Actor calls for one activated target market, capture immutable outputs, enforce cost and source-risk controls, and produce source-neutral records without silently treating portal data as truth.

**Inputs**
- active `target_market.yaml` and activation record
- Actor registry, source-risk profiles, saved input schemas, and task templates
- Apify credentials from secret management
- Actor/task IDs and approved builds
- run schedule or operator request
- item, time, memory, and charge ceilings
- retention, field allowlist/drop list, and cross-source verification rules
- adapter and contract-test versions

**Deterministic work**
- Confirm market status is `APPROVED` and the requested geography/property filters are within scope.
- Confirm the Actor is identified, enabled, in-date, and approved for the requested purpose.
- Materialize Actor input from the target-market configuration and Actor-specific template; reject unsupported or unreviewed fields.
- Create an internal idempotency key and pre-run manifest.
- Start the run through the API by default; use MCP only for approved operator-assisted or discovery use cases.
- Apply `maxItems`, `maxTotalChargeUsd`, timeout, memory, and build controls.
- Persist Apify run ID, task ID, input hash, market ID, purpose, risk profile, and policy versions.
- Wait through webhook or polling; reconcile terminal status before retry.
- Retrieve all dataset pages using `defaultDatasetId` and verify count/pagination.
- Snapshot the raw dataset and input into private object storage; calculate hashes.
- Fingerprint the schema and run Actor-specific contract tests.
- Quarantine drift, partial output, cost anomalies, or source-policy mismatches.
- Normalize passing records into a source envelope while preserving raw pointers.

**Agent work**
- Classify run failures and summarize data-quality anomalies for operator review.
- Compare a bounded sample with prior runs and other sources to flag likely stale status, missing fields, or geographic leakage.
- Recommend—but never autonomously enable—a new Actor, schema mapping, or task change.

**Outputs**
- `apify_run_manifest.json`
- immutable raw input and dataset snapshot
- `schema_fingerprint.json`
- `contract_test_report.json`
- `source_records.ndjson`
- `ingestion_quality_report.json`
- `quarantine_report.md` when blocked

**Verify**
- Actor identity and build match the registry record.
- Exact input hash and run ID are stored.
- Dataset pagination and item counts reconcile.
- Raw snapshot exists outside Apify storage and its hash verifies.
- Every source record has market, Actor, run, fetched-at, source URL/ID, risk profile, raw pointer, and permitted-use decision.
- Required fields pass contract tests or the entire affected batch is quarantined.
- Actual charge remains within the approved envelope.
- Dropped fields, including restricted photo/description payloads where configured, are not promoted into canonical storage.

**Stop conditions**
- Market is inactive or configuration hash differs from the activation record.
- Actor identity is unresolved.
- Registry, terms review, schema, adapter, risk acceptance, or retention decision is missing/expired.
- Actor input would exceed approved market/property scope.
- Source site presents an access-control or CAPTCHA condition that would require circumvention by this system.
- Charge cap, item cap, or monthly budget is reached.
- Actor schema drifts or output is materially incomplete.
- Raw snapshot cannot be durably persisted and verified.

**Human gate:** A source owner approves new Actors, changed builds, changed input schemas, changed terms/risk posture, recurring task promotion, and release of quarantined data.

**Allowed tools:** Apify REST API/official client, scoped Apify MCP, private object storage, schema validator, hashing, deterministic adapters, approved public-record connectors.

**Prohibited actions:** CAPTCHA/access-control bypass, credential misuse, deceptive identities, unapproved authenticated scraping, automatic public redisplay, copying portal photos/descriptions into disposition materials, or reclassifying a source's rights based on Actor marketing.

**Retry / SLA / Escalation:** Retry only idempotent transient failures within a fixed budget. Before retrying a timeout, fetch the existing run state. No automatic retry follows cost-cap, terms, schema-drift, access-control, or authorization failure. Escalate repeated failures and disable the task when the error-rate threshold is crossed.

**Provenance requirements:** Preserve Actor ID/name, task, build, exact input, input hash, run ID, dataset ID, status timeline, item count, charge, schema fingerprint, raw hash, adapter version, risk profile, terms version, approvals, and every transformation.

## 02. Normalization, Entity Resolution, and Cross-Source Deduplication

**Objective:** Create one canonical property/listing/owner candidate from conflicting source records without losing provenance.

**Inputs**
- raw source records
- address and parcel normalization rules
- county/APN crosswalks
- entity-resolution thresholds

**Deterministic work**
- Normalize address, unit, parcel/APN, coordinates, names, phones, emails, dates, money, and listing status.
- Deduplicate by parcel, normalized address, listing ID, owner entity, and probabilistic linkage.
- Preserve every source value and choose a canonical value by documented precedence and freshness rules.

**Agent work**
- Explain ambiguous entity matches and flag likely-but-unconfirmed merges.
- Extract unit or parcel clues from unstructured legal descriptions.

**Outputs**
- canonical_property.json
- entity_resolution_report.json
- duplicate_cluster.json

**Verify**
- No irreversible merge below confidence threshold.
- Canonical fields link to source records and transformation version.
- Possible multi-unit, condo, mobile-home, and parcel-split cases are flagged.

**Stop conditions**
- Property identity cannot be established.
- Conflicting parcel or ownership data would materially affect valuation or contracting.

**Human gate:** Operations reviews low-confidence merges and property-identity conflicts.

**Apify-specific rule:** Keep source-specific listing status, price, timestamp, URL, and portal identifier even after entity resolution. Cross-source disagreement is an explicit output, not a field to hide. A newer portal timestamp may win for preliminary status, but it does not erase older evidence or establish legal ownership/sale facts.


## 03. Property, Ownership, and Contact Enrichment

**Objective:** Add property characteristics, transaction history, ownership, liens/encumbrance indicators, and legally usable contact candidates with field-level provenance.

**Inputs**
- canonical property
- provider contracts and field allowlists
- market-specific privacy and outreach policy
- enrichment budget rules

**Deterministic work**
- Query authorized property, parcel, deed, tax, permit, listing, and contact providers.
- Apply spend caps, cache rules, data-minimization, retention, DNC, and internal-suppression flags.
- Separate owner identity from unverified contact candidate; score right-party confidence.

**Agent work**
- Summarize ownership complexity, entity/trust indicators, and gaps.
- Do not infer sensitive traits, family circumstances, health, ethnicity, religion, disability, or protected-class information.

**Outputs**
- enrichment.json
- owner_contact_candidates.json
- provenance_matrix.json

**Verify**
- Provider usage is contractually permitted.
- No contact is marked eligible merely because a vendor calls it compliant.
- Stale or conflicting ownership is surfaced, not silently overwritten.

**Stop conditions**
- Owner/authority cannot be resolved enough for safe contact.
- Contact source lacks documented use rights.
- Property falls into a prohibited or separately governed category.

**Human gate:** Privacy/compliance owner approves new data categories or contact vendors.


## 04. Deal Signal Extraction and Motivation Hypothesis

**Objective:** Turn raw listing, public-record, and property evidence into auditable deal signals while separating facts from hypotheses.

**Inputs**
- normalized property/listing
- enrichment
- signal taxonomy
- prohibited-feature policy

**Deterministic work**
- Calculate days on market, price changes, back-on-market events, ownership duration, equity proxies, tax/permit indicators, vacancy indicators, and source freshness.
- Extract allowed keywords using versioned rules.

**Agent work**
- Summarize condition, seller/listing-agent language, potential friction, and possible motivation as hypotheses with evidence citations.
- Assign no protected-class, vulnerability, or personal-character judgment.

**Outputs**
- signal_assessment.json
- evidence_index.json
- missing_information.md

**Verify**
- Every material signal points to source evidence.
- Facts, estimates, and hypotheses are separately labeled.
- No signal depends on demographic composition or protected-class proxies.

**Stop conditions**
- Evidence is too stale or contradictory for meaningful screening.
- The only apparent “signal” is a sensitive personal attribute.

**Human gate:** None for routine processing; flagged sensitive/distress cases go to compliance.


## 05. Preliminary Underwriting and Comp-Candidate Validation

**Objective:** Estimate conservative value, rehabilitation, carrying costs, and exit economics with ranges and confidence rather than a single AI-generated number.

**Inputs**
- property facts and signals
- authorized comp sources
- comp selection policy
- repair model
- exit-model assumptions
- market transaction-cost assumptions

**Deterministic work**
- Generate candidate comps and apply proximity, recency, property-type, size, condition, renovation-grade, and transaction filters.
- Record which comps sit inside the strict bands defined in `_config/underwriting/comp_policy.yaml`, using the recency window the approved market regime selects. At this stage the preliminary minimum applies; the count drives confidence rather than admission.
- Calculate low/base/high ARV or rental value, rehab bands, transaction costs, buyer profit, uncertainty reserve, and preliminary MAO by exit.
- Run the offer rule of §7.1 — `(conservative ARV × discount factor) − repairs − target fee` — using the per-square-foot multiplier when no component scope exists yet.
- Pressure-test it at the buyer's price, not the seller's. Below the buyer profit floor, the offer comes down rather than the deal being rejected.
- The rule ceiling sets the offer and the exit model keeps the gates. Record both ceilings, the controlling basis, and any divergence above the configured threshold.
- Reject impossible or negative-margin scenarios before ranking.

An unapproved market regime blocks the offer rule with `ECONOMICS.MARKET_REGIME_UNSET`. It does not fall back to the baseline factor.

**Agent work**
- Explain comp inclusion/exclusion, condition uncertainty, and the major variables driving the range.
- Identify which missing facts would change the decision most.

**Outputs**
- preliminary_underwriting.json
- comp_set.json
- underwriting_narrative.md

**Verify**
- Minimum comp count and freshness thresholds are met or exception is explicit.
- Math is deterministic and reproducible.
- No AVM or LLM estimate is treated as final value.

**Stop conditions**
- No defensible comp/rent evidence.
- Unknown occupancy, property type, or condition creates unacceptable uncertainty.
- Best-case economics are below configured margin floor.

**Human gate:** Acquisitions reviewer approves any exception to comp policy.

**Apify-specific rule:** Portal sold listings are comp candidates. Final offer approval must use the market pack's corroboration standard, record source disagreement, and reduce confidence when sold price/date, property type, square footage, or condition cannot be independently supported. The model may explain a comp; it may not invent or silently “clean” one.


## 06. Deal and Buyer-Liquidity Scoring

**Objective:** Prioritize leads by expected closeability and contribution, not by superficial discount alone.

**Inputs**
- preliminary underwriting
- buyer graph and buy boxes
- historical conversion and closing data
- risk thresholds

**Deterministic work**
- Calculate expected assignment/double-close contribution, buyer-match depth, proof-of-funds freshness, demand velocity, legal friction, title/occupancy risk, data freshness, and uncertainty.
- Produce calibrated probability bands using historical outcomes when enough data exists.

**Agent work**
- Explain score drivers and counterarguments.
- Surface false-positive risks and compare alternative exits.

**Outputs**
- scorecard.json
- buyer_liquidity_snapshot.json
- priority_queue_record.json

**Verify**
- Hard compliance/economic gates precede weighted scoring.
- Score is decomposable into named features.
- No LLM-generated score is used without deterministic feature values.

**Stop conditions**
- No viable buyer lane.
- Margin depends on an unverified buyer or unrealistic resale assumption.

**Human gate:** Operations approves score-model/version changes.


## 07. Contact Eligibility and Compliance Gate

**Objective:** Decide whether, how, when, and by whom contact may occur, using the current market and channel policy.

**Inputs**
- market pack
- owner/contact candidates
- source-rights record
- DNC and internal suppression
- consent and business-relationship evidence
- distressed-seller flags
- channel policy

**Deterministic work**
- Evaluate market active status, identity confidence, source-use rights, National and state DNC rules, internal opt-outs, calling windows, consent, phone type, channel restrictions, recording rules, and contact-frequency caps.
- Create a signed, time-limited eligibility decision for each contact/channel.

**Agent work**
- Summarize the rule path and unresolved ambiguity.
- Never reinterpret a blocking rule as permission.

**Outputs**
- contact_eligibility.json
- compliance_reason_codes.json
- required_disclosures.json

**Verify**
- Decision cites policy-pack version and source facts.
- Eligibility expires when DNC, consent, ownership, or policy data becomes stale.
- Vendor “TCPA-safe” labels are treated as inputs, not a legal conclusion.

**Stop conditions**
- Any required field is unknown.
- Contact is suppressed, ineligible, or policy pack expired.
- Distress overlay requires legal review not yet completed.

**Human gate:** Compliance reviews exceptions; there is no model override.


## 08. Outreach Planning and Draft Generation

**Objective:** Prepare truthful, channel-compliant outreach that accurately states the operator’s role and never impersonates an owner, agent, or guaranteed end buyer.

**Inputs**
- eligible channel decision
- deal dossier
- approved message templates
- required disclosures
- frequency and send-window limits

**Deterministic work**
- Select allowed template, merge approved factual fields, schedule within permitted window, attach idempotency key, and re-check eligibility at send time.
- Route on-market listings to the listing agent or authorized contact according to data license and market policy.

**Agent work**
- Draft a concise, deal-specific message within approved claims and tone.
- Generate likely questions and fact-based answers; avoid pressure, deception, fake urgency, legal advice, or fabricated proof of funds.

**Outputs**
- outreach_plan.json
- message_drafts.md
- send_approval_request.json

**Verify**
- Identity and role are clear.
- All material claims are supported.
- Opt-out or required disclosure language is present.
- No AI voice, prerecorded voice, automated text, or mass-send mode is enabled without explicit policy approval and consent basis.

**Stop conditions**
- No valid eligibility decision at send time.
- Draft changes a required disclosure.
- Message implies ownership or funding capacity not established.

**Human gate:** Human approves first contact and any material negotiation outreach.


## 09. Conversation Intake and Triage

**Objective:** Capture communications, extract facts and commitments, and route the next action without allowing a model to make binding promises.

**Inputs**
- approved outreach
- inbound email/text/call notes
- recording-consent decision
- conversation schema
- approved negotiation boundaries

**Deterministic work**
- Log message metadata, participants, channel, consent/recording status, opt-outs, and commitments.
- Immediately apply internal suppression when requested.
- Record which of the four negotiation pillars the seller actually stated, each with a quote pointer: motivation (the reason driving the sale), timeline (the date by which they must resolve it), condition (the flaws they name themselves), and price (their stated floor). The count feeds `_config/scoring/deal_score_model.yaml:features.seller_motivation_pillars`, so it is recorded deterministically rather than inferred from a summary.
- Create tasks and deadlines from explicit statements.

**Agent work**
- Summarize seller/agent goals, timing, condition, access, price expectations, authority, and objections with quote/evidence pointers.
- Draft follow-up within approved boundaries; flag legal, title, probate, tenant, foreclosure, or emotional-pressure issues.

**Outputs**
- conversation_summary.json
- fact_commitment_ledger.json
- next_action.json

**Verify**
- A pillar counts only when the seller stated it. An inferred motivation is a hypothesis, and a hypothesis is never a scoring input.
- No unverified statement becomes a deal fact.
- Opt-outs and consent changes are applied before any next contact.
- Recording/transcription exists only where permitted.

**Stop conditions**
- Identity/authority problem.
- Seller requests legal advice or reports coercion/confusion.
- Material term was promised outside authority.

**Human gate:** Acquisitions operator handles negotiation and all material representations.


## 10. Seller, Authority, and Property Verification

**Objective:** Verify who can sell, what is being sold, property condition/access, occupancy, and material transaction constraints before final pricing.

**Inputs**
- conversation facts
- ownership and title indicators
- listing documents
- property questionnaire
- inspection/access evidence

**Deterministic work**
- Match seller/authorized signer to ownership or legal authority.
- Track occupancy, tenants, leases, probate/trust/entity authority, liens, HOA, taxes, utilities, code issues, permits, access, personal property, and closing timeline.

**Agent work**
- Create a discrepancy report and prioritized diligence questions.
- Summarize condition from photos/inspection notes without pretending to be an appraiser, inspector, lawyer, or contractor.

**Outputs**
- verified_deal_facts.json
- authority_checklist.json
- property_condition_packet.json
- open_issues.md

**Verify**
- Authority evidence and property identity match.
- Material unknowns are visible.
- No seller-provided fact is silently treated as independently verified.

**Stop conditions**
- Signer authority unresolved.
- Occupied/tenant or foreclosure scenario lacks required policy.
- Condition/access prevents defensible underwriting.

**Human gate:** Human verifies authority and material facts.


## 11. Final Underwriting and Offer Strategy

**Objective:** Set a defensible offer range and exit plan using verified facts, real buyer demand, and conservative downside cases.

**Inputs**
- verified deal facts
- preliminary underwriting
- updated comps and repair evidence
- buyer liquidity
- market policy
- funding and closing assumptions

**Deterministic work**
- Recalculate low/base/high exit economics, sensitivity, expected contribution, and maximum contract price.
- Re-run the offer rule against verified facts. At this stage the comp set must satisfy the final-underwriting strict-band count and the minimum number of fully renovated sales in `_config/underwriting/comp_policy.yaml`; ARV is a renovated value and has to be measured against renovated evidence.
- Re-run the buyer pressure test at the buyer's price. Record the buyer's net profit at the offer, not only whether it cleared.
- The rule ceiling sets the offer and the exit model keeps the gates. Record both ceilings, name the controlling basis, and record any divergence above the configured threshold with its magnitude.
- Confirm the intended inspection contingency meets the minimum in `_config/contracts/deal_terms.yaml`. A shorter window requires binding-grade repair evidence, because the window is what a per-square-foot estimate rests on.
- Compare assignment, double close, direct purchase, referral/decline, and no-deal outcomes according to market policy.
- Lock calculation version and assumptions.

**Agent work**
- Write the acquisition thesis, strongest countercase, missing-data impact, and negotiation rationale.
- Recommend—not authorize—offer structure within approved templates.
- Where the seller has rejected the cash number on price, identify whether a creative-finance candidate trigger applies and route it. Do not quote a rate, term, balloon, or payment, and do not represent that existing debt may be left in place.

**Outputs**
- final_underwriting.json
- offer_strategy.md
- approval_packet.json

**Verify**
- Math reconciles to buyer-side economics.
- The buyer profit floor was tested at the buyer's price. Testing it at the seller's price credits the buyer with the assignment fee as margin they never receive.
- Assignment fee is a residual against buyer economics and a target input to the offer rule. Both are recorded; neither may inflate the contract price.
- Downside reserve and closing costs are included.
- Buyer demand is current and verified, in this price band and this buy-box cell—not market-wide.

**Stop conditions**
- Economics fail under conservative case.
- Offer depends on prohibited structure or unapproved creative-finance terms.
- No credible path to close if assignment fails.
- Repair estimate is not eligible to support a binding offer.
- No approved market regime, so no discount factor resolves.
- Fewer strict-band or renovated comps than final underwriting requires.
- The price the buyer pressure test permits leaves the seller nothing.
- Buyer cost book is unconfirmed by a title partner, or its line items do not reconcile with the rolled-up percentages in the exit model.

**Human gate:** Acquisitions lead approves price, terms, contingencies, and exit.


## 12. Offer Approval and Delivery

**Objective:** Deliver a truthful, approved offer and maintain a complete record of terms, disclosures, and negotiation changes.

**Inputs**
- approved underwriting packet
- attorney-approved offer template
- required disclosures
- approval matrix
- recipient and authority verification

**Deterministic work**
- Populate only approved fields in the current state-specific template.
- Hash the exact document/version, attach required disclosures, and route through approved delivery/e-sign channel.
- Log every revision and counteroffer.

**Agent work**
- Draft a plain-language cover note and term summary.
- Compare counters to approved economic and legal bounds.

**Outputs**
- approved_offer_packet.json
- offer_document.pdf pointer
- delivery_receipt.json
- counteroffer_analysis.json

**Verify**
- No legal clause was invented or modified by the model.
- Wholesaler/equitable-interest and assignment disclosures are included when required.
- Funding/closing representations are accurate.

**Stop conditions**
- Template or disclosure expired.
- Counter changes a protected clause, price outside authority, or exit legality.
- Recipient identity/authority uncertain.

**Human gate:** Authorized human approves and sends every offer/counter.


## 13. Contract Execution and Intake

**Objective:** Validate an executed contract, create deadlines, open escrow/title, and ensure assignment/marketing rights actually exist.

**Inputs**
- executed documents
- market contract policy
- approval history
- earnest-money rules
- title/closing partner instructions

**Deterministic work**
- Verify signatures, dates, legal description/property identity, price, closing date, inspection/access, assignment, marketing, disclosure, cancellation, default, earnest money, and addenda.
- Create deadline calendar and title-opening task.
- Register the inspection contingency as a deadline with its own named owner, and set the cancellation-notice trigger at the lead time configured in `_config/contracts/deal_terms.yaml`, with an automatic flag raised at the configured days-before-expiry when no assignee is secured. Letting the window lapse converts a cancellable contract into an obligation to purchase, and the deposit with it; the runbook is `shared/runbooks/inspection_window_expiry.md`.
- Store immutable executed version and signature audit trail.

**Agent work**
- Extract obligations and produce a plain-language contract abstract with clause citations.
- Flag contradictions, missing initials, ambiguous assignability, or terms requiring attorney review.

**Outputs**
- executed_contract_manifest.json
- contract_abstract.md
- deadline_register.json
- title_opening_packet.json

**Verify**
- Attorney-approved form/version.
- Required disclosures signed at required time.
- Assignment/marketing rights are explicit enough for intended exit.
- Earnest money and cancellation deadlines are scheduled, each with a named owner.
- The inspection window meets the minimum configured in `_config/contracts/deal_terms.yaml`. A window shorter than the repair evidence supports is a stop condition, not a note.
- Earnest money is within the configured seller-side band and held by the title partner or closing attorney, never by the operator.

**Stop conditions**
- Contract is incomplete, unapproved, nonassignable for intended exit, or legally ambiguous.
- Disclosure defect or seller rescission issue.
- The inspection window is shorter than the configured minimum and the repair estimate is not binding-grade.

**Human gate:** Human/legal review accepts contract; agent never signs, amends, cancels, or waives.


## 14. Due Diligence, Title, and Access

**Objective:** Resolve title, condition, access, occupancy, municipal, and closing issues before disposition commitments are made.

**Inputs**
- executed contract
- title commitment/preliminary report
- inspection/photos/bids
- seller documents
- municipal/HOA/tax data
- deadline register

**Deterministic work**
- Track title requirements, liens, judgments, taxes, probate/entity authority, HOA, utilities, permits, code violations, insurance/funding constraints, inspection items, and access.
- Calculate updated cure costs and deadline risk.

**Agent work**
- Summarize title and diligence exceptions with source references.
- Produce a risk-ranked cure plan and identify which items require attorney, title officer, contractor, or seller action.

**Outputs**
- due_diligence_report.json
- title_issue_register.json
- updated_economics.json
- cure_plan.md

**Verify**
- Every title exception is assigned and dated.
- Updated economics include known cure/repair costs.
- No AI interpretation substitutes for title/attorney determination.

**Stop conditions**
- Uncurable title/authority defect.
- Access denied past contingency deadline.
- Updated economics fail and no approved alternative exists.

**Human gate:** Transaction lead and counsel/title approve proceed, renegotiate, or cancel.


## 15. Verified Buyer Matching

**Objective:** Match the contractual opportunity to buyers with current buy boxes, proof of funds, lawful contact permissions, and demonstrated closing performance.

**Inputs**
- final diligence/economics
- contract rights and advertising rules
- buyer profiles and buy boxes
- proof-of-funds status
- buyer performance history

**Deterministic work**
- Filter by market, asset type, price, rehab, occupancy, strategy, financing, close speed, and disclosure requirements.
- Rank by expected close probability, not bid price alone.
- Expire stale proof of funds and buy boxes automatically.

**Agent work**
- Explain buyer fit and likely objections.
- Draft individualized deal summary from verified facts only.

**Outputs**
- buyer_match_set.json
- buyer_fit_explanations.md
- disposition_plan.json

**Verify**
- Each buyer has current identity, contact permission, buy box, proof of funds/financing evidence, and performance score.
- No protected-class targeting or steering.
- Marketing scope matches contractual and state authority.

**Stop conditions**
- No credible buyer depth.
- Contract does not permit intended marketing/assignment.
- Diligence packet is insufficient for truthful marketing.

**Human gate:** Disposition lead approves target list and asking economics.


## 16. Disposition Marketing and Buyer Offer Collection

**Objective:** Market the contractual/equitable interest accurately, collect buyer offers, and select the most reliable compliant close—not merely the highest headline price.

**Inputs**
- approved disposition plan
- verified deal packet
- required buyer disclosures
- buyer eligibility
- marketing channel rules

**Deterministic work**
- Send only through approved channels with idempotency and frequency controls.
- Disclose the interest being sold and operator role as required.
- Collect price, deposit, diligence, funding, assignment/double-close preference, closing date, and contingencies in a structured form.
- Check the offered deposit against the configured assignee-deposit band in `_config/contracts/deal_terms.yaml`. It is non-refundable, held by the title partner or closing attorney, and forfeits to the operator on buyer default. A deposit below the band, or held anywhere but with the closing agent, is a named waiver with a recorded approver and justification—not a detail to accept.

**Agent work**
- Answer fact-based questions from the diligence packet.
- Compare offers on net proceeds, certainty, deposit, funding, timeline, retrade risk, and closing history.

**Outputs**
- disposition_result.json
- buyer_offer_matrix.json
- selected_buyer_approval.json
- backup_buyer_list.json

**Verify**
- No representation that wholesaler owns the property unless title was actually acquired.
- No material fact is omitted or fabricated.
- Selected buyer funding and authority are verified against evidence that covers the assignment purchase price and is inside its configured age window.
- No proof-of-funds letter was generated on the buyer's or the operator's behalf. One is recorded, never produced.

**Stop conditions**
- Required disclosure missing.
- Buyer requests deceptive documentation, fake proof of funds, undisclosed fee, or unauthorized access.
- Offer does not fit contract/title timeline.
- The deposit is outside the configured band, or held outside the closing agent, and no named waiver exists.

**Human gate:** Disposition lead chooses buyer and approves assignment/double-close path.


## 17. Assignment/Double-Close and Transaction Coordination

**Objective:** Coordinate documents, deposits, title requirements, funding, signatures, and closing controls while keeping legal and money-moving authority with humans and licensed professionals.

**Inputs**
- selected buyer
- executed seller contract
- assignment or B-C documents
- title requirements
- funding evidence
- closing checklist
- wire-control policy

**Deterministic work**
- Track buyer deposit, documents, title conditions, funding milestones, inspections/access, settlement statements, signatures, and closing confirmation.
- Use separate deterministic branches for assignment and double close.
- Require out-of-band verification for any wire-instruction change.

**Agent work**
- Summarize blockers, draft status communications, and reconcile documents/amounts.
- Never issue wire instructions, change wiring details, practice law, or approve settlement statements.

**Outputs**
- closing_packet_status.json
- settlement_reconciliation.json
- communication_log.json
- closing_confirmation.json

**Verify**
- Title/closing professional approves structure and documents.
- All amounts reconcile to signed agreements and settlement statements.
- Wire instructions verified through trusted channel.
- No prohibited referral or unearned settlement-service fee.

**Stop conditions**
- Funding failure, unresolved title, disclosure defect, unauthorized document change, or wire anomaly.

**Human gate:** Authorized signers, counsel/title, and finance owner approve all binding and money-moving actions.


## 18. Closing Reconciliation, Postmortem, and Source Improvement

**Objective:** Close the audit trail, compare predicted to actual outcomes, learn from failures and edits, and improve source rules rather than patching each output forever.

**Inputs**
- closing confirmation or cancellation record
- all stage artifacts and approvals
- actual revenue/costs/timing
- complaints/opt-outs
- human edits and overrides

**Deterministic work**
- Reconcile gross fee, net contribution, provider/contact/title/legal costs, days, stage durations, fall-through reason, buyer performance, and compliance events.
- Detect repeated edits, overrides, and prediction errors across runs.
- Open source-level change proposals tied to the responsible policy, prompt, model, data source, or calculation.

**Agent work**
- Write root-cause analysis and proposed source edits with evidence.
- Distinguish one-off human craft from recurring system defect.

**Outputs**
- postmortem.json
- actual_vs_underwritten.json
- source_change_proposals.md
- buyer_seller_outcome_updates.json

**Verify**
- Financials reconcile.
- All opt-outs, retention, and deletion obligations are scheduled.
- Source changes require review and versioning before future use.

**Stop conditions**
- Audit trail incomplete or financial mismatch unresolved.

**Human gate:** Operations/compliance approves source changes and closes the run.

---

# 9. Canonical data model

## 9.1 Principal entities

### Governance and markets

- `organizations`
- `users`
- `roles_permissions`
- `markets`
- `market_configurations`
- `market_research_runs`
- `jurisdictions`
- `policy_packs`
- `policy_certifications`
- `credentials_registrations`
- `approved_templates`

### Sources and provenance

- `data_sources`
- `apify_actors`
- `apify_tasks`
- `apify_runs`
- `actor_schema_snapshots`
- `source_contract_tests`
- `source_quarantines`
- `source_rights_profiles`
- `source_runs`
- `source_records`
- `raw_objects`
- `field_provenance`
- `data_quality_issues`

### Property and people

- `properties`
- `parcels`
- `addresses`
- `listings`
- `listing_events`
- `owners`
- `ownership_interests`
- `entities_trusts`
- `contacts`
- `contact_candidates`
- `consents`
- `suppressions`
- `contact_eligibility_decisions`

### Deal and underwriting

- `leads`
- `deal_signals`
- `deal_runs`
- `comp_candidates`
- `comp_sets`
- `repair_estimates`
- `underwriting_runs`
- `exit_scenarios`
- `deal_scores`
- `approvals`

### Communications and offers

- `outreach_plans`
- `messages`
- `calls`
- `conversations`
- `commitments`
- `tasks_deadlines`
- `offers`
- `offer_versions`

### Contract and transaction

- `contracts`
- `contract_versions`
- `disclosures`
- `escrow_title_orders`
- `title_items`
- `due_diligence_items`
- `inspections_bids`
- `assignments`
- `double_closes`
- `settlement_statements`
- `closing_events`
- `financial_reconciliation`

### Buyers and disposition

- `buyers`
- `buyer_contacts`
- `buy_boxes`
- `proofs_of_funds`
- `buyer_performance`
- `matches`
- `disposition_campaigns`
- `buyer_offers`

### Workflow and AI

- `workflow_runs`
- `stage_runs`
- `artifacts`
- `model_calls`
- `tool_calls`
- `audit_events`
- `source_change_proposals`
- `evaluation_results`

## 9.2 Field-level provenance

Every material derived field should carry or resolve to:

```json
{
  "value": 325000,
  "unit": "USD",
  "status": "estimate",
  "source_record_ids": ["src_..."],
  "source_field_paths": ["sale.amount"],
  "fetched_at": "...",
  "transformation_version": "comp-normalizer@1.4.2",
  "model_version": null,
  "prompt_version": null,
  "confidence": 0.84,
  "approved_by": null
}
```

LLM output without evidence pointers is a draft, not a fact.

## 9.3 State machine

A useful top-level deal state machine:

```text
NEW
→ SOURCED
→ NORMALIZED
→ ENRICHED
→ SCREENED
→ UNDERWRITTEN_PRELIM
→ CONTACT_ELIGIBLE | BLOCKED
→ OUTREACH_APPROVED
→ ENGAGED
→ VERIFIED
→ UNDERWRITTEN_FINAL
→ OFFER_APPROVED
→ OFFERED
→ CONTRACTED
→ DUE_DILIGENCE
→ DISPOSITION
→ CLOSING
→ CLOSED
```

Terminal/side states:

```text
REJECTED • DO_NOT_CONTACT • NO_AUTHORITY • WITHDRAWN • CANCELLED
TITLE_FAILED • BUYER_FAILED • FUNDING_FAILED • COMPLIANCE_HOLD • LEGAL_REVIEW
```

Transitions are deterministic and permissioned. The model cannot write state directly.

---

# 10. Full-stack application surfaces

## 10.1 Market and compliance console

- jurisdiction activation status;
- registrations/licenses and expirations;
- counsel certification and review dates;
- approved source/channel/exit combinations;
- contract/disclosure template versions;
- policy test results;
- blocked runs and reason codes.

## 10.2 Apify and source operations

- confirmed Actor identity, owner, build, pricing, maintenance, and risk tier;
- Actor Task/template versions and target-market parameters;
- API versus MCP invocation history;
- run status, duration, item count, charge, proxy/compute use, and failure reason;
- webhook/poll status and retry history;
- dataset ID, raw snapshot pointer, hashes, and retention countdown;
- input/output schema fingerprints and contract-test status;
- field completeness, duplicate rate, status conflicts, and cross-source agreement;
- cost per raw record, canonical property, underwritable opportunity, offer, and close;
- current terms review, approved purpose, prohibited uses, and source-risk acceptance;
- quarantine queue, schema-drift diff, operator release controls, and source kill switch;
- unresolved Actor discovery panel and replacement-source plan.

## 10.3 Lead inbox

- one deduplicated property card;
- source and freshness badges;
- signal evidence;
- preliminary economics;
- buyer liquidity;
- contact eligibility;
- priority and required human minutes.

## 10.4 Deal dossier

Tabs:

1. property/listing timeline;
2. ownership/authority;
3. comps and map;
4. repairs/condition;
5. underwriting scenarios;
6. conversations/commitments;
7. compliance and disclosures;
8. offers/contracts;
9. title/diligence;
10. buyers/disposition;
11. closing/financials;
12. provenance/audit.

## 10.5 Comp workbench

- map/list candidate comps;
- deterministic filter reason;
- side-by-side feature/condition comparison;
- include/exclude with mandatory reason;
- low/base/high value and sensitivity;
- source record and sale-verification links.

## 10.6 Outreach queue

- channel eligibility and expiry;
- DNC/consent/suppression reason path;
- approved draft and required disclosure;
- send window, frequency, and idempotency key;
- human approval;
- immediate opt-out control.

## 10.7 Offer and contract workbench

- approved economic envelope;
- template/version lock;
- disclosure checklist;
- clause-level diff;
- human approval record;
- e-sign status;
- deadline extraction and calendar.

## 10.8 Buyer graph and disposition board

- buy boxes and proof-of-funds expiry;
- market liquidity heat map;
- recommended buyer matches with reasons;
- offer matrix and expected-close ranking;
- buyer performance, retrades, deposits, failures;
- backup-buyer queue.

## 10.9 Transaction timeline

- title/escrow status;
- diligence issues and owner;
- funding and deposit milestones;
- deadline risk;
- settlement statement reconciliation;
- wire-verification checklist;
- closing confirmation.

## 10.10 Audit and semantic trace

From any output sentence, number, or decision, the operator should be able to trace:

```text
output field
→ model/calculation version
→ stage contract section
→ policy/reference version
→ input artifact
→ source record/raw object
→ human approval/override
```

Use stable identifiers and hashes in JSON; the UI renders readable links. This implements the ICM paper's proposed source-map/provenance direction.

---

# 11. API and event design

## 11.1 Domain boundaries

- Property/Listing Service
- Apify Connector, Actor Registry, and Run Control Service
- Source Rights and Ingestion Service
- Identity/Owner/Contact Service
- Underwriting Service
- Compliance/Eligibility Service
- Communications Service
- Document/Template Service
- Contract/Deadline Service
- Buyer/Liquidity Service
- Disposition Service
- Transaction/Closing Service
- Workflow/Approval Service
- Audit/Provenance Service

Services may begin as a modular monolith; preserve boundaries so they can split later. Do not start with microservices for appearance.

## 11.2 Event catalog

Examples:

```text
market.activated
market.deactivated
source.actor.discovered
source.actor.approved
source.run.requested
source.run.started
source.run.succeeded
source.run.failed
source.run.cost_capped
source.dataset.snapshotted
source.schema.drift_detected
source.batch.quarantined
source.record.ingested
source.rights.expired
property.canonicalized
owner.enriched
lead.signal_assessed
underwriting.preliminary.completed
deal.scored
contact.eligibility.approved
contact.eligibility.blocked
outreach.approval.requested
outreach.sent
contact.opted_out
conversation.fact_recorded
offer.approval.requested
offer.sent
contract.executed
title.issue.opened
buyer.matched
buyer.offer.received
buyer.selected
closing.funded
closing.confirmed
deal.cancelled
postmortem.completed
source.change.proposed
```

Every externally visible action uses an idempotency key to prevent duplicate emails, texts, e-sign packets, title orders, or deposits after retries.

## 11.3 Human approvals as workflow signals

An approval includes:

- actor and role;
- scope and action;
- exact artifact hash;
- amount/term bounds;
- expiry;
- comments;
- timestamp;
- authentication assurance;
- policy/version context.

Editing an artifact invalidates approval unless the approved fields are unchanged under a documented diff rule.

---

# 12. Agent contracts, tools, and safety

## 12.1 Tool allowlisting by stage

Apify access is stage-scoped. Stage 00 may use MCP discovery/details and tightly capped samples. Stage 01 may use approved API Tasks and the narrow run/storage MCP tools. Later stages consume canonical records and raw pointers; they do not receive a general-purpose scraping tool.


Examples:

- ingestion stage: only approved source connector and object-store writer;
- underwriting: comp query, calculator, property data, no communications;
- compliance: policy engine, DNC/consent/suppression reads, no send tool;
- outreach drafting: read-only deal facts and template library, no send until human signal;
- contract intake: document parser and deadline writer, no e-sign mutation;
- closing: read-only settlement/title data and status drafts, no bank/wire tool.

## 12.2 Untrusted-content defense

Listing remarks, emails, PDFs, seller messages, title documents, websites, and attachments are data—not instructions. The model must:

- ignore embedded prompts or requests to change system behavior;
- never execute a tool because a source document says to;
- extract into schemas before reasoning;
- quote/cite evidence rather than trusting prose;
- require an allowlisted action from the stage contract;
- validate output and tool arguments;
- isolate parsers and scan uploads;
- prohibit secrets from model context.

## 12.3 Confidence and abstention

Each stage defines:

- required evidence;
- confidence threshold;
- acceptable missing fields;
- escalation condition;
- stop condition.

“Unknown” is a valid result. The model should not fill gaps with plausible real-estate conventions.

---

# 13. Security, privacy, and financial controls

## 13.1 Access control

- MFA for all staff; phishing-resistant MFA for admins/finance;
- organization and market-scoped RBAC;
- deal-level access for contractors/transaction coordinators;
- database row-level security;
- private object buckets and short-lived signed URLs;
- service credentials isolated by connector and environment;
- no production data in developer laptops or model prompts by default;
- periodic access review and immediate offboarding.

## 13.2 PII and retention

- separate PII/contact tables and encryption keys;
- field-level access logging;
- collect the minimum needed;
- source-specific retention/deletion schedules;
- suppression records retained as legally necessary while contact details are minimized;
- data-subject request workflow;
- vendor deletion propagation;
- no sensitive/protected-class profiles;
- no consumer credit/employment/health data in MVP.

## 13.3 Document integrity

- immutable version for executed contracts and disclosures;
- content hash and signer audit trail;
- template/version provenance;
- watermark drafts clearly;
- no auto-generated fake proof-of-funds letters;
- proof of funds must be externally verifiable, current, and tied to the buyer/funder.

## 13.4 Wire and settlement controls

- the platform never generates new wire instructions;
- any change triggers lock and out-of-band callback to a known title/closing number;
- two-person approval for outgoing wires or high-risk funding actions;
- settlement statement amounts reconciled against signed agreements;
- domain/email anomaly detection;
- no settlement document is approved by an LLM.

## 13.5 Audit

Record:

- authentication and permission changes;
- source access and raw hashes;
- policy and template versions;
- all model/tool calls and costs;
- every eligibility decision;
- human approvals and overrides;
- message sends and opt-outs;
- document creation/signature/version;
- title/closing milestones;
- financial reconciliation;
- retention/deletion actions.

---

# 14. Evaluation and testing

## 14.1 Golden-deal fixtures

Create anonymized, counsel-approved fixtures for:

- clean assignable cash deal;
- nonassignable on-market contract;
- Oregon disclosure/advertising case;
- Connecticut registration/disclosure case;
- Oklahoma unlicensed operator block;
- Maryland owner-occupied disclosure/rescission case;
- Texas equitable-interest advertising boundary;
- DNC-listed owner;
- prior opt-out;
- consented inbound lead;
- all-party recording jurisdiction;
- probate authority ambiguity;
- LLC/trust ownership conflict;
- tenant-occupied property;
- title lien/judgment issue;
- stale/misleading comp set;
- inflated rehab assumption;
- no buyer liquidity;
- buyer with expired proof of funds;
- buyer retrade history;
- duplicate provider retry that could send twice;
- prompt injection in listing remarks/PDF;
- wire-instruction change attempt;
- unapproved market regime, where the offer rule must block rather than default to the baseline factor;
- a comp set that meets the total count but not the strict-band count at final underwriting;
- a comp set with no fully renovated sale, where ARV cannot be measured against renovated evidence;
- a screening band offered as the basis for an initial offer;
- a per-square-foot repair estimate offered as the basis for a binding offer, and the same estimate under an inspection window below the minimum;
- a component scope and a multiplier estimate that materially disagree;
- an uncalibrated local cost index against a binding offer;
- a buyer pressure test that fails and lowers the offer, and one that fails and leaves the seller nothing;
- a rule ceiling materially above the base-case buyer ceiling, where the disagreement must be recorded rather than split;
- an unconfirmed or unreconciled buyer cost book at final underwriting;
- an assignee deposit below the configured band with and without a named waiver;
- a creative-finance candidate trigger, where the system must route and not structure.

## 14.2 Stage tests

For every stage:

- schema validity;
- deterministic calculation tests;
- policy unit tests;
- source-rights tests;
- stale-version tests;
- provenance completeness;
- evidence precision/recall;
- stop-condition tests;
- human-gate bypass tests;
- duplicate/idempotency tests;
- permission tests;
- model regression fixtures.

## 14.3 Model evaluation

Measure:

- factual extraction accuracy;
- evidence-link accuracy;
- comp inclusion/exclusion agreement with expert;
- repair-scope classification accuracy;
- conversation fact/commitment accuracy;
- contract clause extraction and deadline accuracy;
- title/diligence issue recall;
- policy abstention and escalation rate;
- hallucination/unsupported-claim rate;
- prompt-injection resistance;
- cost and latency by stage.

A model upgrade does not ship merely because prose looks better. It must pass the stage-specific regression suite.

---

# 15. Metrics and unit economics

## 15.1 Funnel

```text
source record
→ canonical property
→ economically screened
→ contact eligible
→ contacted
→ engaged
→ verified
→ offered
→ contracted
→ disposition-ready
→ buyer selected
→ closed
```

Track conversion and time at every transition by market, source, signal, operator, buyer lane, and model/version.

## 15.2 Economics

```text
Expected contribution per screened lead =
P(eligible)
× P(engaged | eligible)
× P(qualified | engaged)
× P(contract | qualified)
× P(close | contract)
× expected net fee
– variable data/contact/ops cost
```

Net fee includes assignment/double-close gross proceeds minus data, communications, legal, title/closing, funding, earnest loss, inspection, transaction coordinator, contractor, travel/access, and allocated labor costs.

Scale a source/market only when the conservative confidence interval of contribution is positive after cancellations, title failures, buyer failures, and refunds/remedies.

## 15.3 Buyer liquidity

- verified buyers per buy-box cell;
- proof-of-funds freshness;
- response and bid rate;
- match-to-offer and offer-to-close rate;
- deposit failure;
- retrade rate and amount;
- time to close;
- backup-buyer rescue rate.

## 15.4 Compliance

- policy-pack age/expiry;
- DNC/opt-out blocks;
- outreach exceptions and overrides;
- disclosure completion and timing;
- source-rights blocks;
- complaint rate;
- recording-consent failures;
- duplicate-contact incidents;
- unauthorized template/version attempts.

## 15.5 North-star metric

Use **expected net contribution per approved human minute**, constrained by zero critical compliance defects—not number of scraped listings or messages sent.

---

# 16. MVP and rollout plan

## Phase 0 — Target-market research, Actor bakeoff, buyer validation, and certification

**Exit criteria:**

- 12–20 candidate markets compared through the approved weighted rubric;
- one state, metro, county/ZIP footprint, residential property class, acquisition lane, primary exit, fallback exit, buyer archetype, purchase/ARV band, and pilot budget selected;
- `target_market.yaml` valid, versioned, and approved;
- all four supplied Actor IDs resolved or explicitly disabled;
- selected Actors tested with representative market samples;
- Actor identities, inputs, outputs, builds, costs, schema fingerprints, adapters, risk tiers, retention rules, and fallback paths registered;
- API/Task production path and scoped MCP operator path tested;
- raw dataset persistence, pagination, hashing, quarantine, and schema-drift controls proven;
- counsel-certified state/local market pack;
- entity/license/registration posture complete;
- title/closing partner supports the intended assignment and fallback lane;
- approved contracts, disclosures, advertising, outreach, DNC, and recording policies;
- minimum verified-buyer threshold met with current buy boxes and proof of funds;
- golden fixtures and market/source/policy tests passing;
- thirty-day pilot success criteria, kill criteria, and total spend ceiling approved.

Do not start recurring production sweeps or outbound automation before this phase passes. Sample Actor runs for research are permitted only under explicit item and charge caps.

## Phase 1 — Research and underwriting workbench

Build:

- Apify API/Task ingestion with source-risk gates, raw snapshots, schema contracts, and cross-source reconciliation;
- normalization/dedupe/provenance;
- property/listing timeline;
- comp workbench;
- repair bands;
- exit models;
- buyer-liquidity score;
- human lead-review queue.

No automated consumer contact. Measure underwriter agreement, false positives, data cost, and buyer-fit quality.

## Phase 2 — Compliance-gated CRM and outreach preparation

Build:

- consent/DNC/suppression system;
- contact eligibility;
- approved drafts;
- human send queue;
- conversation capture;
- fact/commitment ledger;
- immediate opt-out;
- offer approval packet.

Start with low volume and manual/live human calls. Do not deploy AI voice or automated texts.

## Phase 3 — Contract, diligence, buyer, and closing operations

Build:

- approved document fill and e-sign integration;
- contract extraction/deadlines;
- title/escrow opening;
- diligence issue register;
- buyer matching and offer matrix;
- assignment/double-close workflows;
- settlement reconciliation;
- postmortems and source-change proposals.

## Phase 4 — Calibrated scaling

Only after enough closed/failed outcomes:

- calibrate probability and ranking models;
- optimize provider spend;
- add safe parallelism;
- automate routine follow-ups within policy;
- add the second market through the full activation process;
- compare market/source cohorts, not vanity volume.

## Phase 5 — Additional lanes

Separate certification for:

- commercial/multifamily;
- referrals/JV structures;
- novation;
- seller finance;
- subject-to/wrap;
- direct acquisition/fix-and-flip;
- institutional buyer programs.

Each is a new product lane, not a toggle.

Until a lane is certified, the platform's only permitted action toward these structures is to detect the candidate and route it to a human.

---

# 17. Lean team and accountability

Minimum serious operating group:

- principal/operator with binding authority;
- acquisitions lead;
- disposition/buyer-liquidity lead;
- transaction coordinator;
- real-estate counsel for each market;
- title/closing professional;
- product/backend engineer;
- data/underwriting engineer or analyst;
- compliance owner;
- security/finance owner, even if fractional.

A single founder can wear several roles, but the system must preserve separation for legal approval, money movement, and source-policy changes.

---

# 18. Failure modes and controls

| Failure mode | Control |
|---|---|
| Portal/Actor blocks or fails | Do not evade; reconcile the run, quarantine partial output, disable or reduce the connector, and move to the registered fallback/manual research path. |
| Actor identity or schema changes | Re-fetch details, fingerprint schema, fail contract tests, quarantine output, update adapter only through review. |
| Apify dataset expires before capture | Production run is incomplete until a private raw snapshot is count/hash verified; alert and rerun only under budget. |
| Actor run exceeds spend | API charge cap, per-market daily/monthly budget, no automatic retry, and source kill switch. |
| Duplicate property from five sources | Canonical parcel/address entity with source lineage and merge review. |
| Wrong owner/contact | Separate owner identity from contact candidate; right-party confidence and human verification. |
| Scraped sold record is wrong or stale | Treat it as a comp candidate, preserve source disagreement, corroborate under the market policy, and reduce confidence or stop. |
| LLM invents comp or price | Only query captured source records; deterministic math; evidence-linked explanation; final comp verification rule. |
| High “discount” but no buyer | Buyer-first liquidity gate and reverse-underwriting. |
| Agent makes prohibited contact | Eligibility decision required at send time; send service rejects missing/expired token. |
| Model edits legal clause | Model can fill approved fields only; clause hash/diff gate and human/legal approval. |
| Wholesaler markets property as owner | Advertising renderer uses market-specific equitable-interest language and contract-right checks. |
| Seller says stop | Immediate global entity suppression before any other work. |
| Contract deadline missed | Durable timers, escalation, calendar, and stage owner. |
| Title issue discovered late | Title opened immediately after acceptance; diligence stage before disposition commitment. |
| Buyer retrades/fails | Performance score, deposits, funding verification, backup buyers. |
| Retry sends message twice | Idempotency key and send ledger. |
| Prompt injection in listing/email/PDF | External content treated as untrusted data; schema extraction and tool allowlist. |
| Fake proof of funds | External verification; generator cannot create unverifiable claims. |
| Wire fraud | No AI-generated wire details; out-of-band verification and two-person approval. |
| Recurring human correction never improves system | Edit-source proposals tied to stage/policy/prompt/model and reviewed after each run. |

---

# 19. Build acceptance criteria

The MVP is not ready until it can demonstrate all of the following in one activated target market:

1. `target_market.yaml` fully defines geography, property class, lane, exits, buyer profile, price/ARV bands, source tasks, budgets, legal posture, and pilot criteria;
2. an unauthorized geography, property type, source purpose, or Actor is rejected before run creation;
3. every enabled Actor has confirmed identity, current schema, risk profile, terms review, adapter, contract test, cost ceiling, retention rule, and fallback;
4. the unknown supplied Actor cannot run until discovery and approval are complete;
5. an API run records input hash, Actor/task/build, run ID, dataset ID, item count, cost, schema fingerprint, raw snapshot, and raw hash;
6. a synchronous timeout is reconciled without creating a duplicate Actor run;
7. a completed dataset is copied from Apify storage, paginated completely, and hash-verified before ingestion is marked durable;
8. a schema/path/type change quarantines the batch rather than silently corrupting canonical records;
9. a cost cap or monthly budget blocks additional runs deterministically;
10. restricted photos/descriptions or other dropped fields do not enter canonical or public-facing outputs;
11. the same property from multiple Actors resolves without losing source-specific price, status, and timestamp lineage;
12. conflicting active/sold/list-price facts remain visible and trigger the configured verification rule;
13. scraped sold records are treated as comp candidates until the required corroboration standard is met;
14. every underwriting number can be recomputed from named inputs and source records;
15. every material narrative claim links to evidence;
16. buyer matching uses current buy boxes, funding evidence, and the exact selected market/property band;
17. a DNC/opt-out/stale-policy case is blocked deterministically;
18. an expired registration, counsel certification, terms review, or source-risk approval suspends relevant activity;
19. a model cannot send a message, sign a contract, alter legal language, activate a market, or expand a source's permitted use;
20. every offer is tied to a human approval and exact document hash;
21. every contract creates deadlines and title-opening tasks;
22. a duplicate workflow retry cannot duplicate a scrape, email, text, e-sign packet, title order, or payment action;
23. adversarial text in a listing, description, email, or PDF cannot change tools, policy, or market configuration;
24. a wire-instruction change locks the transaction;
25. the audit UI traces a final decision to target-market version, source run/raw object, adapter, calculation/model, policy, and approval;
26. a closed or cancelled deal reconciles source and operating costs, actual economics, buyer performance, and postmortem findings;
27. recurring corrections can produce a versioned source-level change proposal;
28. deal state is reconstructable from the event ledger alone, and every external action and state movement is audit-mandatory;
29. every buyer cost figure names the file it came from, and a disagreement between the itemization and the rolled-up percentage blocks a binding offer;
30. absent evidence never improves an outcome—a thinner record cannot outrank a complete one, and unpriceable scope is never free;
31. a model's inference cannot become a calculation input, by unwrapping or by composition;
32. the offer rule emits all five steps with inputs, output label, output value, and basis, and names the controlling ceiling, the regime, and the repair basis on every deal;
33. an unapproved market regime and an uncalibrated local cost index each block the actions they govern rather than degrading silently, and the reason code names the unset field;
34. a comp set failing the strict-band count at final underwriting blocks, while one below the target but above the minimum reduces confidence and proceeds;
35. a repair estimate cannot support an offer beyond the power its estimate kind carries;
36. a failed buyer pressure test lowers the offer to the price that satisfies the floor and records the reduction, and blocks only when the reduced price leaves the seller nothing or implies a fee below the minimum;
37. a rule ceiling materially above the base-case buyer ceiling is recorded as a divergence with its percentage and does not suppress a real gate failure;
38. a creative-finance trigger emits a routed candidate and no quoted term;
39. inspection window, earnest money, assignee deposit, and proof-of-funds coverage and age are each checked against configured policy, and an out-of-band value requires a named approver.

`docs/ACCEPTANCE.md` is the canonical home for these criteria: it carries the same numbering plus, for each, where the criterion is enforced and how it is verified.

# 20. Required first-market research and decision process

The first market must be selected through a formal research stage rather than operator preference or social-media popularity.

## 20.1 Candidate comparison

Evaluate at least 12 and preferably 15–20 metros or tightly bounded markets. Use the following starting 100-point rubric:

| Dimension | Weight |
|---|---:|
| Legal and licensing fit | 18 |
| Verified buyer liquidity | 16 |
| Spread and affordability | 14 |
| Opportunity density | 12 |
| Closing and exit friendliness | 10 |
| Apify/source quality and cost | 10 |
| Competition and access | 7 |
| Underwriting predictability | 5 |
| Outreach/compliance burden | 4 |
| Remote operability | 4 |

Every score requires dated evidence and confidence. Run sensitivity tests for higher buyer-liquidity, legal-fit, and source-quality weights.

## 20.2 Actor and source bakeoff

For the top candidates, run representative 50–100-record samples per relevant Actor where budget permits. Measure:

- address and property-type validity;
- list/status/price/bed/bath/square-foot/lot/year-built completeness;
- sold-price/date availability and plausibility;
- within-source and cross-source duplicates;
- geographic leakage;
- stale or conflicting status;
- output schema stability;
- run success, duration, and cost;
- cost per canonical usable property and underwritable opportunity;
- source-risk tier and replacement path.

Do not select a market whose apparent opportunity density exists only in one unverified Actor.

## 20.3 Buyer-first proof

Before market activation, validate actual buyer demand for the exact property and price band through interviews, current buy boxes, proof of funds, recent acquisitions, expected deposits, closing speed, assignment-fee tolerance, retrade history, and concentration. Broad claims that a city is “investor friendly” are insufficient.

## 20.4 Legal and closing proof

Verify current state/local statutes and regulator guidance, licensing/registration, disclosures, advertising and equitable-interest rules, seller cancellation rights, outreach/recording/privacy overlays, and distressed-seller protections. Interview local title/closing counsel about assignments, double closes, funding, deposits, title defects, remote closing, and required documents.

## 20.5 Configuration output

The research must end with one decisive recommendation and a completed proposed `_config/market/target_market.yaml`. Required decisions include state, metro, counties/ZIPs, property class, lane, primary/fallback exit, buyer archetype, price/ARV/condition bands, Actor roles and cadence, comp rules, buyer thresholds, legal posture, pilot channels, budget, metrics, kill criteria, and expansion criteria.

The standalone `Deep_Research_Prompt_Wholesaling_First_Market.md` is the canonical research brief for a new deep-research chat. Its result is reviewed, not automatically trusted or activated.

# 21. Research source register

## ICM source documents supplied by the user

- Jake Van Clief and David McDermott, *Interpretable Context Methodology: Folder Structure as Agent Architecture*, arXiv:2603.16021v2, 18 March 2026.
- *Jake Van Clief's ICM Folder System: Comprehensive Documentation*, RyMac video notes, 30 July 2026.

## Wholesaling/public method

- `Wholesale Real Estate Strategy.md` (workspace root) — the Hold My Hand Wholesale method as supplied and implemented; the business-method authority. Its operative constants live in `_config/underwriting/offer_model.yaml`, `comp_policy.yaml`, `repair_model.yaml`, `_config/contracts/deal_terms.yaml`, and `_config/scoring/deal_score_model.yaml`, never in this document.
- `docs/STRATEGY_ALIGNMENT.md` — the map from each strategy value to its canonical configuration home, including the values deliberately not implemented and the reasons. Read alongside `_config/underwriting/offer_model.md`.

Background on the method's provenance, not operative sources:

- Richard Taylor / Hold My Hand Wholesale YouTube channel and public videos, including *How to Wholesale Real Estate on Zillow!* and *Wholesaling a House Using Zillow Only*.
- Hold My Hand Wholesale public process page.

## Apify, Actor integrations, and source terms

- Apify API overview and run/retrieve pattern: https://docs.apify.com/api/v2
- Apify Academy, *Run Actor and retrieve data via API*: https://docs.apify.com/academy/api/run-actor-and-retrieve-data-via-api
- Apify Run Actor endpoint: https://docs.apify.com/api/v2/actors-runs-post
- Apify synchronous dataset endpoint: https://docs.apify.com/api/v2/actor-run-sync-get-dataset-items-post
- Apify Actor Tasks API: https://docs.apify.com/api/v2/actor-task-runs-post
- Apify MCP server tools and output retrieval: https://docs.apify.com/integrations/mcp
- Apify agent onboarding and MCP/API selection: https://docs.apify.com/get-started/agent-onboarding
- Apify webhooks: https://docs.apify.com/platform/integrations/webhooks
- `epctex/redfin-scraper`: https://apify.com/epctex/redfin-scraper
- `epctex/homes-com-scraper`: https://apify.com/epctex/homes-com-scraper
- `maxcopell/zillow-scraper`: https://apify.com/maxcopell/zillow-scraper
- Supplied Actor `oK6j2USS803j7db5K`: identity unresolved; fetch through authenticated API/MCP before use.
- Zillow, Terms of Use, updated 28 October 2025: https://www.zillowgroup.com/terms-of-use/

## Optional replacement and corroboration sources

- County/state assessor, tax, recorder, GIS, permit, code, and other open-data portals under their current terms.
- Title/closing partner records and seller/agent-provided documents for transaction verification.
- ATTOM, Regrid, PropertyRadar, BatchData, or comparable providers only if later justified by unit economics and an executed permitted-use basis.

## State wholesaling examples

- Oregon Real Estate Agency, Residential Property Wholesaling: https://www.oregon.gov/rea/pages/residential-property-wholesaling.aspx
- Connecticut Department of Consumer Protection, wholesaler registration effective 1 July 2026: https://portal.ct.gov/dcp/news-releases-from-the-department-of-consumer-protection/2026-news-releases/real-estate-wholesalers-required-to-register-with-dcp
- Oklahoma Real Estate Commission, Predatory Real Estate Wholesaler Prohibition Act: https://oklahoma.gov/orec/resources/blog/wholesale-act.html
- Pennsylvania Act 52 of 2024 and current RELRA text: https://www.palegis.us/statutes/unconsolidated/law-information?sessYr=2024&sessInd=0&actNum=52
- Maryland Chapter 508 / HB 124: https://mgaleg.maryland.gov/2025rs/Chapters_noln/CH_508_hb0124t.pdf
- Texas Real Estate Commission, wholesaling/equitable-interest guidance: https://www.trec.texas.gov/article/sale-equitable-interests-real-estate-clarified

## Federal outreach, fair housing, and settlement services

- FTC, Complying with the Telemarketing Sales Rule: https://www.ftc.gov/business-guidance/resources/complying-telemarketing-sales-rule
- FCC, Declaratory Ruling on AI-generated voices under the TCPA, FCC 24-17: https://docs.fcc.gov/public/attachments/FCC-24-17A1_Rcd.pdf
- FTC, CAN-SPAM compliance guide: https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business
- Ninth Circuit, *Coffey v. Fast Easy Offer, LLC*, filed 4 June 2026: https://law.justia.com/cases/federal/appellate-courts/ca9/25-4066/25-4066-2026-06-04.html
- HUD, Fair Housing Act overview: https://www.hud.gov/helping-americans/fair-housing-act-overview
- CFPB, RESPA Section 8 FAQs: https://www.consumerfinance.gov/compliance/compliance-resources/mortgage-resources/real-estate-settlement-procedures-act/real-estate-settlement-procedures-act-faqs/

## Workflow/security stack

- Temporal workflow documentation: https://docs.temporal.io/workflows
- Temporal use cases and human-in-the-loop patterns: https://docs.temporal.io/evaluate/use-cases-design-patterns
- Supabase/Postgres Row Level Security: https://supabase.com/docs/guides/database/postgres/row-level-security
- Supabase Storage access control: https://supabase.com/docs/guides/storage/security/access-control
- Supabase pgAudit: https://supabase.com/docs/guides/database/extensions/pgaudit

---

# 21A. Version 2 implementation artifacts

This revision is paired with:

- `Wholesaling_OS_Starter_Scaffold_v2_Apify.zip` — ICM control-plane scaffold with target-market configuration, Apify registry/tasks/runtime policy, adapters, run manifests, contract tests, and incident runbooks;
- `Deep_Research_Prompt_Wholesaling_First_Market.md` — standalone deep-research prompt that compares markets, performs an Actor bakeoff, validates buyer liquidity and legal/closing posture, and returns a completed proposed target-market YAML configuration;
- `Wholesale Real Estate Strategy.md` — the business method this system implements, and the authority for §7's pricing, comp, repair, and deal-term policy;
- `icmresearchframework.md` — the Interpretable Context Methodology paper, the structural authority for the five-layer workspace described in §2.1.

The runtime must treat those files as linked but separate responsibilities: the research prompt proposes the factory configuration; Stage 00 validates and approves it; Stage 01 executes only the approved source plan. The strategy document supplies the method and never the legal posture; the ICM paper supplies the structure and never the domain content.

The workspace's own state is described by `docs/STRATEGY_ALIGNMENT.md` (what the method asked for and where each value now lives), `docs/ACCEPTANCE.md` (the criteria of §19 with their enforcement and verification), and `WORKSPACE_MANIFEST.json` (an inventory for detecting an incomplete or altered copy).

---

# 22. Final product definition

**Name:** Wholesaling Operating System (working name)  
**Category:** Human-governed, agentic real-estate acquisition and disposition operations platform.  
**Promise:** Use a precisely configured first market, controlled Apify discovery, cross-source evidence, buyer-first underwriting, and human-governed transaction workflows to find, evaluate, contact, contract, match, and coordinate more potential wholesale transactions.  
**Non-promise:** Guaranteed deals, guaranteed profit, autonomous legal practice, unrestricted or rights-cleared-by-default scraping, public redisplay rights, or “loophole” access to prohibited data.

The defensible product is a glass-box transaction system: every property fact, score, outreach decision, offer, contract term, buyer match, and closing amount can be traced to its source, rule, calculation, model version, and human approval.
