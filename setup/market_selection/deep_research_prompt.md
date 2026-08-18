# Deep-Research Prompt: Select the First Market and Operating Configuration for an Apify-Enabled Wholesaling OS

## Role

Act as a combined:

- U.S. real-estate wholesaling market strategist;
- principal-investor and acquisitions operator;
- state and local legal/regulatory researcher;
- title, escrow, and closing-practice analyst;
- residential market and buyer-liquidity analyst;
- data-acquisition architect with Apify REST API and Model Context Protocol experience;
- underwriting and unit-economics analyst;
- compliance and operational-risk reviewer.

You are not being asked for generic wholesaling advice or a list of popular cities. You are being asked to make a defensible, evidence-based operating decision for the first launch market of a production-grade, human-supervised, agentic Wholesaling Operating System.

Use current primary sources wherever possible. Search the web deeply. Verify time-sensitive claims. Distinguish law, regulator guidance, title-company practice, market convention, vendor marketing, operator anecdotes, and your own inference. When reliable sources disagree, identify the disagreement and explain which interpretation should govern a conservative launch.

## Business and system context

The system is intended for a solo operator initially, with a path to a full-stack product. It will automate or assist with:

1. target-market definition;
2. scheduled property and listing discovery;
3. source ingestion and immutable snapshots;
4. address, parcel, listing, and entity normalization;
5. cross-source deduplication and conflict resolution;
6. signal extraction;
7. comp selection and preliminary underwriting;
8. buyer-liquidity matching and opportunity ranking;
9. outreach eligibility checks and draft preparation;
10. seller or listing-agent conversation intake;
11. seller, authority, property, and condition verification;
12. final underwriting and offer preparation;
13. contract, diligence, title, buyer-disposition, and closing coordination;
14. reconciliation, postmortem analysis, and source-level workflow improvement.

The product is deliberately human-governed. AI may research, extract, summarize, rank, draft, and identify discrepancies. Deterministic software must handle calculations, permissions, source controls, state transitions, compliance gates, scheduling, idempotency, and external actions. A human must approve market activation, material outreach campaigns, offers, contracts, disclosures, cancellations, representations, buyer selection where conflicts exist, closing instructions, and movement of money.

The architecture follows Interpretable Context Methodology principles:

- one stage, one job;
- numbered sequential stages;
- stage-specific context rather than one monolithic prompt;
- Layer 3 stable references separated from Layer 4 run artifacts;
- explicit inputs, process, outputs, verification, stop conditions, and human gates;
- every intermediate output is inspectable and editable;
- one fact has one canonical home;
- repeated human corrections should generate changes to source policy, prompts, mappings, or rules rather than endless one-off patches.

The production runtime may still use a durable workflow engine, PostgreSQL, object storage, and an append-only audit ledger because active deals require timers, retries, waiting states, concurrency, and external integrations. The ICM filesystem remains the human-readable control plane.

## Critical data-access constraint

I do not currently have licensed MLS/RESO Web API access and do not intend to pay for premium listing API access at the outset. The launch plan therefore needs to use Apify Actors for listing and market-research data, supplemented by lawful public records, user-supplied records, title/closing information, and low-cost or free sources where practical.

Apify is infrastructure, not a grant of legal or contractual rights. Do not assume that because an Actor runs, every downstream use is permitted. For every source, evaluate:

- the source website's current terms;
- applicable access restrictions;
- whether the proposed use is private internal research, direct operational use, public redisplay, resale, or contact enrichment;
- whether descriptions, photos, agent details, and sold-data fields have separate restrictions;
- whether source records need to be stored only as URLs, hashes, selected factual fields, or short-lived raw snapshots;
- retention and deletion implications;
- technical and commercial fragility if the Actor changes or stops working.

Do not recommend CAPTCHA bypass, credential misuse, identity deception, unauthorized account access, deliberate evasion of technical restrictions, or a business model that depends on defeating blocks. A conditional portal scraper can be considered for internal research only if its risk is explicitly identified and a replacement path exists.

## Seed Apify Actors to evaluate

Treat these as the initial Actor set, not a closed list. Verify each Actor's current identity, owner, pricing, maintenance status, input schema, output schema, typical run behavior, and relevant terms before relying on it.

1. Actor ID `4jJYDiYfxmj89iQh2`
   - Console URL: `https://console.apify.com/actors/4jJYDiYfxmj89iQh2/input`
   - Currently believed to be `epctex/redfin-scraper` / Property Data Scraper for Redfin.

2. Actor ID `xas1WwMuduwEYiZob`
   - Console URL: `https://console.apify.com/actors/xas1WwMuduwEYiZob/input`
   - Currently believed to be `epctex/homes-com-scraper`.

3. Actor ID `X46xKaa20oUA1fRiP`
   - Console URL: `https://console.apify.com/actors/X46xKaa20oUA1fRiP/input`
   - Currently believed to be `maxcopell/zillow-scraper` / Zillow Search Scraper.

4. Actor ID `oK6j2USS803j7db5K`
   - Console URL: `https://console.apify.com/actors/oK6j2USS803j7db5K/input`
   - Identity is unresolved from public search. Resolve it through the authenticated Apify Console, the Actor detail API, or the Apify MCP tool `fetch-actor-details`. Do not guess its identity or capabilities.

Also identify additional Actors only when they materially improve one of these functions:

- search/listing discovery;
- sold-property candidate discovery;
- property-detail enrichment;
- rent comps;
- public-record or assessor extraction;
- agent/listing contact extraction where permitted;
- data quality validation.

Do not add Actors simply to maximize the number of sources. Prefer the smallest source mix that produces reliable cross-source coverage at acceptable cost.

## Integration modes to evaluate

I can use either or both of the following:

### A. Apify REST API / official client

This is the likely production default. The proposed pattern is:

1. store stable Actor inputs as versioned Apify Tasks or local task templates;
2. start Actor runs asynchronously for normal market sweeps;
3. set explicit item, run-time, and total-charge ceilings;
4. receive completion through a webhook or poll run status;
5. retrieve items from the run's `defaultDatasetId`;
6. immediately snapshot the raw dataset into canonical private object storage;
7. write a run manifest with Actor ID, build, input hash, timestamps, dataset ID, item counts, cost, schema fingerprint, raw-object hash, and terms/risk profile;
8. normalize through an Actor-specific adapter into a source-neutral schema;
9. contract-test required fields and quarantine schema drift;
10. delete or allow Apify storage to expire only after canonical persistence is verified.

Synchronous `run-sync-get-dataset-items` should be limited to small test or operator-triggered runs expected to finish within the platform's synchronous time limit. The research must determine the practical threshold for each selected Actor.

### B. Apify MCP

This is likely best for:

- Actor discovery;
- resolving the unknown Actor;
- fetching current Actor details and input schemas;
- one-off experiments;
- operator-assisted ad hoc research;
- debugging failed runs;
- inspecting small output samples;
- trying a new Actor before promoting it into the production registry.

The production agent should not be allowed unrestricted dynamic discovery and spending. Evaluate a scoped MCP configuration that exposes only the necessary Actor discovery, details, run, run-status, and dataset-output tools. Determine whether each selected Actor should be preconfigured as a tool or invoked through `call-actor` after `fetch-actor-details`.

### Required API-versus-MCP conclusion

Produce a decision matrix for each task:

- recurring market sweep;
- scheduled refresh;
- property-detail fetch;
- sold-comp candidate pull;
- one-off target-area research;
- Actor schema discovery;
- unknown-Actor resolution;
- incident debugging;
- reprocessing a stored dataset;
- AI-led exploratory investigation.

For each task, choose REST/API, MCP, or both, and explain why in terms of reliability, observability, cost control, timeout behavior, context-window load, reproducibility, and human control.

## The exact decision you must make

Recommend one specific first-market operating configuration, not a vague region. The final recommendation must specify:

1. **State**
2. **Primary metro or tightly bounded market**
3. **Counties**
4. **Included cities and/or ZIP codes**
5. **Explicit excluded submarkets**
6. **Residential property class**
7. **Occupancy profile**
8. **Acquisition lane**: on-market, off-market, or a defined hybrid
9. **Primary exit strategy**
10. **Fallback exit strategy**
11. **Buyer archetype**
12. **Target purchase-price range**
13. **Target ARV range**
14. **Target bed/bath, square-footage, lot, year-built, and condition bands**
15. **Minimum expected assignment fee or gross contribution**
16. **Maximum acceptable rehab uncertainty**
17. **Maximum holding/closing complexity**
18. **Primary sourcing Actors and precise roles**
19. **Refresh cadence by source and record type**
20. **Buyer-validation requirement before acquisition activity**
21. **Title/closing-partner requirements**
22. **Required legal, licensing, registration, disclosure, and advertising posture**
23. **Outreach channels permitted for the pilot**
24. **Thirty-day pilot design**
25. **Ninety-day launch design**
26. **Kill criteria and expansion criteria**

The recommendation should optimize for a solo operator using an agentic system, not for a large call center or an institutional buyer.

## Candidate-market universe

Evaluate at least 12 and preferably 15–20 U.S. metros or tightly defined markets. Build the candidate list from evidence rather than repeating popular wholesaling lists. Include a mix of:

- lower- and middle-price markets;
- landlord-heavy and flip-heavy markets;
- judicial and nonjudicial foreclosure environments where relevant;
- attorney-closing and title/escrow states;
- states with different wholesaling licensing or registration postures;
- markets with different levels of investor competition;
- markets in which the seed Apify Actors appear to have strong versus weak coverage.

Do not include a market in the final top tier merely because it has low home prices. Low prices without buyer depth, title predictability, sufficient spread, property-data quality, or a workable legal path are not attractive.

## Hard disqualifiers

Disqualify or heavily penalize a market when any of the following is true and cannot be resolved before launch:

- the intended activity requires a license or registration the operator will not obtain;
- required disclosures, advertising rules, or equitable-interest restrictions are unclear or incompatible with the intended model;
- no attorney or title/closing partner will confirm support for the proposed assignment or double-close workflow;
- the target market lacks a practical pool of verified cash or hard-money buyers at the selected price band;
- the source data cannot reliably identify the property and listing status;
- the system cannot obtain enough defensible sold-comp candidates for preliminary underwriting;
- source costs make the unit economics implausible;
- the market's typical prices require earnest money, transactional funding, or risk capital beyond the pilot budget;
- distressed-seller or foreclosure overlays create unmanageable statutory obligations for a first launch;
- remote access, inspections, title resolution, or closing practice is too operationally difficult for a solo operator;
- the strategy depends on mass cold SMS, AI voice, deceptive outreach, or an aggressive interpretation of DNC/TCPA rules;
- the strategy depends on one fragile scraper without cross-source validation or a fallback.

## Weighted market-selection rubric

Score each candidate on a 100-point rubric. Start with these weights, but you may recommend a limited change if the evidence shows a better allocation. Explain any change before applying it.

| Dimension | Starting weight | Required analysis |
|---|---:|---|
| Legal and licensing fit | 18 | Wholesaling status, registration/licensure, disclosures, advertising, equitable-interest marketing, cancellation rights, local overlays |
| Verified buyer liquidity | 16 | Active buyers at the exact property/price band, proof of funds, recent purchases, response depth, closings, retrades |
| Spread and affordability | 14 | Purchase/ARV bands, rehab economics, buyer profit, assignment capacity, earnest-money and funding burden |
| Opportunity density | 12 | On-market stale/price-cut/condition inventory and/or off-market signals within the defined footprint |
| Closing and exit friendliness | 10 | Assignment acceptance, double-close feasibility, title/attorney practice, probate/liens/occupancy, closing speed |
| Apify/source quality and cost | 10 | Coverage, field completeness, freshness, sold-comp support, schema stability, cost per usable property, source fragility |
| Competition and access | 7 | Wholesaler saturation, agent receptivity, buyer competition, local relationship requirements |
| Underwriting predictability | 5 | Housing-stock homogeneity, comp density, condition variance, permit/zoning complexity |
| Outreach/compliance burden | 4 | DNC/state rules, recording consent, solicitation restrictions, seller-protection statutes |
| Remote operability | 4 | Inspections, boots-on-ground availability, title and agent coordination, virtual closing |
| **Total** | **100** | |

For every score:

- provide evidence;
- state confidence as high, medium, or low;
- identify material missing data;
- distinguish measured data from inference;
- run sensitivity analysis showing whether the winner changes if buyer liquidity, legal fit, or source quality receives five additional points.

## Required research modules

### 1. State and local legal-operating analysis

For every finalist, investigate current statutes, regulations, regulator guidance, and material 2025–2026 changes relevant to:

- whether wholesaling is licensed activity;
- registration requirements;
- disclosure language and timing;
- marketing a contractual/equitable interest versus the real property;
- advertising limitations;
- purchase-contract requirements;
- assignment restrictions;
- cancellation or rescission rights;
- earnest-money handling;
- options and inspection periods;
- double-closing practice;
- wholesaler-to-wholesaler or JV activity;
- licensee disclosure if the operator later becomes licensed;
- distressed homeowner, foreclosure-consultant, home-equity-purchase, or consumer-protection overlays;
- local solicitation, privacy, telemarketing, text, email, direct-mail, and recording rules;
- required broker, attorney, title, or escrow involvement.

Use primary sources first: statutes, agency pages, regulator bulletins, court opinions, attorney-general guidance, and state commission materials. Industry law-firm articles may explain the primary sources but should not replace them.

Do not state that a market is “legal” in the abstract. State the exact permitted operating posture, unresolved issues, required approvals, and prohibited behavior.

### 2. Title, escrow, and closing-practice analysis

For each top market, determine:

- whether closings are commonly attorney-led, title-led, or escrow-led;
- whether local firms routinely process assignments;
- whether they permit or support same-day or back-to-back double closes;
- transactional-funding requirements;
- earnest-money norms;
- typical title-search and closing timelines;
- common title defects by housing stock and ownership profile;
- probate, trust, entity, lien, municipal, tax, occupancy, and code issues;
- whether closing firms require disclosure of the assignment fee or contract interest;
- whether remote notarization or remote closing is common;
- which questions must be asked of a prospective title/closing partner before market activation.

Do not rely only on generic state descriptions. Find evidence of actual local practice and recommend a title-partner interview script and acceptance checklist.

### 3. Buyer-liquidity validation

Treat buyer depth as a gating variable, not a vague market statistic. Validate the actual end-buyer pool for the proposed property class and price range using a combination of:

- recent cash-purchase records where available;
- deeds to LLCs or repeat buyers, with appropriate caution;
- recent flip resales;
- rental acquisitions;
- local investor associations and credible groups;
- auction purchasers;
- hard-money lender activity;
- broker, title, property-manager, contractor, and agent interviews;
- marketplace activity only as supporting evidence;
- direct buyer interviews and proof-of-funds validation for the pilot.

For the top three markets, estimate:

- number of plausible active buyers;
- number that can be verified before launch;
- buyer segments and exact buy boxes;
- expected response depth per qualified deal;
- deposit capacity;
- closing-speed distribution;
- assignment-fee tolerance;
- retrade and fall-through risk;
- concentration risk if a few buyers dominate.

Design a pre-launch buyer-validation sprint. The system should not start contracting aggressively until the minimum verified-buyer threshold is met.

### 4. Opportunity-density analysis

Measure the addressable opportunity set within the proposed footprint, including as available:

- active for-sale inventory;
- sold inventory for comps;
- median list and sale price;
- days on market;
- price reductions;
- back-on-market frequency;
- cash-only, as-is, fixer, estate, investor-special, tenant-occupied, fire-damaged, or deferred-maintenance language;
- age and type of housing stock;
- absentee ownership and landlord concentration;
- vacancy, tax delinquency, code, probate, foreclosure, or failed-listing indicators if legally and practically obtainable;
- seasonality;
- transaction volume in the intended price band;
- likely percentage surviving conservative underwriting.

Do not count every listing as a lead. Define a qualification funnel and estimate how many source records are likely to become:

1. canonical properties;
2. source-complete candidates;
3. underwritable opportunities;
4. buyer-fit opportunities;
5. contact-eligible opportunities;
6. offers;
7. contracts;
8. closes.

### 5. Apify Actor bakeoff

Run or design a reproducible sample test for each relevant Actor in at least the top three candidate markets. Use approximately 50–100 records per Actor per market where cost permits. Keep the same geographic and property filters as closely matched as each source allows.

For every Actor, capture:

- Actor ID, canonical name, owner, maintenance status, last update, pricing model, rating, users, and known issue pattern;
- exact input JSON;
- run mode and run duration;
- build/version if available;
- run ID and dataset ID;
- item count and charge;
- field schema and schema fingerprint;
- duplicate rate within the run;
- cross-source duplicate rate;
- invalid or missing address rate;
- property-type classification accuracy;
- price, status, beds, baths, square footage, lot, year-built, and coordinate completeness;
- listing-agent/broker field completeness where relevant;
- sold-date and sold-price availability and plausibility;
- listing-history availability;
- URL persistence;
- stale or status-conflict rate;
- error rate and block/failure behavior;
- cost per 1,000 raw records;
- cost per 1,000 canonical usable properties;
- cost per underwritable opportunity;
- output size and storage implications;
- whether the source exposes photos/descriptions that should not be retained or redisplayed;
- source terms and risk tier;
- recommended retention and permitted use;
- fallback Actor or source.

Cross-check a labeled sample manually against the live source and, where available, county or title data. Treat scraped “sold” records as candidate comp evidence, not final verified sales, unless corroborated.

Determine the optimal role for each source, for example:

- broad active-listing discovery;
- second-source status confirmation;
- sold-comp candidate generation;
- property-detail enrichment only after a lead passes a preliminary filter;
- agent-contact verification;
- market-level research rather than deal-level evidence.

The bakeoff must answer whether using all seed Actors creates useful redundancy or merely duplicates cost and legal exposure.

### 6. Source-risk and data-governance analysis

Classify every source:

- **Tier A — licensed or explicitly authorized:** contractual API/feed/export with clear internal-use rights;
- **Tier B — government/open/public record:** permitted public data with documented terms and retention;
- **Tier C — conditional portal scraper:** usable only under a recorded risk decision, private internal research, minimized retention, no public redisplay/resale by default, and a replacement plan;
- **Tier D — blocked:** credentials or access used without authorization, identity deception, prohibited authentication scraping, or technical bypass behavior the system should not perform.

For each selected source, define:

- `rights_profile_id`;
- intended use;
- prohibited use;
- fields to retain;
- fields to drop;
- raw snapshot retention;
- canonical field retention;
- refresh cadence;
- legal/terms review cadence;
- schema contract;
- source precedence;
- source-confidence score;
- minimum corroboration for material facts;
- kill switch and replacement path.

### 7. Underwriting and exit analysis

Do not apply a universal “70% of ARV minus repairs” rule. Build market- and buyer-specific exit waterfalls.

For a flip buyer, model:

```text
conservative ARV
- rehabilitation cost
- holding and financing cost
- acquisition closing cost
- resale commission and disposition cost
- resale closing/concession cost
- buyer-required profit
- uncertainty reserve
= buyer maximum allowable purchase price

buyer maximum allowable purchase price
- target assignment fee
- wholesaler contingency
= wholesaler maximum contract price
```

For a rental buyer, model:

- stabilized rent;
- vacancy and credit loss;
- property management;
- taxes, insurance, repairs, capex, utilities, and other operating expenses;
- stabilized NOI;
- cap-rate valuation;
- debt-service coverage;
- cash-on-cash return;
- rehabilitation and lease-up;
- refinance assumptions if relevant;
- reserve and uncertainty requirements.

For the recommended market, quantify low/base/high scenarios and identify the property characteristics that make underwriting predictable versus dangerous. Define:

- comp radius and time window;
- minimum comp count;
- acceptable property-type match;
- sale verification standard;
- adjustment approach;
- rehab confidence bands;
- conditions requiring inspection or contractor review;
- minimum buyer margin;
- minimum assignment contribution;
- automatic rejection thresholds.

### 8. Unit economics and capacity

Build realistic economics for a 30-day pilot and a 90-day launch. Include:

- Apify subscriptions and per-run or per-result charges;
- proxy and compute charges where applicable;
- object storage and database costs;
- model inference costs;
- phone, email, direct mail, e-sign, CRM, title, inspection, runner, contractor, and travel costs;
- earnest money;
- transactional funding and double-close costs if used;
- legal review, licensing, registration, insurance, and entity costs;
- failed-deal and cancellation costs;
- operator hours by workflow stage;
- expected funnel conversion ranges;
- contribution per closed deal;
- break-even number of deals;
- maximum acquisition cost per qualified opportunity;
- maximum data cost per underwritable opportunity;
- expected net contribution per approved human hour.

Show a conservative case, base case, and upside case. Do not present revenue as guaranteed.

## Required output structure

Return the research in the following exact structure.

### 1. Executive recommendation

State the chosen first-market configuration in one page. Include a clear “why this wins,” the three largest risks, and the conditions that must be satisfied before activation.

### 2. Method and evidence quality

Explain:

- search date;
- sources used;
- primary versus secondary sources;
- data sampling limitations;
- unresolved legal questions;
- where live Actor runs were performed versus merely designed;
- confidence level for the final recommendation.

### 3. Candidate-market comparison

Provide a table for at least 12 candidates showing:

- state and metro;
- proposed property class;
- legal fit;
- buyer liquidity;
- spread/affordability;
- opportunity density;
- closing fit;
- Apify/source quality;
- competition;
- underwriting predictability;
- outreach burden;
- remote operability;
- total score;
- confidence;
- disqualifiers or caveats.

### 4. Top-three market profiles

Give a detailed profile for each finalist, including:

- exact footprint;
- legal posture;
- title/closing workflow;
- buyer pool;
- property/price/condition band;
- source plan;
- underwriting assumptions;
- unit economics;
- operator burden;
- reasons it could fail.

### 5. Final decision and sensitivity analysis

Explain why the winner beats the other two. Show whether the ranking changes under:

- buyer-liquidity weight +5;
- legal-fit weight +5;
- source-quality weight +5;
- assignment-fee compression of 25%;
- Actor costs doubling;
- one primary Actor becoming unavailable;
- conversion rates at half the base case.

### 6. Completed target-market configuration

Return a fully completed YAML block using this schema. Do not leave placeholders in the final recommendation. Use `null` only where the research genuinely cannot resolve the field and state why outside the YAML.

```yaml
version: "1.0"
status: "PROPOSED_FOR_COUNSEL_AND_OPERATOR_REVIEW"
research_as_of: "YYYY-MM-DD"

market:
  country: "US"
  state_code: ""
  state_name: ""
  metro_name: ""
  counties: []
  cities: []
  zip_codes: []
  excluded_areas: []
  timezone: ""

operator_posture:
  acts_as_principal_buyer: true
  real_estate_license_status: "UNLICENSED|LICENSED|TO_BE_DETERMINED"
  wholesaler_registration_required: null
  wholesaler_registration_status: "NOT_STARTED|IN_PROGRESS|COMPLETE|NOT_REQUIRED|UNKNOWN"
  approved_remote_operation: null

asset_scope:
  residential_property_class: ""
  allowed_property_types: []
  excluded_property_types: []
  occupancy_profiles: []
  bedrooms_min: null
  bedrooms_max: null
  bathrooms_min: null
  living_area_sqft_min: null
  living_area_sqft_max: null
  lot_sqft_min: null
  lot_sqft_max: null
  year_built_min: null
  year_built_max: null
  condition_profiles: []

strategy:
  acquisition_lane: "ON_MARKET|OFF_MARKET|HYBRID"
  primary_exit: "ASSIGNMENT|DOUBLE_CLOSE|WHOLETAIL|OTHER"
  fallback_exit: ""
  buyer_archetypes: []
  target_contract_price_min: null
  target_contract_price_max: null
  target_arv_min: null
  target_arv_max: null
  target_assignment_fee_min: null
  minimum_expected_gross_contribution: null
  maximum_earnest_money: null
  maximum_rehab_uncertainty_percent: null
  maximum_days_to_close: null

underwriting:
  # One of COLD_OR_DECLINING | STANDARD | HOT_TIER_1 | VOLATILE_RATES.
  # Selects the discount factor and the comp recency window. Null blocks the
  # offer rule rather than defaulting to the baseline, so propose one with
  # evidence: days on market, sale-to-list ratio, inventory trend, and the
  # direction of rates over the study window.
  market_regime: null
  market_regime_evidence: ""
  market_regime_approved_by: ""
  market_regime_as_of: null
  comp_sale_window_months: null
  comp_radius_miles_default: null
  minimum_comp_count: null
  maximum_property_type_mismatch: ""
  sold_record_verification_standard: ""
  repair_estimate_method: ""
  low_base_high_required: true
  buyer_specific_mao_required: true
  automatic_rejection_rules: []

buyer_liquidity:
  verified_buyers_required_before_activation: null
  minimum_buyers_matching_each_core_buy_box: null
  proof_of_funds_max_age_days: null
  required_buyer_data: []
  concentration_limit_percent: null

sources:
  production_run_mode: "ASYNC_API_WITH_WEBHOOK_OR_POLL"
  operator_discovery_mode: "SCOPED_APIFY_MCP"
  actors:
    - actor_id: ""
      canonical_name: ""
      role: ""
      source_site: ""
      source_risk_tier: "A|B|C|D"
      enabled: true
      task_name: ""
      refresh_cadence: ""
      max_items_per_run: null
      max_total_charge_usd: null
      raw_retention_days: null
      retained_fields: []
      dropped_fields: []
      fallback_actor_or_source: ""
  cross_source_requirements: []
  schema_drift_policy: "QUARANTINE_AND_REVIEW"
  source_terms_review_days: null

legal_and_closing:
  counsel_required_before_activation: true
  title_or_closing_partner_required: true
  assignment_supported: null
  double_close_supported: null
  required_disclosures: []
  advertising_rules_summary: ""
  seller_cancellation_or_rescission_rules: []
  closing_practice_summary: ""
  unresolved_questions: []

outreach:
  pilot_channels: []
  prohibited_channels: []
  national_dnc_process_required: true
  state_dnc_process_required: null
  internal_suppression_required: true
  ai_voice_allowed: false
  automated_cold_sms_allowed: false
  call_recording_rule: ""
  quiet_hours_rule: ""
  human_approval_required_for_first_contact: true

operations:
  title_partner_profile: ""
  boots_on_ground_profile: ""
  inspection_policy: ""
  offer_approval_role: "PRINCIPAL_OPERATOR"
  contract_template_status: "NOT_APPROVED|COUNSEL_APPROVED"
  market_activation_owner: "PRINCIPAL_AND_COUNSEL"

pilot:
  duration_days: 30
  target_raw_records: null
  target_canonical_properties: null
  target_underwritable_opportunities: null
  target_buyer_interviews: null
  target_verified_buyers: null
  target_agent_or_seller_conversations: null
  target_offers: null
  maximum_total_data_cost: null
  maximum_total_pilot_cost: null
  success_criteria: []
  kill_criteria: []

expansion:
  earliest_review_day: 90
  requirements: []
```

### 7. Apify implementation plan

Provide:

- confirmed Actor identity table;
- Actor bakeoff results;
- source-role assignment;
- exact recommended API/MCP division;
- task-template strategy;
- run frequency;
- cost caps;
- async/webhook/poll strategy;
- dataset snapshot and retention process;
- adapter and canonical-schema plan;
- schema-drift contract tests;
- source-terms review and kill-switch process;
- unknown-Actor resolution steps;
- replacement plan for each Tier C source.

Include example input JSON for the selected Actors, based on their current input schemas and the recommended target market. Redact tokens and secrets. Do not invent unsupported fields.

### 8. Buyer-first validation plan

Provide a two-week sprint with:

- buyer-source channels;
- interview questions;
- buy-box schema;
- proof-of-funds validation;
- buyer scoring;
- minimum activation threshold;
- concentration controls;
- method to compare scraped opportunities against real buyer demand.

### 9. Legal and market-activation checklist

Provide a step-by-step checklist that an attorney, title/closing partner, and operator can review. Separate:

- statute/regulator verification;
- licensing/registration;
- entity and insurance;
- seller and buyer disclosures;
- contract and assignment language;
- advertising;
- outreach;
- recording;
- privacy and retention;
- distressed-seller overlays;
- title/closing support;
- local overlays;
- review dates and policy-change monitoring.

### 10. Thirty-day pilot plan

Give a week-by-week execution plan. The pilot should start with intelligence, underwriting, buyer validation, and human-reviewed outreach. It must not assume automated cold texting or AI voice.

### 11. Ninety-day launch plan

Provide milestones, owners, dependencies, exit criteria, budgets, and metrics for:

- source integration;
- data-quality calibration;
- buyer graph;
- policy pack;
- title/closing integration;
- underwriting workbench;
- controlled outreach;
- offers and contract intake;
- diligence/disposition;
- postmortem and scale decision.

### 12. Risk register

Include at minimum:

- legal or licensing error;
- source-terms breach;
- Actor outage;
- schema drift;
- stale or conflicting status;
- inaccurate sold comps;
- duplicate properties;
- wrong owner or contact;
- source-cost overrun;
- insufficient buyer depth;
- buyer concentration;
- title failure;
- contract assignment failure;
- seller cancellation;
- missed deadline;
- outreach violation;
- prompt injection from scraped content;
- data retention or privacy failure;
- operator-capacity overload.

For each, provide probability, impact, leading indicator, preventive control, response, owner, and kill threshold.

### 13. Source and uncertainty appendix

List all important sources with access date. For each material conclusion, identify whether it is:

- primary-source fact;
- market data;
- sampled Actor result;
- practitioner report;
- vendor claim;
- reasoned inference;
- unresolved.

## Decision standards

- Do not hide uncertainty behind a polished recommendation.
- Do not treat scraper output as canonical truth.
- Do not use source volume as a proxy for deal quality.
- Do not recommend nationwide launch.
- Do not recommend a market solely because it is popular with wholesalers.
- Do not recommend a property class without matching buyers and a viable comp method.
- Do not recommend assignment as the primary exit until local legal and title support is verified.
- Do not recommend cold outreach channels without a precise compliance posture.
- Do not call an Actor “reliable” without sampled evidence and a fallback.
- Do not assume one discount factor fits every market. The offer rule in `_config/underwriting/offer_model.yaml` selects its factor from the market regime, so recommend a regime with evidence rather than carrying a single percentage across candidates.
- Do not present exact conversion rates without evidence; use ranges and sensitivity analysis.
- Make one final recommendation, not “it depends.” Unresolved issues may become activation conditions, but they should not prevent ranking the candidates.

## Final line and final artifact

End the response with a section titled **Final Decision**. State the selected state, metro, counties/ZIPs, property class, acquisition lane, primary exit, buyer archetype, and source plan in one concise paragraph, followed immediately by the completed YAML configuration.
