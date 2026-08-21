Agentic Wholesale UI/UX Application Build Plan

Harness-ready implementation specification for a single coding agent

Repository: noahbinski/Agentic-Wholesale
Baseline branch: main
Baseline commit inspected: be85d278c4597597332397b501ef9f00413ba0fe
Deliverable scope: UI/UX and the minimum additive application boundary required to make that UI truthful and functional
Explicit exclusion: no alteration of the existing wholesaling method, ICM structure, deterministic rules, stage contracts, hard gates, schemas, canonical data model, or orchestration semantics

────────

1. Governing instruction to the implementation agent

You are the single implementation agent for this build. Do not create a swarm, delegate broad repository areas to independent agents, or rely on agent-to-agent summaries. The existing operating system intentionally follows a one-orchestrator, stage-scoped context model. This implementation must follow the same discipline.

Work sequentially. At the beginning of each phase, load only the context packet named for that phase in this plan. Complete the phase, run every required verification command, record the evidence, and only then continue. Never skip a failed check to keep momentum.

When a repository contract conflicts with this plan, the repository contract controls unless the conflict is merely a path or packaging detail introduced by this new application layer. Record the conflict in docs/ui/IMPLEMENTATION_DECISIONS.md; do not silently reinterpret it.

When required behavior is not implemented by the repository, do not invent an approximation and label it complete. Expose the capability as NOT_CONFIGURED or UNAVAILABLE, define the adapter boundary, and preserve the existing workflow contract. A truthful disabled capability is correct. A button that pretends a missing runtime exists is a defect.

Absolute implementation rules

1. Do not modify business logic in engine/.
2. Do not modify stage behavior in stages/.
3. Do not modify orchestration semantics in orchestration/.
4. Do not modify canonical schemas in shared/schemas/.
5. Do not modify the canonical database constraints in data_model/schema.sql.
6. Do not weaken, remove, bypass, hide, or reinterpret any reason code, stop condition, approval requirement, source-rights rule, access-control boundary, idempotency control, provenance requirement, or human-only action.
7. Do not change existing tests merely to make the new application pass.
8. Do not create a second canonical copy of any market fact, policy value, property fact, calculation, approval, buyer fact, workflow state, or audit record.
9. Do not place secrets in browser storage, frontend bundles, URLs, logs, model context, analytics events, or API responses.
10. Do not add arbitrary Actor execution, arbitrary HTTP, arbitrary shell, arbitrary model tools, or a generic “ignore gate” control.
11. Do not ship a preconfigured real-estate strategy as if it were approved for users. The public default remains blank, draft, and blocked until the operator supplies and validates their own configuration.
12. Do not represent draft, preliminary, unverified, hypothetical, or unknown information as final or verified.
13. Do not use fabricated operational data outside an explicitly watermarked synthetic demo mode.
14. Do not implement deceptive progress percentages for long-running work. Show real lifecycle states, timestamps, and events.
15. Do not push configuration changes to a remote Git repository automatically. Local promotion and an optional local commit require explicit human action; remote publishing remains outside the application.

────────

2. Repository-grounded current state

2.1 What currently exists

The repository is a mature operating-system specification and deterministic control layer, not a functioning web product.

|Area                     |Current state                                                                                                |Consequence for the application build                                                                                                                                                         |
|-------------------------|-------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|`app/`                   |Contains only `README.md` and `SURFACES.md`; no framework, routes, components, styles, or package manifest   |The frontend is greenfield. Preserve these files as the binding surface contracts.                                                                                                            |
|`engine/`                |Deterministic Python calculations, validation, policy gates, provenance, and a read-only/caller-output CLI   |The UI must call or wrap these functions. It must never duplicate them in TypeScript.                                                                                                         |
|`data_model/`            |PostgreSQL schema, constraints, RLS design, append-only audit, state transitions, and retention rules        |PostgreSQL remains canonical. The frontend never writes directly to tables or creates an ORM schema that competes with `schema.sql`.                                                          |
|`orchestration/`         |Event definitions, approvals, idempotency, tool allowlists, architecture, and durable-workflow pseudocode    |The workflow semantics are specified, but the durable runtime is not implemented. The UI must use a workflow adapter and capability detection rather than assume a Temporal deployment exists.|
|`_config/`               |Versioned market, source, underwriting, scoring, buyer, outreach, contract, security, and compliance controls|Configuration UI must be schema- and source-driven, draft-first, versioned, reviewed, and hash-bound.                                                                                         |
|`stages/`                |Nineteen stage contracts from market activation through postmortem                                           |Every operational action must identify its stage, inputs, output artifact, approvals, and stop states.                                                                                        |
|`integrations/apify/`    |Conservative reference client, adapter layer, normalization, and run tooling                                 |Source Operations can wrap the approved reference path, but recurring production execution stays unavailable until a durable workflow adapter is connected.                                   |
|`shared/`                |Schemas, taxonomies, prompts, templates, runbooks, and canonical-source rules                                |UI labels, reason explanations, provenance, statuses, and validation must derive from these sources.                                                                                          |
|`tests/`                 |Extensive deterministic, policy, provenance, schema, idempotency, and golden-scenario coverage               |All current tests remain mandatory. New API, UI, E2E, and accessibility tests are additive.                                                                                                   |
|`setup/market_selection/`|A pre-stage research workflow that proposes—but cannot activate—a market                                     |Onboarding must preserve `proposal → validation → review → approval → activation`, not write directly into an active market.                                                                  |

2.2 Critical conclusion

A “frontend-only” React implementation would be misleading because there is no existing HTTP application service, no durable workflow runtime, and no model-provider gateway implementation to call. The correct build is:

1. a new operator-facing web application;
2. a narrow application API/BFF that exposes existing engine and canonical-data capabilities;
3. explicit adapter interfaces for workflow, model gateway, object storage, secret storage, identity, and external human-action providers;
4. capability-aware UI states that never fake unavailable functionality.

This is still a UI/UX build. The application API is an adapter boundary, not a second wholesaling engine.

2.3 Existing lifecycle that the UI must preserve

The application must represent the existing sequence exactly:

00 Market activation → 01 Source ingestion → 02 Normalize/resolve → 03 Enrichment → 04 Signal extraction → 05 Preliminary underwriting → 06 Deal/liquidity score → 07 Contact eligibility → 08 Outreach planning → 09 Conversation intake → 10 Seller/property verification → 11 Final underwriting → 12 Offer approval/delivery → 13 Contract intake → 14 Diligence/title → 15 Buyer matching → 16 Disposition → 17 Closing → 18 Reconciliation/postmortem

No UI action may skip forward, silently change a stage, or reduce a hold/block to a low-priority warning.

────────

3. Scope and non-goals

3.1 In scope

The build includes:

• a production-quality Next.js/TypeScript operator application;
• a Python application API/BFF that imports the existing engine and reads canonical PostgreSQL/object-storage records;
• an installation and onboarding wizard;
• write-only credential setup and connection testing for Apify and model providers;
• a provider-agnostic model-gateway configuration surface;
• workspace, infrastructure, identity, and capability diagnostics;
• a versioned Strategy and Configuration Studio;
• all ten application surfaces defined in app/SURFACES.md;
• complete Phase 1 functionality where the repository already provides executable support;
• truthful capability-gated Phase 2 and Phase 3 surfaces, activated only when their required adapters exist;
• permission-, scope-, approval-, version-, and reason-aware interaction patterns;
• a local synthetic demo mode and a connected self-hosted mode;
• Docker-based local bootstrap;
• tests, CI, documentation, contribution guidance, and release hardening for an open-source repository.

3.2 Out of scope

The build does not include:

• changing any real-estate strategy, calculation, threshold, formula, hard gate, reason code, policy, or stage contract;
• implementing a new multi-agent architecture;
• replacing ICM/Git with database-authored policy;
• implementing or redesigning the durable workflow engine;
• adding mass outreach, automated SMS, AI voice, ringless voicemail, predictive dialing, arbitrary email campaigns, automated signing, automated settlement approval, wire generation, payment movement, or proof-of-funds generation;
• adding arbitrary Apify Actors or permitting any Actor without the existing promotion process;
• legalizing or activating creative-finance product lanes;
• converting hypotheses into calculation inputs;
• storing raw PII, wire details, bank details, tokens, or unrestricted provider data in the browser;
• choosing a user’s target market, strategy, legal posture, title partner, cost model, or buyer evidence for them;
• silently selecting an open-source license on the owner’s behalf. The release checklist must block publication until the repository owner explicitly selects and adds the license.

3.3 Functional honesty rule

The application must distinguish these states everywhere:

• AVAILABLE
• DEGRADED
• NOT_CONFIGURED
• BLOCKED_BY_POLICY
• NEEDS_HUMAN
• QUARANTINED
• UNSUPPORTED

NOT_CONFIGURED is not BLOCKED_BY_POLICY. BLOCKED_BY_POLICY is not a server error. UNSUPPORTED is not a disabled-looking button that implies an override exists.

────────

4. Resolved application architecture

4.1 Architecture decision

Build a modular monolith with explicit boundaries:

• Web: Next.js App Router, React, strict TypeScript.
• Application API: FastAPI, Pydantic, direct imports of existing Python engine modules, explicit SQL read models against PostgreSQL.
• Contracts: OpenAPI is canonical for the browser/API boundary; generate TypeScript types and client functions from it.
• Canonical configuration: existing YAML/Markdown/JSON files in the mounted workspace.
• Canonical operational state: existing PostgreSQL schemas.
• Evidence: S3-compatible private object storage.
• Workflow: a WorkflowPort interface; no workflow behavior implemented in React or route handlers.
• Models: a provider-agnostic ModelGatewayPort; provider credentials remain deployment secrets.
• Authentication: managed OIDC/MFA in production; a visibly marked local-development identity only in development mode.
• Observability: structured logs, request IDs, audit emission, and OpenTelemetry-compatible instrumentation.

Use the latest stable compatible dependencies available when scaffolding, then immediately commit exact lockfiles. No dependency may float after the scaffolding phase.

4.2 Proposed additive repository layout

Do not repurpose or delete the existing app/ contract folder.

```text
apps/
  web/
    app/
    components/
    features/
    lib/
    public/
    tests/
    next.config.*
    package.json

services/
  application_api/
    app/
      api/
      auth/
      capabilities/
      config_drafts/
      db/
      engine_adapter/
      integrations/
      models/
      object_store/
      permissions/
      provenance/
      read_models/
      secrets/
      workflow/
    tests/
    pyproject.toml

packages/
  api-client/
  ui/
  config-ui-metadata/

infra/
  compose/
  docker/
  oidc/
  object-storage/

scripts/
  bootstrap-local.*
  generate-api-client.*
  verify-application.*

docs/
  ui/
    ARCHITECTURE.md
    DESIGN_SYSTEM.md
    CONFIGURATION_LIFECYCLE.md
    SECURITY_MODEL.md
    DEVELOPMENT.md
    DEPLOYMENT.md
    IMPLEMENTATION_DECISIONS.md
    IMPLEMENTATION_STATUS.md

package.json
pnpm-workspace.yaml
pnpm-lock.yaml
compose.yaml
.env.application.example
```

4.3 Dependency rules

Use these categories, not ad hoc replacements:

Web foundation

• Next.js App Router
• strict TypeScript
• React Server Components by default
• client components only where interaction requires them
• Tailwind CSS for tokens and layout
• Radix primitives for accessible low-level interactions
• Lucide icons

Data and forms

• generated OpenAPI client
• TanStack Query for client-side server state
• TanStack Table for dense operational tables
• React Hook Form for controlled forms
• AJV for client-side JSON Schema feedback
• server-side Python jsonschema remains authoritative

Testing

• Vitest
• React Testing Library
• Playwright
• axe-based accessibility checks
• pytest for the application API

Do not add a large all-in-one admin framework. It will fight the custom gate, provenance, and approval requirements.

4.4 Runtime modes

Demo mode

Purpose: allow a new user to understand the interface without credentials or real data.

Rules:

• synthetic fixtures only;
• reserved addresses and .invalid contact domains;
• no external network calls;
• no secrets;
• permanent “Synthetic Demo” banner;
• all documents and data watermarked;
• mutations resettable;
• no route may make a real action possible.

Local connected mode

Purpose: self-hosted development and single-operator evaluation.

Rules:

• bind to localhost by default;
• Dockerized PostgreSQL and S3-compatible object storage;
• optional reference workflow adapter for safe deterministic/read-only operations;
• local development identity allowed only when APP_ENV=development and AUTH_MODE=local-dev;
• visible security banner;
• no production claims;
• local secret store permitted only under the controls in Section 14.

Production mode

Rules:

• managed OIDC and MFA required;
• RLS-enforced PostgreSQL;
• external secret manager required;
• private versioned object storage required;
• durable workflow adapter required for external actions;
• no local-dev identity;
• no local embedded secret store;
• no unsigned object URLs;
• no action available unless capability and policy preflight both pass.

────────

5. Application boundaries and ports

5.1 Required application services

The API must expose domain-neutral adapters, not copy business logic.

|Service                 |Responsibility                                                                                                                |Must not do                                                                |
|------------------------|------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
|`EngineAdapter`         |Invoke existing doctor, market/source/tool checks, artifact validation, underwriting, and other deterministic engine functions|Reimplement formulas, gates, reason codes, or defaults                     |
|`CanonicalConfigService`|Read canonical config, create isolated drafts, validate, diff, version, hash, and atomically promote after approval           |Edit an active config in place or store competing live values in the app DB|
|`ReadModelService`      |Assemble UI-specific read models from PostgreSQL/object references                                                            |Become a new source of truth                                               |
|`WorkflowPort`          |Submit stage/action requests and read lifecycle state/events                                                                  |Implement stage policy inside route handlers                               |
|`SecretStore`           |Write, test, rotate, revoke, and return metadata about secrets                                                                |Return secret values after write                                           |
|`ModelGatewayPort`      |Normalize provider connection/model capability checks                                                                         |Grant tools, bypass stage policies, or expose provider keys                |
|`ApifyPort`             |Validate credential, inspect approved actors/tasks, and submit approved source-run intents through the existing gate          |Run arbitrary Actors or use query-string tokens                            |
|`ObjectStore`           |Create private signed reads and immutable writes by URI/hash                                                                  |Return public permanent URLs                                               |
|`AuthorizationService`  |Evaluate role, organization, market, deal, and capability scopes                                                              |Treat frontend route hiding as security                                    |
|`ApprovalService`       |Request, validate, grant, deny, expire, and bind approvals to hashes                                                          |Let a model approve or permit self-approval where separation is required   |
|`AuditService`          |Append mandatory application events and expose trace reads                                                                    |Edit or delete historical audit records                                    |

5.2 Workflow adapter contract

Define this interface before building operational buttons:

```text
WorkflowPort
  capabilities() -> WorkflowCapabilities
  submit_stage_request(request) -> OperationReference
  get_operation(operation_id) -> OperationState
  stream_operation_events(operation_id, cursor) -> EventStream
  signal_approval(operation_id, approval_id) -> Acknowledgement
  signal_hold(operation_id, hold) -> Acknowledgement
  signal_release(operation_id, approval_id) -> Acknowledgement
  signal_opt_out(deal_id, evidence_ref) -> Acknowledgement
  abort_source_run(operation_id, reason) -> Acknowledgement
```

The default implementation may support read-only and deterministic local operations. It must return NOT_CONFIGURED for durable operations when no durable executor is connected.

5.3 Model-provider contract

The UI must allow operators to connect their own model provider without binding the workflow to a vendor.

```text
ModelProviderAdapter
  provider_id
  display_name
  credential_schema
  connection_schema
  validate_connection()
  list_supported_models()
  run_structured_output_probe(schema)
  capability_metadata()
```

Ship adapters for:

1. OpenAI;
2. Anthropic;
3. an explicitly configured OpenAI-compatible endpoint.

Additional providers are plugins that implement this interface. Do not create an arbitrary HTTP provider that can send secrets or stage data to any URL without a reviewed adapter.

The application stores provider selection and non-secret metadata separately from credentials. The workflow sees only the normalized model-gateway endpoint and profile identifier, never the provider key.

────────

6. Canonical mutation classes

Every field and action exposed by the UI must be assigned one of these classes.

Class A — read-only canonical state

Examples:

• property facts;
• source assertions;
• calculation outputs;
• stage artifacts;
• audit records;
• executed document hashes;
• source-run results;
• existing approvals;
• current market activation hash.

The UI may filter, sort, compare, annotate through a separate structured correction proposal, or create a superseding record. It may not overwrite the record.

Class B — versioned configuration draft

Examples:

• target market scope;
• asset criteria;
• strategy lane and exits;
• source budgets and approved task parameters;
• comp policy values;
• repair calibration values;
• offer model parameters;
• scoring weights;
• buyer-liquidity thresholds;
• contract numeric terms.

Changes occur in an isolated draft and require validation, diff review, a version bump, an exact hash, impact analysis, and the existing approvals before promotion.

Class C — structured operational proposal

Examples:

• source-run intent;
• comp exception request;
• contact eligibility refresh request;
• outreach draft;
• offer packet;
• buyer-selection recommendation;
• settlement reconciliation.

The UI prepares and submits a proposal. The responsible deterministic service and human gate decide whether the next action can occur.

Class D — human-only external action

Examples:

• activating a market;
• enabling a source after promotion requirements pass;
• sending an approved message;
• delivering an offer;
• signing or amending a contract;
• selecting a buyer;
• approving settlement;
• releasing a wire lock.

The application may expose the control only to an authorized human, after reauthentication where required, with exact artifact/hash context and server-side gate verification.

Class E — never available

Do not render an action control for:

• arbitrary Actor execution;
• source access-control or CAPTCHA bypass;
• policy/gate override;
• model approval;
• model-initiated send/sign/payment/wire;
• editing protected legal text;
• creating proof of funds;
• using protected attributes or proxies;
• rewriting audit history;
• exiting DO_NOT_CONTACT through a normal deal action;
• storing or displaying wire/bank details.

A blocked-state explanation may mention that the capability does not exist. It must not display a tempting disabled override button.

────────

7. Information architecture and routes

7.1 Primary navigation

Use a restrained desktop-first shell with these top-level groups:

1. Overview
2. Setup and Readiness
3. Market and Strategy
4. Sources
5. Leads
6. Deals
7. Approvals
8. Outreach
9. Buyers
10. Transactions
11. Audit
12. System

Navigation visibility is derived from both role and capability. A user who cannot read PII does not receive a link that fetches PII and then masks it client-side.

7.2 Route map

```text
/setup
/setup/diagnostics
/setup/integrations
/setup/market-draft
/setup/readiness

/overview

/market
/market/readiness
/market/policies
/market/configurations
/market/configurations/new
/market/configurations/:draftId
/market/activation/:activationId

/strategy
/strategy/market
/strategy/sources
/strategy/underwriting
/strategy/scoring
/strategy/buyers
/strategy/contracts
/strategy/pilot

/sources
/sources/:sourceId
/sources/:sourceId/runs
/sources/runs/:runId
/sources/quarantine

/leads
/leads/:propertyId

/deals
/deals/:dealId
/deals/:dealId/property
/deals/:dealId/ownership
/deals/:dealId/comps
/deals/:dealId/repairs
/deals/:dealId/underwriting
/deals/:dealId/conversations
/deals/:dealId/compliance
/deals/:dealId/offers-contracts
/deals/:dealId/title
/deals/:dealId/buyers
/deals/:dealId/closing
/deals/:dealId/trace

/approvals
/approvals/:approvalId

/outreach
/outreach/:planId

/buyers
/buyers/:buyerId
/buyers/liquidity
/buyers/disposition/:dealId

/transactions
/transactions/:dealId

/audit
/audit/events/:eventId
/audit/artifacts/:artifactId
/audit/trace/:entityType/:entityId

/system/integrations
/system/access
/system/health
/system/capabilities
/system/logs
/system/about
```

7.3 Context bar

Every authenticated operational page must show:

• organization;
• active market;
• market status;
• active configuration version and short hash;
• current role/scope;
• environment mode;
• global holds or suspension;
• pending approval count;
• system capability degradation indicator.

This bar is not decorative. It prevents an operator from acting in the wrong market or assuming a draft is active.

────────

8. UI design system

8.1 Design objective

The interface is an operational console, not a marketing site. Optimize for:

1. correctness;
2. traceability;
3. fast scanning;
4. clear action boundaries;
5. low cognitive load;
6. predictable interaction;
7. accessibility;
8. visual polish only after the above are satisfied.

Avoid gradients, glassmorphism, oversized hero areas, decorative animation, excessive rounded cards, gamification, and metric theater.

8.2 Visual tokens

Use a restrained neutral palette with semantic status colors.

|Token          |Suggested value|Use                                       |
|---------------|--------------:|------------------------------------------|
|Page background|`#F7F8FA`      |Main application canvas                   |
|Surface        |`#FFFFFF`      |Cards, tables, drawers                    |
|Primary text   |`#111827`      |Main copy                                 |
|Secondary text |`#5F6B7A`      |Metadata and descriptions                 |
|Border         |`#DDE2E8`      |Dividers and field outlines               |
|Primary action |`#1F5F4A`      |Safe primary actions and active navigation|
|Information    |`#245FB3`      |Informational states and links            |
|Warning        |`#A85D00`      |Stale, expiring, thin evidence            |
|Critical       |`#B42318`      |Hard blocks, suspension, lock             |
|Success        |`#237A4B`      |Verified passes and completed states      |
|Neutral status |`#667085`      |Unknown, not evaluated, unsupported       |

Use semantic tokens in code. Never hard-code a status color inside a feature component.

8.3 Typography

• Use a clean system/sans-serif stack.
• Use a monospace stack for IDs, hashes, schema paths, config pointers, reason codes, and exact numeric formulas.
• Page title: 24–28 px.
• Section heading: 18–20 px.
• Operational table text: 13–14 px.
• Metadata: 12–13 px, never below accessible readability.
• Numbers use tabular numerals.

8.4 Layout

• Fixed/collapsible left navigation: approximately 240 px expanded.
• Persistent context bar: 48–56 px.
• Main content has a practical maximum width of approximately 1600 px; data tables may use the full viewport.
• Use 8 px spacing increments.
• Prefer one primary page column plus a contextual right drawer over grids of many cards.
• Filters stay above or beside the table they affect.
• Critical blocks and holds appear before charts and secondary content.

8.5 Responsive behavior

Desktop is the primary operating environment.

• At 1280 px and above: full navigation, tables, split panes, and drawers.
• At 768–1279 px: collapsed navigation, reduced columns, detail drawers.
• Below 768 px: triage/read-only priority. Allow reviewing status, approvals, deadlines, and evidence; do not squeeze complex config, comp, clause-diff, or financial workbenches into unsafe mobile controls.

8.6 Motion and loading

• Keep transitions under 200 ms and functional.
• Use skeletons only for short read loads.
• Long operations show an event timeline with actual stages and timestamps.
• Never animate a false percentage toward completion.
• A source run should show Preflight → Intent reserved → Provider started → Running → Snapshotting → Hash verification → Contract test → Adapter/quality → Promoted or quarantined.
• A model stage should show real operation events, not “AI is thinking” filler.

8.7 Accessibility

The application must meet an AA accessibility posture:

• complete keyboard navigation;
• visible focus states;
• semantic landmarks and headings;
• labeled controls and field errors;
• status conveyed through text and icon, not color alone;
• screen-reader announcements for async status changes;
• no hover-only information;
• table alternatives or summaries for complex graphs;
• minimum target sizes appropriate for touch;
• reduced-motion support;
• automated accessibility checks in CI plus manual keyboard review.

────────

9. Shared UX components and behavior

Build these components before feature pages. They are the common language of the system.

9.1 CapabilityBanner

Displays a capability state, the missing adapter/dependency, the operational consequence, and a setup link.

Examples:

• Model gateway not configured — cognitive stages cannot run.
• Durable workflow unavailable — production source runs are disabled.
• Object storage degraded — completed provider datasets cannot be promoted.

It must not conflate infrastructure absence with a policy block.

9.2 ReadinessGatePanel

Displays:

• gate status;
• primary reason code;
• contributing reason codes;
• governing policy/config path and version;
• exact missing or stale evidence;
• owner role;
• allowed resolution action;
• whether rerun is permitted;
• last evaluation time.

No generic “Something went wrong.”

9.3 ReasonCodeBadge and ReasonCodeDrawer

The badge shows the exact code. The drawer resolves it to:

• plain-language meaning;
• family;
• source taxonomy path;
• triggering facts;
• affected action;
• whether the condition is hard, soft, or informational;
• the next valid step.

The explanation must come from a server-side registry derived from shared/taxonomies/reason_codes.md; do not maintain a second handwritten frontend list.

9.4 ProvenanceLink and ProvenanceDrawer

Every derived value can open a trace showing:

1. output field;
2. value and classification (FACT, ESTIMATE, HYPOTHESIS, UNKNOWN);
3. calculation/model version;
4. stage contract;
5. config/policy versions;
6. input artifact;
7. source record and field path;
8. raw object URI and hash;
9. approval/override where relevant.

9.5 VersionPill

Displays path, version, short hash, status, and review date. Expiring or mismatched versions are visually distinct.

9.6 UntrustedContentFrame

Used for listing remarks, messages, transcripts, PDFs, attachments, source logs, filenames, and external text.

Requirements:

• visibly marked “External/untrusted content”;
• source and fetch time;
• plain-text rendering by default;
• no raw HTML execution;
• no inline script, remote image, or active link preview;
• suspected injection notice when flagged;
• copy action preserves source citation.

9.7 FactKindBadge

Allowed values only:

• FACT
• ESTIMATE
• HYPOTHESIS
• UNKNOWN

A hypothesis cannot use the same visual treatment as a fact.

9.8 RangeValue

Shows low/base/high or conservative values together, with units, confidence, and basis. Never collapse a range to one bold number by default.

9.9 ActionPreflightDialog

Every high-consequence mutation opens a preflight dialog that shows:

• action and stage;
• exact entity and market;
• artifact hash;
• policy/config versions;
• role and scope;
• required approvals;
• side effects;
• idempotency key;
• what will happen if the request times out;
• all current gate results;
• confirmation or reauthentication requirement.

The final button uses a specific verb: Start approved source run, Request activation approval, Grant approval for this hash, not Continue.

9.10 ArtifactDiffViewer

Supports structured and textual comparisons:

• JSON/YAML path diff;
• old/new values;
• unit and type;
• impact classification;
• affected stages;
• invalidated approvals;
• changed artifact hash;
• protected zones that cannot be edited.

9.11 ApprovalCard

Shows:

• requested action;
• exact artifact/hash;
• requesting stage and user;
• required role;
• separation-of-duties status;
• expiration;
• changes since prior version;
• reviewer checklist;
• grant/deny reason;
• authentication assurance;
• audit link.

9.12 SourceConflictPanel

Shows each source assertion separately with status, price, date semantics, fetch time, and provenance. Never choose a convenient winner silently.

9.13 RunTimeline

Renders immutable events, current status, retries, holds, cost, item count, snapshots, hashes, contract tests, and quarantine reasons. It handles at-least-once event delivery by event ID and never duplicates events visually.

9.14 SensitiveValueField

For credentials:

• value is write-only;
• paste and save are allowed;
• existing value is never returned;
• status is Not set, Configured, Invalid, Expiring, or Revoked;
• metadata includes last validation, last rotation, creator, and secret backend;
• rotate and revoke require reauthentication;
• browser autocomplete is disabled where appropriate;
• no reveal icon for a previously saved secret.

────────

10. Setup and onboarding UX

10.1 First-run objective

A new technical user should be able to clone, start, open the application, understand what is missing, connect the minimum infrastructure, create their own strategy draft, and reach a validated—not falsely activated—workspace without reading the whole repository first.

A new real-estate operator should understand why tokens alone do not authorize sourcing, outreach, offers, or contracts.

10.2 Local quick-start experience

The documented local path should be:

```text
1. Clone repository
2. Copy application environment example
3. Run one bootstrap command
4. Open the local application
5. Complete the setup wizard
```

The bootstrap command should:

• verify supported Docker/runtime prerequisites;
• start web, API, PostgreSQL, and S3-compatible local storage;
• apply the existing database schema without altering it;
• create only synthetic demo data when demo mode is selected;
• run python -m engine.cli doctor;
• report URLs and failures clearly;
• never generate a real market approval, source approval, buyer, legal certification, or title evidence.

10.3 Setup wizard stages

Step 1 — Environment and mode

Collect:

• Demo, Local connected, or Production;
• workspace path;
• deployment name;
• organization display name;
• timezone.

Behavior:

• production mode refuses local-dev auth and local embedded secrets;
• demo mode prevents external credentials from being used;
• changing mode requires explicit confirmation and audit.

Step 2 — Repository and deterministic-engine diagnostics

Run and display:

• workspace markers found;
• engine version;
• schema count;
• config parsing;
• doctor findings;
• existing tests availability;
• active/draft market status;
• intentionally unset blockers.

Warnings must explain that a passing doctor does not mean a market is legally or economically ready.

Step 3 — Authentication and access

Production fields:

• OIDC issuer;
• client ID;
• client secret through SecretStore;
• redirect URI;
• accepted audience;
• required MFA/assurance claim;
• group/claim-to-role mapping.

Local development:

• create a synthetic local principal with a permanent development banner;
• bind to localhost;
• disable this mode automatically when APP_ENV=production.

Step 4 — Canonical state infrastructure

Configure and test:

• core PostgreSQL URL;
• PII PostgreSQL URL/role;
• audit PostgreSQL URL/role;
• object-storage endpoint;
• bucket;
• region;
• encryption/versioning status;
• workflow adapter endpoint/namespace if present.

The UI shows separate health checks and never reports “Connected” when only one database role works.

Step 5 — Apify connection

Collect:

• APIFY_TOKEN as write-only secret;
• webhook shared secret;
• API base URL, defaulting to the documented official endpoint but editable only in advanced deployment settings;
• connection label.

Test:

• authenticated account lookup or a non-mutating approved endpoint;
• bearer authentication;
• token redaction;
• webhook secret storage;
• known Actor detail reads;
• no production run.

Show:

• configured/not configured;
• last test;
• actor-registry match state;
• unresolved Actor warning;
• production-run capability dependent on workflow and source approval.

Never expose a generic Actor ID + Run input.

Step 6 — Model gateway and AI provider

The user chooses:

• OpenAI;
• Anthropic;
• OpenAI-compatible endpoint;
• installed provider plugin.

Collect provider-specific credential and endpoint fields through the adapter schema.

Then configure normalized profiles:

• default_reasoning;
• long_context;
• economy;
• optional embedding only if a future feature needs it.

For each profile store:

• provider adapter;
• model ID;
• schema-output support;
• tool-use support metadata;
• context limit metadata;
• deployment label;
• enabled state;
• validation timestamp.

Run a harmless structured-output probe against a tiny schema. The probe receives no repository data, no tools, and no secret in its prompt.

Do not make a model “approved for production” solely because authentication worked. Connection status and regression approval are separate.

Step 7 — Operator identity and business posture

Collect only structured fields already required by the workspace:

• operator identity/business entity references;
• principal role holder;
• compliance owner;
• source owner;
• title/closing owner;
• available registrations/licenses as evidence references;
• risk-appetite inputs;
• budget/time constraints.

Do not let a user type “licensed” into a checkbox and treat it as verified. Evidence, issuer, dates, and reviewer are required.

Step 8 — Strategy draft

Open the Strategy Studio against a new draft, never the active file. Start from an empty schema-valid shape or an imported user-owned bundle. Do not prefill a “recommended” market or strategy.

The wizard must make all required sections visible:

• geography;
• asset scope;
• lane and exits;
• buyer archetype;
• price, ARV, rehab, and fee bands;
• source roles;
• budgets;
• underwriting regime/evidence;
• legal posture;
• outreach posture;
• pilot and kill criteria.

Step 9 — Source registration and promotion readiness

For every selected source/Actor, show the complete promotion checklist:

• identity resolved;
• owner/maintainer;
• current build;
• input schema;
• output schema fingerprint;
• bounded sample;
• pricing/cost evidence;
• terms and source-rights review;
• risk tier;
• intended purpose;
• geography;
• permitted fields;
• prohibited uses;
• retention;
• adapter;
• contract tests;
• fallback;
• human approvals.

A source remains disabled until all required evidence and approvals exist.

Step 10 — Legal, title, buyer, and operating readiness

Show separate evidence checklists for:

• policy pack;
• disclosure applicability;
• counsel certification;
• title/closing partner acceptance;
• contract templates;
• outreach channels;
• buyer depth by required buy-box cells;
• current proof of funds;
• transaction-cost confirmation;
• local repair-cost calibration.

No “mark all complete.”

Step 11 — Validation and activation request

Run:

• target-market schema validation;
• canonical config parsing;
• doctor;
• source gate preflight;
• policy/readiness checks;
• impact and unresolved-value report;
• exact configuration hash;
• diff against prior version when one exists.

Then allow only:

• export draft;
• save draft;
• request required approvals;
• view blocked dependencies.

Activation is a separate human action after required approvals and separation of duties pass.

10.4 Setup completion states

Use these explicit milestones:

• APPLICATION_BOOTSTRAPPED
• INFRASTRUCTURE_CONNECTED
• CREDENTIALS_CONFIGURED
• STRATEGY_DRAFTED
• STRATEGY_VALIDATED
• READINESS_BLOCKED
• APPROVALS_PENDING
• MARKET_ACTIVATED

Do not show a generic “Setup complete” before market activation. A user may complete technical setup while the operating system correctly remains blocked.

────────

11. Strategy and Configuration Studio

11.1 Purpose

The Strategy Studio gives an operator a usable frontend for their own market and operating assumptions while preserving “one fact, one canonical home.” It is not a free-form YAML editor by default and not a library of ready-made strategies.

11.2 Basic and advanced modes

Basic mode

Shows the fields a real-estate operator is expected to understand directly:

• market and geography;
• property class;
• acquisition lane;
• primary/fallback exits;
• price/ARV/rehab bands;
• target/minimum fee;
• buyer archetype and depth;
• source selection and budgets;
• pilot size and kill criteria;
• inspection/earnest/deposit bands;
• allowed outreach posture after certification.

Advanced mode

Shows policy parameters whose changes can materially alter selection or pricing:

• comp strict bands and tolerance ceilings;
• adjustment ceilings;
• corroboration requirements;
• repair multipliers, components, evidence tiers, and contingency;
• offer discount factors and pressure-test values;
• scoring weights and score bands;
• buyer-liquidity dimensions, freshness, and concentration;
• buyer-performance thresholds;
• contract numeric terms;
• source retention/field/purpose controls.

Advanced mode requires an explicit warning and displays affected stages and approvals. It does not relax validation or authority.

11.3 Field registry

Create packages/config-ui-metadata/ as presentation metadata only. Each editable field registry entry must contain:

```text
canonical_path
json_pointer
label
short_description
long_help_source_path
input_type
unit
group
basic_or_advanced
mutation_class
required_role
approval_impact
affected_stages
sensitive
```

It must not contain business defaults, numerical constraints, enums, formulas, or reason-code behavior when those already exist in canonical schemas/config. Tests must fail when a registry pointer no longer resolves.

11.4 Configuration draft lifecycle

1. Create draft from the current canonical version or a blank schema shape.
2. Acquire draft lock with owner and expiry.
3. Edit structured fields; never write _config during editing.
4. Client validation for immediate UX only.
5. Server schema validation as authority.
6. Semantic validation using existing engine/doctor/gates.
7. Generate diff by canonical path.
8. Compute impact: affected stages, cached artifacts, approvals, eligibility, market activation, source approvals, and model evaluations.
9. Bump version deterministically by incrementing the final numeric segment for value-only changes. Schema-shape changes are not supported through the UI.
10. Compute proposed hash from parsed canonical content.
11. Request approvals against the exact hash.
12. Revalidate immediately before promotion.
13. Promote atomically under a workspace lock; no partial multi-file state.
14. Clear config caches in the application process.
15. Write config/audit records and optional local Git commit after explicit confirmation.
16. Require reactivation wherever existing policy says the activation hash is invalidated.

11.5 Draft storage

Store draft operations in the configured DraftStore; the default local implementation is local_data/config_drafts/. A production DraftStore may use durable application storage, but never a live competing policy table. A draft includes:

• draft ID;
• base path/version/hash;
• JSON Patch operations or complete parsed document;
• owner;
• created/updated times;
• lock state;
• validation results;
• proposed version/hash;
• approval references;
• export checksum.

Draft data is explicitly non-canonical until promotion.

11.6 YAML handling

Use a round-trip YAML parser in the application service to preserve comments, key order, and human readability. Do not rewrite every canonical file with generic PyYAML formatting merely because one field changed.

On promotion:

• write to a temporary file;
• parse and validate the temporary file;
• run semantic checks against the complete proposed workspace;
• fsync where supported;
• atomically replace the canonical file;
• never leave half-written YAML.

11.7 Import and export

Support:

• import user-authored YAML;
• import a signed/versioned strategy bundle;
• export proposed YAML;
• export a redacted strategy bundle;
• export a patch/diff.

A bundle includes:

• manifest;
• config files;
• versions;
• hashes;
• schema versions;
• required external evidence checklist.

A bundle never includes:

• secrets;
• PII;
• raw source datasets;
• approvals claimed by another deployment;
• legal certifications claimed by another operator;
• title-partner evidence;
• proof of funds;
• active-market status.

Importing a bundle always creates a draft and strips non-portable approval/activation state.

11.8 Exact strategy sections

Market scope

• market ID/name;
• state;
• metro;
• counties/cities/ZIPs included;
• excluded areas;
• timezone;
• neutral business rationale;
• local overlays.

Asset scope

• included/excluded property types;
• residential class;
• beds/baths/square-footage bands;
• year-built bands;
• occupancy rules;
• legal-use constraints;
• price, ARV, and rehab bands.

Operating strategy

• acquisition lane;
• primary exit;
• fallback exit;
• buyer type;
• assignment/double-close posture;
• fee target/minimum/maximum;
• expected timeline;
• required contingency.

Underwriting

• approved market regime;
• comp strict bands;
• broad candidate limits;
• minimum evidence by stage;
• renovation-grade requirements;
• adjustment ceilings;
• corroboration;
• repair local cost index and evidence;
• offer discount factor selection;
• buyer pressure test;
• transaction costs;
• title-partner confirmation.

Buyer liquidity

• cell dimensions;
• price-band width;
• minimum buyers to source/contract/high-volume;
• POF age;
• buy-box age;
• concentration;
• backup-buyer requirements.

Sources

• source purpose;
• actor/task/build;
• enabled state only after promotion;
• geography;
• fields;
• prohibited uses;
• retention;
• cadence;
• item/time/cost caps;
• daily/monthly budgets;
• fallback;
• kill criteria.

Scoring

• hard gates are visible but not editable as casual toggles;
• feature weights;
• weight total validation;
• normalization sources;
• missing-feature behavior;
• queue bands;
• calibration state.

Contracts and transaction terms

• inspection minimum/target/maximum;
• seller earnest-money band;
• assignee deposit band and basis;
• POF requirements and age;
• assignment posture;
• marketing-rights determination state.

Pilot

• pilot size;
• budget;
• success metrics;
• conservative confidence requirement;
• compliance stop criteria;
• source/market kill criteria;
• expansion gate.

11.9 Protected configuration not exposed as ordinary switches

The following may be displayed with their source path and rationale but not offered as normal toggles:

• never_granted tool capabilities;
• Tier D source prohibition;
• unresolved Actor prohibition;
• whole-batch quarantine on contract failure;
• no source-access-control bypass;
• absent-is-not-permission behavior;
• no LLM value as calculation input;
• protected-feature prohibition;
• audit append-only behavior;
• DO_NOT_CONTACT absorbing behavior;
• approval hash binding;
• no model approval;
• no wire/bank storage;
• no automated proof-of-funds generation;
• no unverified buyer counted toward depth;
• no arbitrary source/HTTP execution.

────────

12. Exact application surfaces and screen contracts

The existing ten surface contracts remain authoritative. The implementation below turns each contract into concrete routes, page composition, states, actions, and tests. Do not collapse these surfaces merely because several use the same records. Their separation reflects different authority, risk, and operator intent.

12.1 Home / Operations Overview

Route: /

This is an additive navigation surface, not a replacement for any canonical surface.

Primary purpose

Answer four questions in under ten seconds:

1. Is this installation configured and healthy?
2. Is a market active, suspended, or still a draft?
3. What requires human attention now?
4. What is the next permitted action?

Layout

1. System readiness strip
  • database;
  • object storage;
  • workflow adapter;
  • Apify connection;
  • model gateway/provider;
  • identity/MFA;
  • audit chain;
  • current Git/config revision.
2. Active market card
  • market name and status;
  • configuration version/hash;
  • policy pack review date;
  • activation date;
  • reason codes if inactive/suspended;
  • link to Market Console.
3. Attention queue
  • approvals awaiting the current user’s authorized role;
  • quarantined source runs;
  • expiring eligibility decisions;
  • deadlines inside warning windows;
  • stale buyer evidence;
  • unresolved configuration blockers;
  • incidents and wire locks.
4. Operational funnel
  • counts by canonical deal state;
  • denominators and as-of time;
  • no vanity “lead volume” hero metric.
5. Source spend card
  • current daily/monthly spend against cap;
  • source failures and quarantine count;
  • next scheduled run only when a durable scheduler exists.
6. Recent mandatory events
  • latest market, source, deal, approval, opt-out, incident, and closing events.

Actions

• Continue setup.
• Open the next authorized review item.
• Resume a held workflow only when the existing release gate is satisfied.
• Never include a global “run everything” button.

Empty state

A fresh installation shows a six-step setup checklist and a prominent statement that no market, source, outreach, or offer capability is active.

────────

12.2 Market and Compliance Console

Routes:

• /markets
• /markets/new
• /markets/:marketId
• /markets/:marketId/configuration
• /markets/:marketId/compliance
• /markets/:marketId/activation
• /markets/:marketId/history

Market list

Columns:

• state/metro;
• status;
• active configuration version;
• hash short form with copy control;
• activation age;
• earliest constituent expiry;
• title-partner confirmation;
• verified buyer threshold;
• source approval completeness;
• blocker count.

Default sort: blocked/suspended first, then nearest expiry, then name.

Market detail header

• exact status;
• configuration hash;
• activation ID;
• approved principal;
• approved compliance identity;
• current policy pack;
• status explanation;
• latest verification time.

Tabs

1. Readiness
  • checklist grouped by configuration, legal/compliance, credentials, title/closing, buyers, sources, templates, tests;
  • each item links to evidence and owner role;
  • unresolved means blocked, never assumed not applicable.
2. Configuration
  • rendered target market with field provenance;
  • link to Configuration Studio draft or history;
  • activation hash comparison.
3. Policy packs
  • jurisdiction, version, certification, effective/review dates, blocking issues, approval hash.
4. Credentials
  • kind, authority, holder, verification, effective/expiry dates;
  • no secret documents inline unless role and deal/market scope allow access.
5. Title and closing
  • partner identity, supported structures, written-evidence pointer, fee-book confirmation state.
6. Templates and disclosures
  • version, content hash, effective/review dates, status;
  • protected text rendered read-only.
7. Sources/channels/exits matrix
  • explicit allowed, denied, unresolved, and expired intersections.
8. Tests
  • doctor, schema, policy, contract, and regression outcomes with exact command/revision.
9. History
  • every prior configuration and activation;
  • diff and reason for supersession;
  • no destructive overwrite.

Activation review page

Render a fixed sequence:

1. proposed configuration summary;
2. exact SHA-256;
3. diff against prior active version;
4. all dependencies and evidence;
5. all unresolved/blocking reason codes;
6. principal approval state;
7. compliance approval state;
8. expiry derived from the earliest constituent review date;
9. final activation action only when both different identities have valid approvals.

The page may create an activation request. It must not let a single user directly flip market.status to APPROVED.

Failure UX

On suspension, replace normal actions with:

• reason code and source;
• dependency that lapsed;
• affected capabilities;
• preserved deal states;
• runbook;
• responsible role;
• re-certification path.

────────

12.3 Source Operations Console

Routes:

• /sources
• /sources/:sourceId
• /sources/:sourceId/actors/:actorId
• /source-runs
• /source-runs/:runId
• /quarantine

Source list

Columns:

• source name/ID;
• method;
• risk tier;
• operational status;
• approved purposes;
• terms review countdown;
• active Actor/task count;
• last run;
• last successful verified snapshot;
• current spend;
• quarantine count;
• fallback.

Filters may include status, risk tier, purpose, review horizon, run state, and source owner. They may not include protected seller characteristics or hidden provider rankings.

Source detail tabs

1. Overview — rights, purpose, fields, retention, fallback, owner, approvals.
2. Actors — actor ID, resolved identity, owner, build, adapter, schema snapshot, review date, production state.
3. Tasks — approved market, purpose, immutable template version, caps, cadence, enabled state.
4. Runs — duration, lifecycle, cost, item count, provider IDs, hashes, contract result, idempotency.
5. Quality — completeness, duplicates, leakage, conflict, schema stability, cost per funnel milestone.
6. Rights and retention — allowed/dropped fields, prohibited uses, contact/display/redistribution posture, delete date.
7. History — versioned source and Actor changes.

Create source-run intent

The form must allow only:

• an approved market;
• an approved source;
• an approved Actor/task pair;
• an approved purpose;
• target-market-derived geography;
• template-declared filters;
• caps at or below approved ceilings;
• an operator note;
• a generated idempotency key preview.

Never accept an arbitrary Actor ID, arbitrary URL, arbitrary request body, arbitrary fields, arbitrary geography, or a cap above policy.

Run detail

Display the real lifecycle as a timestamped stepper:

intent recorded → preflight → provider start reconciled → running → provider terminal → snapshot streaming → count/hash verification → schema contract → adapter/field policy → quality checks → complete or quarantined

Each step shows:

• start/end;
• current state;
• provider/reference IDs;
• inputs and hashes;
• reason codes;
• retry classification;
• responsible component;
• available human action.

Do not show a simulated percentage. Where progress is unknowable, show elapsed time, current step, last provider event, and next poll/reconciliation time.

Quarantine detail

• whole-batch status;
• immutable raw snapshot link and hash;
• schema diff;
• count/hash reconciliation;
• quality failures;
• affected adapter/version;
• source owner;
• allowed outcomes: keep quarantined, supersede adapter/config through review, or release after authorized evidence.

A quarantine release is a mutation with source-owner approval. It is not an “ignore” button.

Kill switch

The source detail header includes a high-salience kill action for an authorized human. It requires:

• current source state;
• effect summary;
• reason;
• re-authentication/MFA;
• confirmation of affected scheduled/running work;
• append-only audit event.

The UI must not offer CAPTCHA bypass, proxy rotation, credential substitution, or any similar evasion concept.

────────

12.4 Lead Inbox

Route: /leads

Purpose

Present one row/card per canonical property while preserving source disagreement, evidence state, eligibility, liquidity, economics, and work required.

Default table columns

• address / property ID;
• source badges;
• newest source observation;
• conflict indicator;
• property type;
• asking/source price range;
• fact signal count;
• hypothesis signal count;
• preliminary ARV range;
• preliminary repair range;
• preliminary offer state;
• buyer-liquidity cell and level;
• contact eligibility;
• hard-gate status;
• score/band only if all gates passed;
• estimated human minutes;
• current deal stage.

Required filters

• market;
• canonical status/stage;
• source;
• freshness;
• source conflict;
• property type;
• price/ARV/repair ranges;
• signal type;
• buyer liquidity;
• gate/reason family;
• contact eligibility;
• score band;
• evidence completeness;
• assigned role/owner.

Prohibited filters

Anything based on or proxying protected characteristics, neighborhood demographics, inferred vulnerability, names/language, household composition, health/disability, or opaque vendor “distress” scores.

Row expansion

Show:

• per-source prices/statuses and times;
• top fact signals;
• hypotheses in a visually separate block;
• missing/contradictory evidence;
• reason panel;
• next permitted stage;
• estimated operator effort;
• links to dossier and semantic trace.

Empty and blocked states

A blocked property remains visible unless source policy requires removal. Display why it was blocked and whether the issue is resolvable, requires human evidence, or is terminal. Do not silently remove it from counts.

────────

12.5 Deal Dossier

Route: /deals/:dealId

Persistent dossier header

• canonical address and deal ID;
• market;
• current state;
• prior state when held;
• stage number and name;
• active workflow ID/capability state;
• configuration/policy version;
• blocker/reason summary;
• approval status;
• next permitted action.

Stage rail

Show all stages 02–18 with one of:

• not reached;
• available;
• running;
• completed;
• awaiting human;
• blocked;
• quarantined;
• held;
• superseded.

Clicking a stage opens its exact inputs, outputs, versions, reason codes, tool calls, model calls, approval, and event history. The rail is navigation, not a way to jump states.

Twelve tabs

1. Property and listing timeline

• canonical physical facts;
• per-source assertions;
• listing-event chronology;
• conflict matrix;
• map;
• every value’s provenance affordance.

2. Ownership and authority

• owner records separate from contacts;
• ownership interests;
• authority evidence;
• right-party confidence;
• capacity/authority checklist;
• PII redaction based on role.

3. Comps and map

• current preliminary/final comp set;
• strict-band counts;
• corroboration state;
• ARV range;
• link to Comp Workbench.

4. Repairs and condition

• estimate kind;
• condition profile;
• low/base/high;
• component scope;
• evidence tier per item;
• initial/binding eligibility;
• inspection-window requirement;
• local cost calibration state.

5. Underwriting scenarios

• rule offer five-step calculation;
• buyer-side exit cases;
• rule and buyer ceilings;
• controlling basis;
• buyer-pressure result;
• sensitivity cases;
• gate results;
• assumptions and versions.

6. Conversations and commitments

• direction/channel/time;
• untrusted-content rendering;
• facts, claims, commitments, questions, and unknowns separated;
• recording-permission state;
• no hidden recording control.

7. Compliance and disclosures

• eligibility decisions;
• policy path;
• consent/suppression;
• disclosure applicability and delivery;
• expiry countdowns;
• immediate opt-out action.

8. Offers and contracts

• version chain;
• economic envelope;
• document hashes;
• protected-clause diff;
• approval and delivery state;
• link to Offer/Contract Workbench.

9. Title and diligence

• item register;
• owner role;
• severity;
• curability;
• cost;
• due date;
• citation/evidence;
• title partner determinations clearly distinct from model summaries.

10. Buyers and disposition

• matching cell;
• buyer matches;
• proof/freshness;
• offer matrix;
• selected/backup buyer approvals;
• interest being marketed.

11. Closing and financials

• closing path;
• milestones;
• settlement reconciliation;
• variance;
• wire lock;
• funding/recording confirmation;
• no bank or wire details.

12. Provenance and audit

• semantic trace for every selected field;
• stage and state events;
• approvals;
• model/tool calls;
• versions;
• audit-chain status.

Version behavior

No tab edits a historical artifact in place. Corrections create a new artifact/version and visibly link supersedes and superseded_by.

────────

12.6 Comp Workbench

Route: /deals/:dealId/comps/:stage

Main layout

• left: subject summary and controls;
• center: synchronized map;
• right/bottom: candidate table and valuation result.

Candidate table

Columns:

• included/excluded;
• rank;
• strict-band membership;
• source and verification;
• distance;
• sale age;
• price/date kind;
• size/bed/bath/year;
• renovation grade;
• adjustments;
• adjusted price;
• similarity/completeness;
• evidence tier;
• reason code.

Interaction rules

• Engine result is read-only.
• A permitted exception creates an exception request naming the deal, comp source record, rule, justification, approver role, base artifact hash, and expiry condition.
• The UI may stage a proposed exception but must not mutate the comp engine output.
• Non-exceptionable rules render no override affordance.
• A changed input invalidates the approval and recomputes a new artifact.

Valuation panel

• low/base/high/conservative;
• base method and fallback;
• count, corroboration, dispersion;
• strict and renovated counts;
• confidence;
• exact policy version;
• all exclusions grouped by code;
• “what would change this result” evidence list.

Map requirements

• subject and candidate markers;
• distinct included/excluded styling;
• radius rings for strict/preferred/tolerance bands;
• submarket boundary when available;
• no demographic overlays.

────────

12.7 Outreach Queue

Route: /outreach

Do not enable this surface for real contact until Rollout Phase 2 dependencies are demonstrated. In earlier modes it is a read-only preview of artifacts and blockers.

Queue columns

• deal/property;
• recipient label, masked unless PII permission exists;
• channel;
• eligibility status;
• eligibility expiry;
• suppression snapshot age;
• consent basis;
• template/version;
• draft hash;
• disclosure completeness;
• send window;
• frequency cap usage;
• approval state;
• status/reason codes.

Review drawer

1. recipient and right-party confidence;
2. source-use rights;
3. full deterministic eligibility path;
4. untrusted supporting content;
5. editable draft zone;
6. immutable disclosure blocks;
7. merge-field resolution;
8. exact rendered body and hash;
9. approval requirement;
10. send-time revalidation explanation.

Editing draft-zone text creates a new draft hash and invalidates prior approval. Disclosure blocks cannot receive focus in edit mode.

Human send control

The UI may expose an authorized human send adapter only when all required tokens are present. Before dispatch, the backend re-reads eligibility, suppression, consent, ownership, policy, template, disclosure, time window, frequency, approval, and idempotency state. The browser’s displayed state is never sufficient authorization.

Mandatory opt-out control

Every queue item and conversation surface includes one immediate global opt-out action. Confirmation explains that it suppresses the entity across channels, cancels queued work, and is absorbing absent verified affirmative re-consent.

Explicit prohibitions

• no bulk select/send;
• no automated SMS/voice controls unless a separately certified future lane exists;
• no “send anyway”;
• no stale eligibility reliance;
• no disclosure editing;
• no arbitrary template;
• no hidden recipient endpoint in logs or URLs.

────────

12.8 Offer and Contract Workbench

Route: /deals/:dealId/offer-contract

Do not enable real delivery/e-sign actions until Rollout Phase 3 dependencies exist.

Sections

1. Final underwriting readiness
  • final-stage artifact;
  • offer-deliverable gate;
  • buyer-pool evaluation;
  • comp and repair qualification;
  • cost-book confirmation.
2. Economic envelope
  • offer price, max, fee, earnest money, inspection, exit;
  • each current value against permitted bounds;
  • hard rejection on out-of-envelope values.
3. Template lock
  • market, template ID/version/hash, review date;
  • protected vs fillable zones.
4. Field map
  • each filled value, canonical source, and validation state;
  • no unmapped field entry.
5. Disclosure checklist
  • applicability, anchor, block version, delivery/signature state.
6. Clause diff
  • filled field;
  • unchanged protected text;
  • protected change;
  • addition;
  • removal;
  • counsel escalation.
7. Document preview
  • draft watermark in rendered bytes;
  • exact hash;
  • no executed-document styling until execution is recorded.
8. Approval
  • artifact/hash, approver role, auth assurance, expiry, changes since prior approval.
9. Delivery/e-sign status
  • human-only adapter status;
  • receipt/reference;
  • no model action.
10. Deadlines
  • extracted terms and derived calendar with owners and warnings.

Counteroffer behavior

A counter is ingested as untrusted input, diffed deterministically, and evaluated against existing economic/legal bounds. A protected-clause change or ambiguous authority blocks. The model may summarize; it does not accept.

────────

12.9 Buyer Graph and Disposition Board

Routes:

• /buyers
• /buyers/:buyerId
• /buyer-liquidity
• /deals/:dealId/disposition

Buyer list

• buyer identity;
• computed verification state;
• active buy-box count;
• nearest buy-box expiry;
• proof-of-funds age/expiry;
• assignment posture;
• performance score with provisional label;
• event denominator;
• flags/suspension;
• last observed activity.

Buyer detail tabs

1. Identity and authorized contacts.
2. Structured buy boxes.
3. Proof of funds metadata and issuer-verification state.
4. Performance events and derived metrics.
5. Deal history.
6. Consent and communication permissions.
7. Audit.

Never display a manually set VERIFIED badge without showing the underlying elements that currently satisfy verification.

Buy-box editor

A structured form generated from _config/buyers/buy_box_spec.yaml. Free text is limited to advisory exclusions and cannot widen structured fields. Save performs field validation, freshness calculation, and market/submarket checks.

Liquidity heat map

• dimensions: submarket, property type, price band, condition, strategy;
• verified buyer count;
• level;
• source/contract permission;
• concentration;
• stale state;
• click-through to contributing buyers;
• no demographic layers.

Disposition board

• diligence/marketing readiness;
• interest being sold;
• approved target list;
• buyer matches with explanations;
• structured offer matrix;
• expected-close ranking;
• selected and backup buyer approval;
• deposit and POF controls;
• no headline-price-only sorting as the default or recommendation.

Human selection requires the exact offer matrix hash. A model recommendation cannot populate selected_buyer_id.

────────

12.10 Transaction Timeline

Route: /deals/:dealId/transaction

Persistent risk header

• closing path;
• target closing date;
• title status;
• unresolved critical items;
• next hard deadline;
• buyer deposit/funding status;
• wire-lock state;
• settlement approval state.

Timeline lanes

• contract obligations;
• title/escrow;
• diligence/access;
• buyer deposit/funding;
• disclosures/documents;
• settlement;
• closing/recording.

Each item shows owner, source, due time, warning window, blocking effect, evidence, and current state.

Diligence register

Supports structured updates by authorized human roles. A model-produced summary appears separately and cannot set curable, mark an item resolved, or approve a cure.

Settlement reconciliation

• line-by-line signed agreement vs settlement statement;
• categorized costs;
• expected/actual/variance;
• unexplained variance;
• source document hashes;
• authorized human approval only.

Wire controls

• prominent lock state and lock action;
• trusted closing-partner callback number from a separately verified registry, visible only to authorized humans;
• callback completion record;
• never render account/routing/wire instructions;
• lock release requires finance/principal authority as defined by policy;
• funding cannot be recorded while locked.

────────

12.11 Audit and Semantic Trace

Routes:

• /audit
• /audit/events/:auditId
• /trace/:entityType/:entityId
• /trace/:entityType/:entityId/:fieldPath

Audit explorer

Filters:

• time;
• category/action/outcome;
• actor kind/identity/role;
• market/deal;
• reason family/code;
• policy version;
• approval;
• correlation ID;
• PII class;
• external action;
• stage.

Columns show sequence, chain status, action, outcome, actor, resource, reason, approval, correlation, and time.

No edit/delete action exists.

Semantic trace view

Render the chain as expandable nodes:

displayed field → artifact field → deterministic calculation or model output → stage run → stage contract → policy/config versions → input artifact → source record → raw object/hash → approval/override → audit event

Each node includes:

• type and ID;
• version/hash;
• time;
• fact/estimate/hypothesis/unknown status;
• evidence tier;
• accessible source reference;
• reason codes;
• whether content is untrusted;
• whether access was redacted.

The trace endpoint must be available from every material number and decision via a consistent provenance button.

Chain verification

Show:

• last verified sequence;
• expected/actual hash;
• gaps;
• verification timestamp;
• incident link when invalid.

Do not claim the chain is valid merely because records loaded.

────────

12.12 Settings and installation administration

Routes:

• /settings/connections
• /settings/models
• /settings/storage
• /settings/workflow
• /settings/security
• /settings/access
• /settings/system

These screens manage installation plumbing, not wholesaling policy.

Connections

• Apify;
• model providers/gateway;
• object storage;
• database read/write capabilities;
• identity provider;
• workflow adapter;
• optional human-action adapters.

Each connector has:

• state: NOT_CONFIGURED | CONFIGURED_UNTESTED | HEALTHY | DEGRADED | BLOCKED;
• credential source: environment, encrypted local secret store, or external manager;
• capability set;
• last test;
• last error with sanitized detail;
• replace/revoke/test actions;
• documentation link from local docs.

Access

• users and external subject;
• role grants;
• market/deal scope;
• expiry;
• grantor;
• separation-of-duties warnings;
• access review export.

System

• application/API/engine versions;
• Git commit and working-tree state;
• schema version/checksum;
• runtime mode;
• enabled capabilities;
• environment validation;
• doctor result;
• test evidence;
• queue/worker status;
• telemetry state;
• backup/restore evidence;
• data retention jobs.

────────

13. Backend-for-frontend and API contract

The browser must never import Python, execute shell commands, read repository files directly, connect to PostgreSQL directly, or call Apify/model providers directly. All operations pass through the application API.

13.1 API style

• Base path: /api/v1.
• JSON over HTTPS for request/response operations.
• Server-Sent Events for read-only live progress/event streams; use WebSockets only if bidirectional real-time requirements appear later.
• OpenAPI generated from FastAPI/Pydantic models.
• Generate the TypeScript client from OpenAPI; do not maintain hand-written duplicate request/response interfaces.
• All timestamps: RFC 3339 UTC in transport, localized only for display.
• All money: decimal strings plus currency, never floating-point JSON numbers.
• All hashes: lowercase 64-character SHA-256.
• All list endpoints: cursor pagination, stable sort key, explicit total only where cheap and truthful.
• All mutation endpoints: idempotency key where the operation is retryable or externally consequential.
• All state-changing responses: audit/event reference.

13.2 Standard success envelope

```json
{
  "data": {},
  "meta": {
    "request_id": "req_...",
    "served_at": "2026-08-20T00:00:00Z",
    "runtime_mode": "REFERENCE_LOCAL",
    "capabilities": ["CONFIG_EDIT", "ENGINE_READ", "APIFY_TEST"],
    "versions": {
      "app": "...",
      "api": "...",
      "engine": "...",
      "git_commit": "...",
      "market_configuration_sha256": null
    }
  },
  "warnings": [],
  "reason_codes": []
}
```

reason_codes may be non-empty on a successful read. A warning is not a bypass.

13.3 Standard error envelope

Use Problem Details semantics:

```json
{
  "type": "urn:agentic-wholesale:problem:policy-block",
  "title": "Source run blocked",
  "status": 409,
  "detail": "The selected Actor is unresolved and cannot execute.",
  "instance": "/api/v1/source-run-intents/...",
  "request_id": "req_...",
  "reason_codes": ["SOURCE_RIGHTS.ACTOR_UNRESOLVED"],
  "resolution": [
    {
      "kind": "HUMAN_REVIEW",
      "owner_role": "SOURCE_OWNER",
      "required_evidence": ["Actor identity", "schema snapshot", "terms review"],
      "runbook": "shared/runbooks/..."
    }
  ],
  "versions": {},
  "retryable": false
}
```

HTTP mapping:

• 400 malformed request;
• 401 unauthenticated;
• 403 authenticated but not authorized;
• 404 invisible/not found within scope;
• 409 deterministic policy/state/hash/idempotency conflict;
• 412 stale ETag/base hash or expired approval;
• 422 schema validation;
• 429 application/provider rate or spend guard;
• 503 required adapter unavailable;
• 504 bounded provider timeout with explicit reconciliation state.

Do not return stack traces, raw provider bodies, secrets, PII, document content, or database details.

13.4 Concurrency control

Every editable draft and human-review artifact carries:

• version;
• base_sha256 or ETag;
• updated_at;
• updated_by.

Mutations require If-Match. On conflict, return 412 with both revision metadata and a field-level diff. Never silently last-write-wins.

13.5 Capability endpoint

GET /api/v1/system/capabilities

Return each capability with:

• state;
• reason;
• required adapter;
• configured connection;
• permitted roles;
• available runtime mode;
• test timestamp;
• remediation.

Example capabilities:

• CONFIG_READ;
• CONFIG_DRAFT_WRITE;
• CONFIG_PROMOTE_LOCAL;
• ENGINE_DOCTOR;
• ENGINE_VALIDATE;
• DATABASE_READ;
• DATABASE_WRITE;
• PII_READ;
• AUDIT_READ;
• AUDIT_WRITE;
• APIFY_DISCOVERY;
• APIFY_BOUNDED_SAMPLE;
• APIFY_PRODUCTION_RUN;
• MODEL_CALL;
• WORKFLOW_START;
• WORKFLOW_SIGNAL;
• HUMAN_SEND_ADAPTER;
• ESIGN_ADAPTER;
• OBJECT_READ;
• OBJECT_WRITE.

The frontend renders controls from this response plus user authorization. It must not infer capability from the presence of a URL or token alone.

13.6 System/setup endpoints

```text
GET    /system/status
GET    /system/capabilities
GET    /system/versions
POST   /system/doctor
GET    /system/doctor/:runId
GET    /setup/checklist
GET    /connections
POST   /connections/:connector/test
PUT    /connections/:connector/credential
DELETE /connections/:connector/credential
GET    /connections/:connector/capabilities
```

Credential requests accept a secret only in the request body over HTTPS. Responses return metadata, never the value.

13.7 Configuration endpoints

```text
GET    /config/catalog
GET    /config/files/:configKey
GET    /config/files/:configKey/schema
GET    /config/history/:configKey
POST   /config/drafts
GET    /config/drafts/:draftId
PATCH  /config/drafts/:draftId
POST   /config/drafts/:draftId/validate
POST   /config/drafts/:draftId/doctor
GET    /config/drafts/:draftId/diff
POST   /config/drafts/:draftId/submit-review
POST   /config/drafts/:draftId/withdraw
POST   /config/drafts/:draftId/promote-local
```

promote-local requires a valid review/approval state and writes atomically to the canonical path. It never pushes a remote branch. An optional explicit local Git commit may be a separate human action only after all tests pass.

13.8 Market endpoints

```text
GET    /markets
POST   /markets
GET    /markets/:marketId
GET    /markets/:marketId/readiness
GET    /markets/:marketId/configurations
POST   /markets/:marketId/activation-requests
GET    /markets/:marketId/activation-requests/:requestId
POST   /markets/:marketId/activation-requests/:requestId/approvals
POST   /markets/:marketId/activation-requests/:requestId/deny
POST   /markets/:marketId/suspension-requests
GET    /markets/:marketId/policies
GET    /markets/:marketId/credentials
GET    /markets/:marketId/templates
```

There is no generic PATCH /markets/:id/status.

13.9 Source endpoints

```text
GET    /sources
GET    /sources/:sourceId
GET    /sources/:sourceId/actors
GET    /sources/:sourceId/tasks
GET    /source-runs
GET    /source-runs/:runId
GET    /source-runs/:runId/events
GET    /source-runs/:runId/schema-diff
POST   /source-run-intents
GET    /source-run-intents/:intentId
POST   /source-run-intents/:intentId/execute
POST   /source-runs/:runId/abort-request
POST   /sources/:sourceId/kill-requests
GET    /quarantine
GET    /quarantine/:runId
POST   /quarantine/:runId/release-requests
```

The execute request contains an approved task_id; it does not contain arbitrary Actor input. The backend materializes input from canonical configuration and approved template.

13.10 Lead and deal endpoints

```text
GET    /leads
GET    /leads/facets
GET    /deals
GET    /deals/:dealId
GET    /deals/:dealId/stages
GET    /deals/:dealId/stages/:stageId
POST   /deals/:dealId/stage-requests
GET    /deals/:dealId/timeline
GET    /deals/:dealId/signals
GET    /deals/:dealId/underwriting
GET    /deals/:dealId/comps
GET    /deals/:dealId/repairs
GET    /deals/:dealId/eligibility
GET    /deals/:dealId/outreach
GET    /deals/:dealId/offers
GET    /deals/:dealId/contracts
GET    /deals/:dealId/diligence
GET    /deals/:dealId/disposition
GET    /deals/:dealId/closing
```

stage-requests validates the requested stage against current state and the existing stage contract. It does not accept a target deal status.

13.11 Human approval endpoints

```text
GET    /approvals
GET    /approvals/:approvalId
POST   /approval-requests
GET    /approval-requests/:requestId
POST   /approval-requests/:requestId/approve
POST   /approval-requests/:requestId/deny
POST   /approvals/:approvalId/revoke
```

Approve request requires:

• artifact SHA-256;
• action;
• scope;
• expected role;
• comments/checklist where required;
• current auth assurance;
• client confirmation of displayed diff;
• idempotency key.

Backend re-resolves role, scope, hash, expiry, separation of duties, and capability. The frontend never supplies authority as truth.

13.12 Outreach, offer, buyer, and closing endpoints

```text
GET    /outreach-queue
GET    /outreach-plans/:planId
PATCH  /outreach-plans/:planId/draft-zone
POST   /outreach-plans/:planId/approval-requests
POST   /outreach-plans/:planId/human-send
POST   /entities/:entityId/opt-out

GET    /offers/:offerId
POST   /deals/:dealId/offer-drafts
POST   /offers/:offerId/render
POST   /offers/:offerId/approval-requests
POST   /offers/:offerId/human-delivery

GET    /buyers
POST   /buyers
GET    /buyers/:buyerId
POST   /buyers/:buyerId/buy-boxes
POST   /buyers/:buyerId/proof-metadata
GET    /buyer-liquidity
GET    /deals/:dealId/buyer-matches
POST   /deals/:dealId/buyer-selection-requests

GET    /deals/:dealId/deadlines
GET    /deals/:dealId/diligence-items
PATCH  /diligence-items/:itemId
GET    /deals/:dealId/settlement-reconciliation
POST   /deals/:dealId/wire-lock
POST   /deals/:dealId/wire-lock-release-requests
POST   /deals/:dealId/settlement-approval-requests
```

Endpoints requiring not-yet-implemented adapters return 503 plus capability metadata; they are not stubbed with fake success.

13.13 Trace and audit endpoints

```text
GET    /audit/events
GET    /audit/events/:auditId
GET    /audit/chain/status
POST   /audit/chain/verify
GET    /trace/:entityType/:entityId
GET    /trace/:entityType/:entityId/field
GET    /artifacts/:artifactId
GET    /objects/:objectRef/metadata
GET    /objects/:objectRef/content
```

Object content requires authorization, rights/retention checks, and signed short-lived access or streamed backend response. Raw objects are never exposed through guessable storage URLs.

13.14 API service modules

Implement API modules aligned to domain boundaries:

```text
api/app/
  main.py
  auth/
  capabilities/
  config_studio/
  markets/
  sources/
  leads/
  deals/
  underwriting/
  outreach/
  offers_contracts/
  buyers/
  transactions/
  approvals/
  audit_trace/
  connectors/
  shared/
```

Each module contains:

• router.py — HTTP only;
• schemas.py — transport types;
• service.py — use cases and authorization checks;
• queries.py — explicit read models;
• ports.py — external/canonical interfaces;
• errors.py — problem mapping;
• tests.

Do not put domain decisions in routers or React components.

────────

14. Identity, authorization, secrets, and privacy

14.1 Authentication

Production behavior:

• OIDC authorization-code flow with PKCE;
• server-managed secure session or short-lived access token with secure refresh strategy;
• MFA assurance captured from identity-provider claims;
• no local passwords;
• CSRF protection for cookie-authenticated mutations;
• secure, HTTP-only, same-site cookies;
• strict origin checking;
• session revocation on user deactivation.

Development behavior:

• optional local development identity only when APP_ENV=development;
• startup must fail if development bypass is enabled in a non-development environment;
• local identity must still resolve through a synthetic core.users row and role grant;
• banner and audit actor kind clearly mark development authentication.

14.2 Authorization resolution

For every request:

1. authenticate external subject;
2. resolve active core.users row;
3. resolve unexpired role grants;
4. derive organization, market, deal, and PII scopes;
5. set PostgreSQL transaction-local session context:
  • app.organization_id;
  • app.user_id;
  • app.role;
6. perform application-layer permission check;
7. rely on RLS as the second gate;
8. write an audit event for sensitive reads and every mutation.

A missing scope returns no rows. Do not substitute an unrestricted service connection for convenience.

14.3 Capability and permission are separate

A control appears only when all are true:

• the installation has the required adapter capability;
• the underlying policy allows the action;
• the current workflow/state allows the action;
• the user has the necessary role and scope;
• required approval/evidence exists;
• no hard stop is active.

Where capability is absent, show Not configured. Where permission is absent, omit the control or show read-only scope explanation without leaking inaccessible data. Where policy blocks, show the reason panel. Do not merge these into one generic disabled state.

14.4 Role enforcement

Use the repository’s role names verbatim. Do not invent ADMIN as a bypass role.

Implement permission constants keyed to the existing matrix, for example:

• market.read, market.request_activation, market.approve_activation;
• source.read, source.request_run, source.execute_run, source.release_quarantine, source.kill;
• underwriting.read, underwriting.request_exception, underwriting.approve;
• outreach.read, outreach.edit_draft, outreach.approve, outreach.human_send;
• offer.read, offer.approve, contract.human_sign_record;
• buyer.read, buyer.verify, buyer.select;
• closing.read, settlement.approve, wire.lock, wire.release;
• pii.read, pii.export;
• config.propose, config.review, config.promote;
• audit.read.

Map each permission to the existing role matrix and document the mapping in code comments and generated access documentation.

14.5 Separation of duties

Enforce at both UI and API for at least:

• principal vs compliance market activation;
• source enablement vs risk acceptance;
• offer approval vs contract signature where the matrix requires separation;
• buyer verification vs buyer selection;
• settlement preparation vs approval/wire release;
• policy/config change vs approval.

A solo installation does not silently self-approve. The UX explains the second-identity or documented compensating-control requirement and leaves the action pending.

14.6 SecretStore contract

```python
class SecretStore(Protocol):
    def status(self, secret_ref: SecretRef) -> SecretMetadata: ...
    def put(self, secret_ref: SecretRef, secret_value: SecretStr, actor: Actor) -> SecretMetadata: ...
    def resolve_for_connector(self, secret_ref: SecretRef, connector: str) -> SecretHandle: ...
    def revoke(self, secret_ref: SecretRef, actor: Actor) -> None: ...
```

Rules:

• resolve_for_connector returns an in-process handle or value only to the connector call path, never to a model or API response;
• secret values are never logged, hashed into public events, serialized into exceptions, or stored in artifact payloads;
• replacements create metadata/audit history without retaining old values unless the external secret manager versions them securely;
• connection tests sanitize provider responses;
• revocation immediately changes capability state.

14.7 Supported secret-store modes

Environment mode — default and safest simple mode

• Reads names from environment.
• UI can test and show configured metadata.
• UI cannot replace the value; it displays exact variable names and restart requirement.
• Recommended for simple deployments and CI.

Encrypted local-file mode — optional local single-node convenience

• Explicitly enabled.
• File under local_data/secrets.enc, already outside Git.
• Master key supplied only through LOCAL_SECRET_ENCRYPTION_KEY environment variable.
• Authenticated encryption using a maintained cryptographic library; no custom crypto.
• Restrictive file permissions checked at startup.
• Refuse startup/write when key is absent, malformed, or file permissions are unsafe.
• Suitable only for single-node local/self-hosted use; UI labels this limitation.

External manager mode — production adapter

• Generic interface for a cloud or dedicated secret manager.
• Store only secret references in application configuration.
• Do not require one vendor in the base repository.

14.8 Connection credential UX

For Apify and model providers:

1. user selects connection type;
2. UI explains required scopes and where the secret will be stored;
3. secret field is one-time, masked, paste-enabled, and never prefilled;
4. browser sends it once to the backend;
5. backend stores through SecretStore;
6. backend performs a minimal non-business-data connection test;
7. response returns only status, provider identity where safe, scopes/capabilities, and timestamp;
8. user can replace or revoke;
9. no reveal control exists after save.

14.9 Model-provider configuration

Support these adapter profiles without embedding a preferred strategy or model:

1. External model gateway
  • MODEL_GATEWAY_URL and MODEL_GATEWAY_KEY;
  • preferred production abstraction because the repo already expects it.
2. OpenAI adapter
  • key, optional organization/project metadata, chosen model identifier.
3. Anthropic adapter
  • key and chosen model identifier.
4. OpenAI-compatible adapter
  • explicit base URL, key, model identifier;
  • SSRF-safe allowlist/validation;
  • no arbitrary tool permissions.
5. No-model mode
  • deterministic/read-only functions remain available;
  • cognitive stages show MODEL_NOT_CONFIGURED rather than failing the entire app.

Do not hard-code “best” models. The setup screen fetches or accepts provider model identifiers through the adapter and stores a versioned model profile. A model change requires regression evidence before production activation.

14.10 Model profile structure

```json
{
  "profile_id": "profile_default",
  "provider": "external_gateway",
  "connection_ref": "model_gateway_primary",
  "model_id": "provider/model-name",
  "response_mode": "JSON_SCHEMA",
  "temperature": 0,
  "max_output_tokens": 0,
  "timeout_seconds": 0,
  "stage_overrides": {},
  "enabled": false,
  "evaluation_status": "NOT_EVALUATED",
  "version": "1.0"
}
```

The exact token/timeout values are operator-configured within safe system ceilings; zero in the public example means unset, not unlimited. Stage overrides are optional and may narrow behavior but never widen stage tools or permissions.

14.11 Model call safety

• Build context only through the existing layered context loader.
• Load the global system contract before stage context.
• Load only Layer 3 files and Layer 4 artifacts named by the stage.
• Wrap untrusted content using the existing wrapper.
• Use schema-constrained output.
• Validate reason codes, provenance, artifact schema, policy versions, and tool calls after output.
• Do not expose secrets, raw credentials, wire details, unrelated PII, or broader repository content.
• A model can never call the application API as an unrestricted user.
• Tool capabilities derive from tool_allowlist.yaml and are enforced server-side.
• Log model metadata and cost, not raw sensitive prompts by default.

14.12 PII handling

• wos_app does not read pii schema.
• PII reads use a narrowly scoped connection/role after explicit permission resolution.
• Mask contact endpoints unless the action requires the exact value.
• Sensitive reads produce an audit event with PII classes, not the value.
• Search indexes must not contain raw contact endpoints or document bodies.
• PII never enters browser URLs, analytics, error telemetry, client-side caches, or static HTML.
• Disable persistent client cache for PII routes.
• Use Cache-Control: no-store on PII, approvals, documents, and sensitive traces.
• Exports require explicit roles and dual controls from the matrix; no broad CSV export button.

14.13 Object access

• Store only private object references in canonical records.
• Verify object hash before presenting content as the referenced artifact.
• Enforce source rights, role, market/deal scope, retention, and document class before read.
• Use backend streaming or short-lived signed URLs bound to object, user, and purpose.
• Set download names safely; never trust source filename.
• Render untrusted PDFs/images in a sandboxed viewer.
• Do not execute embedded scripts or external resources.

14.14 Web security baseline

Implement:

• CSP with no unsafe inline script except framework-required nonces;
• HSTS in production;
• frame protection / frame-ancestors;
• MIME sniffing protection;
• referrer policy;
• permissions policy;
• sanitized Markdown and HTML;
• SSRF protection for custom endpoints and object fetches;
• request-size limits;
• upload-type/size validation;
• malware scanning adapter boundary for uploaded documents;
• rate limits by user, organization, endpoint, and connector;
• audit-safe request IDs;
• dependency lockfiles and automated vulnerability scanning;
• no source maps or debug routes exposed unintentionally in production.

────────

15. Canonical data access, configuration storage, and event flow

15.1 PostgreSQL access policy

Use PostgreSQL 15+ with PostGIS, matching data_model/schema.sql. The application does not generate, own, or auto-migrate the canonical domain schema through an ORM.

Implementation rules:

• apply data_model/schema.sql, data_model/rls_policies.sql, and the repository’s retention scripts in their documented order during local bootstrap;
• verify checksums before and after bootstrap;
• use a migration ledger for application-owned infrastructure only, never reinterpret existing columns;
• access canonical tables through explicit SQL or SQLAlchemy Core;
• do not create ORM cascade behavior that conflicts with database constraints;
• use one transaction per request/use case;
• set transaction-local RLS session settings before any domain query;
• separate normal, PII, audit-writer, read-only, and retention connection pools;
• keep connection credentials server-side;
• never use a superuser in application runtime;
• startup readiness must fail if RLS/required roles/constraints are missing.

15.2 Application-owned state

Avoid new persistent state whenever it can be derived. The following are permitted outside canonical domain records:

• non-sensitive UI preferences such as theme, density, saved table layout;
• ephemeral configuration drafts;
• connector metadata and secret references;
• capability health snapshots;
• local demo fixture state;
• generated OpenAPI artifacts and build metadata.

They must never contain a competing market status, deal state, approval, calculation, source fact, buyer verification, eligibility decision, or audit record.

15.3 DraftStore contract

Configuration drafts are Layer 4 working artifacts, not active policy.

```python
class DraftStore(Protocol):
    def create(self, manifest: DraftManifest) -> Draft: ...
    def get(self, draft_id: str) -> Draft: ...
    def update(self, draft_id: str, patch: DraftPatch, if_match: str) -> Draft: ...
    def list_versions(self, draft_id: str) -> list[DraftRevision]: ...
    def submit(self, draft_id: str, validation: ValidationEvidence) -> ReviewRequest: ...
    def archive(self, draft_id: str, actor: Actor) -> None: ...
```

Default local implementation:

```text
local_data/config_drafts/<draft-id>/
  manifest.json
  revisions/<revision-id>/
    values.yaml
    canonical.json
    validation.json
    doctor.json
    diff.json
    content.sha256
```

Rules:

• path is ignored by Git;
• atomic write + fsync + rename;
• every revision immutable;
• no secrets or PII;
• base canonical path/hash recorded;
• validation evidence records tool/engine/config versions;
• drafts survive browser refresh;
• archived drafts remain traceable until retention removes them;
• promotion copies validated content to the canonical file only after permission and approval;
• promotion checks that the base hash has not changed.

15.4 Canonical configuration promotion

Promotion sequence:

1. lock the target canonical config key;
2. re-read current file;
3. compare current hash with draft base hash;
4. validate draft against authoritative schema;
5. run config-specific semantic validators;
6. run python -m engine.cli doctor;
7. run required existing tests for affected policy;
8. verify review/approval and role;
9. create timestamped backup in local application working storage;
10. write a temporary file in the same directory;
11. fsync and atomically rename;
12. clear engine config cache in the API process;
13. re-read, re-hash, and re-run validation;
14. emit configuration-change audit/evidence;
15. mark dependent activations/approvals as stale through the existing workflow or surface a required reactivation state;
16. never auto-push.

If any post-write check fails, restore the exact prior bytes and emit an incident. Do not leave a partially promoted file.

15.5 Read-model design

Create purpose-built immutable response models for each screen. A read model is a query composition, not a table and not a cached truth.

Examples:

• SystemOverviewReadModel;
• MarketReadinessReadModel;
• SourceSummaryReadModel;
• SourceRunLifecycleReadModel;
• LeadInboxRowReadModel;
• DealDossierHeaderReadModel;
• CompCandidateReadModel;
• OutreachReviewReadModel;
• OfferEnvelopeReadModel;
• BuyerVerificationReadModel;
• TransactionRiskReadModel;
• SemanticTraceNodeReadModel.

Every material field should carry or link to:

```text
value
display_unit
fact_status
confidence
freshness
source_count
conflict_state
provenance_ref
policy_versions
calculation_or_model_version
reason_codes
access_state
```

Do not make users open trace for every normal read, but ensure trace is one interaction away.

15.6 Query implementation rules

• Select named columns; avoid SELECT *.
• Always include organization/market/deal scope even when RLS also enforces it.
• Prevent N+1 queries through joins/batched loaders.
• Use keyset pagination for large operational tables.
• Stable default ordering must include a unique tiebreaker.
• Return facet counts from the same scoped/filter basis as the rows.
• Denominators accompany every rate.
• Read timestamps and data age accompany snapshots.
• Do not denormalize source assertions into one unexplained value.
• Do not join PII into broad lead/list queries.
• Trace queries are recursive/batched server-side; do not make the browser discover lineage one request at a time.

15.7 Configuration parsing and UI metadata

Build a ConfigCatalog that explicitly registers user-editable canonical files:

```text
config_key
canonical_path
schema_path or semantic validator
version_path
status_path
owner_role
approval_class
activation_dependency
UI section metadata
help-source path
sensitivity level
```

Do not recursively expose every YAML file. Registration is an allowlist. A newly added config file is read-only until explicitly classified.

Where a JSON Schema exists, derive types, required fields, enum values, array/object structure, numeric constraints, and defaults from it. Where only YAML/Markdown exists, add a small noncanonical UI metadata descriptor under packages/config-ui-metadata/ that references the canonical path; never duplicate canonical values.

15.8 Event flow

The UI consumes immutable events as facts about what occurred.

• Poll or stream events from the workflow/audit adapter.
• Resume streams with a cursor/event ID.
• Handle at-least-once delivery by event ID.
• Order only within the declared correlation ID.
• Do not derive cross-correlation ordering from arrival time.
• Display external actions only when the corresponding immutable event exists.
• Display StageBlocked, SourceRunDenied, ApprovalExpired, and other stops as complete outcomes.
• Never synthesize a successful event based on a button response.

15.9 Live operation state

Every long-running operation has:

```text
operation_id
kind
correlation_id
stage
status
started_at
last_event_at
current_step
attempt
provider_reference
idempotency_state
retry_classification
reason_codes
progress_kind: DETERMINATE | STEP_BASED | INDETERMINATE
progress_value only when determinate
next_expected_event
```

The frontend reconnects safely and obtains the current state before resuming a stream. Closing the browser never cancels or duplicates an operation.

15.10 Search

Initial search uses PostgreSQL full-text/trigram capabilities and structured filters. Search across:

• canonical property address/APN;
• deal ID;
• buyer legal name and IDs within permitted scope;
• source/Actor/task/run IDs;
• artifact IDs/hashes;
• reason codes;
• audit actor/resource/correlation IDs.

Do not index:

• raw secret values;
• raw contact endpoints;
• document bodies by default;
• protected characteristics or proxies;
• unrestricted raw source datasets.

Search results preserve authorization and show entity type, matched field class, context, and trace link.

────────

16. Reliability, performance, accessibility, and observability

16.1 Reliability principles

• The browser is disposable; durable truth remains server-side.
• A network timeout is not proof of failure for an external action.
• Every retryable mutation is idempotent.
• Policy, authorization, schema, cost-cap, and human-decision failures never auto-retry.
• External-action result uncertainty becomes NEEDS_RECONCILIATION, not FAILED.
• Local reference mode cannot create production external effects.
• Holds preserve position.
• Opt-out preempts queued contact.
• Market/config hashes are rechecked at every relevant action.
• All destructive or consequential actions provide a preview and exact effect, then revalidate server-side.

16.2 Frontend performance budgets

Target budgets for production builds:

• no non-map route should require a map library in its initial JavaScript;
• lazy-load document viewers, maps, diff editors, and charting;
• route-level client JavaScript budget: 250 KB compressed for the base operational shell, with exceptions documented per heavy workbench;
• initial table page: maximum 50 rows unless the user changes the page size;
• table filtering/sorting interaction after data load: under 100 ms on a typical current laptop;
• avoid rendering more than 200 DOM rows without virtualization;
• image thumbnails use responsive sizing and lazy loading;
• route transitions preserve filters and cached non-sensitive read data;
• PII and approval data are never persisted in offline/client caches.

Measure budgets in CI. A documented exception names the route, added bytes, justification, and removal plan.

16.3 Web experience targets

For non-map operational routes under a representative production deployment:

• LCP at or below 2.5 seconds at the 75th percentile;
• INP at or below 200 ms at the 75th percentile;
• CLS at or below 0.1;
• no layout shift when status/reason data loads;
• route skeletons match final geometry;
• error and empty states render without waiting for nonessential widgets.

These are quality gates, not marketing claims. Record actual test environment and results.

16.4 API performance targets

With a representative local dataset and no external provider wait:

• health/capability endpoints P95 under 200 ms;
• paginated list/read-model endpoints P95 under 500 ms;
• dossier header P95 under 500 ms;
• semantic trace first level P95 under 750 ms;
• full large trace may stream/paginate;
• config validation and doctor may be asynchronous with exact step state;
• provider-dependent endpoints report provider latency separately.

Add query-plan tests for lead inbox, source runs, approvals, deadlines, and audit explorer. Do not hide slow queries with an indefinite spinner.

16.5 Cache policy

Permitted caching:

• static public assets;
• UI metadata keyed by Git commit/config hash;
• reason-code descriptions keyed by taxonomy version;
• non-sensitive list/read results for a short duration keyed by user scope and query;
• provider model catalog metadata with explicit freshness.

Never cache across organization or permission scope. Use no-store for:

• PII;
• approvals;
• secrets/connections;
• source raw objects;
• contracts/title documents;
• outreach drafts;
• settlement;
• audit payloads with sensitive classes.

Invalidate derived read cache on canonical events, not only by time.

16.6 Accessibility standard

Meet WCAG 2.2 AA across all core workflows.

Required behavior:

• complete keyboard navigation;
• visible focus;
• logical heading and landmark hierarchy;
• correctly labeled controls and validation;
• status conveyed through text/icon, never color alone;
• focus moved to error summary on failed form submit;
• modal focus trap and return;
• tables have accessible names, headers, and row-action labels;
• charts have equivalent tables/text summaries;
• maps have equivalent candidate list and filters;
• live-operation updates use restrained ARIA live regions;
• no flashing, excessive animation, or auto-moving content;
• reduced-motion support;
• minimum touch target sizing;
• zoom to 200% without loss of function;
• date/time includes timezone context;
• money and percentages use unambiguous formatting;
• source/hypothesis/untrusted distinctions are screen-reader available.

16.7 Responsive behavior

Desktop is the primary operating environment, but the app must remain usable on tablet/mobile for review and urgent controls.

• Navigation collapses to a drawer.
• Dense tables switch to prioritized cards or horizontal scroll with frozen identity column.
• Workbenches may use stacked panes.
• Map is secondary to list on small screens.
• Approval, opt-out, source kill, and wire lock remain reachable.
• Do not permit complex contract/config editing on screens too narrow to show required context; provide read/review and explain desktop requirement rather than a broken editor.

16.8 Error handling

Every error belongs to one class:

• validation;
• permission;
• policy/block;
• stale/hash conflict;
• capability unavailable;
• provider transient;
• provider unknown outcome;
• internal defect;
• audit/security incident.

The user receives a precise action or clear stop. Internal defects expose request ID and support path, not technical internals.

Global error boundaries must not erase a user’s unsaved draft; recover from the last draft revision.

16.9 Observability

Instrument browser, API, database, connector, and workflow adapter with OpenTelemetry-compatible traces.

Required correlation fields:

• request ID;
• trace/span IDs;
• organization ID;
• user ID or safe actor ID;
• role;
• market ID;
• deal ID;
• stage;
• operation/correlation ID;
• artifact hash;
• provider/run ID where permitted;
• outcome/reason codes;
• runtime mode;
• app/API/engine/config versions.

Never include raw secrets, raw contact endpoints, full prompts, full documents, or wire data.

16.10 Operational metrics

Application metrics:

• endpoint latency/error by route and outcome;
• DB pool saturation and slow queries;
• SSE reconnects;
• capability health;
• secret/connection test failures;
• workflow adapter availability;
• source-run lifecycle duration;
• quarantine and unknown outcomes;
• approval wait/expiry;
• model call latency/cost/abstention;
• audit append and chain-verification failures;
• frontend Web Vitals and JS errors;
• accessibility regression count.

Business/operational metrics remain the repository-defined metrics. The UI must not replace the north-star metric with page views, records scraped, or messages sent.

16.11 Health endpoints

• /health/live: process alive; no dependency checks.
• /health/ready: required dependencies for configured runtime mode, schema/RLS verification, and secret-store readiness.
• /health/dependencies: authorized detailed dependency states.
• /health/version: build and Git metadata.

Production readiness fails when a dependency marked required for production is absent. Demo/local modes may be ready with a reduced capability set and visible label.

16.12 Backups and recovery

Local compose documentation must include:

• PostgreSQL backup and restore;
• object-store versioning/backup;
• configuration repository backup;
• encrypted secret-store backup limitations;
• draft-store backup;
• restore verification;
• audit-chain verification after restore.

Do not mark production-ready without a demonstrated restore test. A backup file existing is not recovery evidence.

────────

17. Test and verification strategy

The implementation agent must add tests without weakening existing coverage. The final application is accepted only when all relevant layers pass together.

17.1 Mandatory existing verification

Run from repository root:

```bash
python -m engine.cli doctor
python -m pytest tests/ -q
```

These remain mandatory at baseline, after any adapter integration, after config-promotion work, and before release.

17.2 Application API tests

Use pytest with isolated PostgreSQL/object/secret/workflow test adapters.

Coverage categories:

• authentication claim resolution;
• role/scope permission matrix;
• RLS session settings and fail-closed behavior;
• PII pool separation;
• capability resolution;
• config read/draft/revision/diff/validation/promotion/rollback;
• engine adapter parity with direct engine calls;
• reason-code passthrough;
• approval hash and expiry;
• separation of duties;
• idempotency and unknown outcomes;
• source-run intent restrictions;
• whole-batch quarantine;
• stage/state validation;
• opt-out precedence;
• secret non-return/non-log behavior;
• object rights/hash/retention checks;
• trace completeness;
• audit append-only integration;
• standardized errors;
• OpenAPI schema.

17.3 Database/RLS tests

For each application role and scope, test both allow and deny cases.

Minimum cases:

• no session settings sees nothing;
• user from another organization sees nothing;
• market-scoped grant cannot read another market;
• deal-scoped grant expires;
• normal app pool cannot query pii;
• PII reader is audited;
• audit cannot update/delete;
• suppression cannot delete;
• model/service identity cannot satisfy a human approval;
• an application bug cannot perform an illegal deal transition;
• DO_NOT_CONTACT cannot exit normally;
• market activation requires distinct users;
• a dry cell cannot source;
• a screening repair estimate cannot back an offer;
• a locked closing cannot fund.

17.4 Engine-adapter contract tests

For each exposed deterministic operation:

1. execute the existing Python function/CLI against a fixture;
2. execute through the application API;
3. assert semantically identical status, reason codes, values, versions, and artifact hash;
4. validate against the declared schema;
5. assert no frontend/backend default changed the input.

The API may add presentation metadata but cannot change the decision.

17.5 Frontend unit/component tests

Test behaviors, not large brittle snapshots.

Required components:

• StatusBadge enumerations;
• ReasonPanel resolution rendering;
• ProvenanceLink access/redaction states;
• fact/hypothesis/unknown rendering;
• untrusted content container;
• hash display/copy;
• approval diff/confirmation;
• immutable disclosure blocks;
• source conflict matrix;
• comp exception behavior;
• capability gate;
• role gate;
• live-operation lifecycle;
• secret one-time form;
• opt-out control;
• wire-lock control;
• data table filter serialization;
• form error summary;
• stale ETag conflict UI.

17.6 End-to-end tests

Use Playwright against seeded synthetic data. Keep every fixture within the repository’s synthetic-data discipline.

Required scenarios:

1. Fresh clone, no credentials: setup opens; operations are unavailable with exact reasons.
2. Add an Apify credential through an allowed secret mode; connection tests; secret never returns to browser afterward.
3. Configure no model: deterministic features work; cognitive stages clearly show MODEL_NOT_CONFIGURED.
4. Create a blank market draft; required fields block validation.
5. Complete a draft; schema and doctor pass; diff and hash are visible.
6. Attempt activation with one identity: blocked by separation of duties.
7. Expire a policy constituent: market becomes/surfaces suspended and source run is unavailable.
8. Select unresolved Actor: no execute action; reason and resolution shown.
9. Start a synthetic approved source run; reconnect browser; exactly one operation exists.
10. Trigger schema drift: whole batch quarantines; diff and immutable snapshot metadata remain visible.
11. Two sources disagree: Lead Inbox and dossier preserve both assertions and conflict state.
12. Hypothesis signal: visually and semantically distinct from fact; cannot become a deterministic input.
13. Hard gate failure: score absent, not zero; no override control.
14. Comp set below final threshold: final offer blocked; reason visible.
15. Request a permissible comp exception: exact scope/hash/approver required; changed input expires it.
16. Eligibility expires while outreach item is open: send control disappears and item returns to Stage 07.
17. Global opt-out: queued synthetic sends cancel and entity becomes absorbing DO_NOT_CONTACT.
18. Edit outreach draft: hash changes and prior approval invalidates.
19. Modify protected disclosure text through DOM/API attempt: server rejects.
20. Offer above maximum: field/API rejects, not warns.
21. Stale POF: buyer no longer counts toward liquidity.
22. Buyer offer with highest price but low expected close: recommendation ranks by expected close; raw price remains visible.
23. Wire lock engaged: funding/settlement action unavailable; no wire details present in DOM/API logs.
24. Trace a displayed ARV to comp artifact, policies, source records, raw hashes, and approval.
25. Tamper with audit test chain: gap appears and incident state is shown.
26. Cross-organization URL guessing: 404/no leakage.
27. Keyboard-only completion of setup, config validation, lead review, approval review, and opt-out.
28. Mobile review of an urgent deadline and wire-lock state.

17.7 Security tests

Automate:

• secret patterns absent from generated frontend bundles;
• secret values absent from API logs, audit payloads, exceptions, and telemetry;
• CSRF rejection;
• origin enforcement;
• authorization on every mutation;
• object-reference enumeration;
• signed URL expiry/scope;
• SSRF rejection for custom model endpoints;
• malicious Markdown/HTML sanitization;
• malicious filenames/content disposition;
• prompt-injection fixture rendering as untrusted data;
• upload size/type rejection;
• rate limit behavior;
• session expiration/revocation;
• local-dev auth refusal in production;
• CSP and security-header verification;
• dependency vulnerability scan;
• no PII in analytics/cache/search.

17.8 Accessibility tests

• axe checks on every principal route and dialog;
• keyboard E2E for each critical action;
• screen-reader labels for status/reason/provenance;
• focus behavior on validation and route transitions;
• no color-only information;
• contrast checks for status palette;
• 200% zoom checks;
• reduced-motion checks;
• accessible alternatives for maps/charts.

Automated tests do not replace a manual keyboard and screen-reader pass before release.

17.9 Visual regression

Use a focused visual suite for:

• navigation shell;
• setup;
• market readiness;
• source-run lifecycle;
• Lead Inbox;
• dossier header/stage rail;
• Comp Workbench;
• outreach review;
• offer diff;
• buyer liquidity;
• transaction risk header;
• semantic trace;
• blocked/quarantined/needs-human states;
• narrow/mobile layouts.

Mask timestamps and synthetic IDs. Do not approve a regression by globally updating snapshots without inspection.

17.10 Performance tests

• bundle analysis budget;
• Lighthouse/Web Vitals in a controlled profile;
• API load tests for main list/read routes;
• database query-plan assertions;
• 10k lead/source-run/audit-row synthetic datasets;
• long semantic trace;
• reconnecting live event stream;
• concurrent config draft ETag conflict;
• slow/unavailable provider behavior;
• no browser main-thread lock during large tables/diffs.

17.11 Test evidence artifact

Every implementation phase writes a machine-readable evidence file under:

```text
local_data/ui_build_evidence/<phase-id>/evidence.json
```

Structure:

```json
{
  "phase": "...",
  "baseline_commit": "...",
  "finished_commit": "...",
  "commands": [],
  "results": [],
  "tests_added": [],
  "failures_remaining": [],
  "screenshots": [],
  "decisions": [],
  "known_unavailable_capabilities": [],
  "completed_at": "..."
}
```

This is implementation evidence, not canonical operational data. It remains local unless intentionally attached to a pull request.

────────

18. Sequential single-agent implementation plan

18.1 Execution protocol for every phase

The implementation agent performs phases in order. Do not parallelize phases through independent agents.

At the start of each phase:

1. Confirm repository/branch/commit and working-tree state.
2. Read CLAUDE.md, root CONTEXT.md, app/README.md, app/SURFACES.md, and only the phase packet listed below.
3. Read docs/ui/IMPLEMENTATION_STATUS.md and docs/ui/IMPLEMENTATION_DECISIONS.md after they exist.
4. State the exact phase objective and protected boundaries in the local implementation log.
5. Inspect current code before creating a competing abstraction.
6. Implement the smallest complete vertical slice for the phase.
7. Run phase tests plus mandatory regression commands.
8. Record evidence and unresolved capabilities.
9. Update status/decisions.
10. Commit one coherent phase or a small series of logically complete commits.

A phase does not pass because pages render. It passes only when data, authorization, failure behavior, tests, and evidence satisfy its exit gate.

18.2 Commit discipline

Suggested commit prefixes:

```text
chore(ui-bootstrap): ...
feat(platform): ...
feat(setup): ...
feat(config-studio): ...
feat(market-console): ...
feat(source-ops): ...
feat(leads): ...
feat(dossier): ...
feat(comp-workbench): ...
feat(audit-trace): ...
feat(workflow-adapter): ...
feat(outreach): ...
feat(offer-contract): ...
feat(buyers): ...
feat(transaction): ...
test(...): ...
docs(ui): ...
fix(...): ...
```

Do not combine unrelated business-rule changes with UI work. No generated lockfile or client should be omitted from its corresponding commit.

────────

Phase 0 — Baseline, protected-boundary inventory, and implementation ledger

Context packet

• CLAUDE.md
• CONTEXT.md
• WORKSPACE_MANIFEST.json
• README.md
• docs/ARCHITECTURE.md
• docs/ROLLOUT.md
• docs/ACCEPTANCE.md
• docs/FAILURE_MODES.md
• app/README.md
• app/SURFACES.md
• tests/README.md
• .env.example
• .gitignore

Objective

Establish a verified baseline and a visible contract that prevents accidental workflow/business-rule drift.

Tasks

1. Record current commit, branch, repository visibility, and dirty files.
2. Run the existing doctor and test suite without application changes.
3. Inventory the current app/ folder and confirm that no frontend source exists.
4. Create:
  • docs/ui/ARCHITECTURE.md;
  • docs/ui/IMPLEMENTATION_DECISIONS.md;
  • docs/ui/IMPLEMENTATION_STATUS.md;
  • docs/ui/PROTECTED_BOUNDARIES.md;
  • docs/ui/TRACEABILITY_MATRIX.md.
5. In PROTECTED_BOUNDARIES.md, enumerate files/directories that cannot be changed and allowed additive areas.
6. Generate baseline SHA-256 values for protected files and store them in local phase evidence, not as a new source of truth.
7. Create a route/surface/stage/config/DB/test traceability matrix based on this plan.
8. Record known missing capabilities:
  • no frontend;
  • no application HTTP API;
  • no implemented durable workflow runtime;
  • no implemented model gateway;
  • no selected production identity/secret/object providers;
  • no open-source license file/CI configuration observed.
9. Do not “fix” unrelated baseline test failures. Classify and stop if the baseline is red.

Verification

```bash
python -m engine.cli doctor
python -m pytest tests/ -q
```

Exit gate

• Existing suite is green or a pre-existing failure is documented and the build is halted.
• Protected boundaries and missing capabilities are explicit.
• No business/config value changed.
• Phase evidence records the baseline commit and commands.

────────

Phase 1 — Application workspace, design primitives, and typed contract shell

Context packet

• Phase 0 docs/evidence
• docs/ARCHITECTURE.md
• app/README.md
• app/SURFACES.md
• shared/taxonomies/statuses.md
• shared/taxonomies/reason_codes.md
• shared/CANONICAL_SOURCES.md

Objective

Create the additive workspace and prove the web/API/client build loop without exposing operational mutations.

Tasks

1. Create the repository layout in Section 4.2.
2. Initialize the pnpm workspace and lockfile.
3. Initialize the FastAPI service with a locked Python environment under its own pyproject.toml/lockfile.
4. Add root commands:

```text
pnpm dev
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm test:e2e
make api-test
make verify
```

5. Implement API:
  • /health/live;
  • /health/ready with no false production readiness;
  • /api/v1/system/versions;
  • /api/v1/system/capabilities returning all unavailable initially;
  • standard response/problem envelopes;
  • request IDs.
6. Generate the TypeScript API client from OpenAPI.
7. Build the application shell:
  • side navigation;
  • context bar;
  • breadcrumbs;
  • command/search affordance placeholder;
  • responsive shell;
  • error/not-found/loading boundaries.
8. Implement design tokens and shared primitives from Sections 8–9.
9. Create route placeholders for every route in Section 7, but label unavailable screens accurately and do not add fake data outside demo mode.
10. Add Storybook only if it does not become a second build system burden; otherwise use a component showcase route available in development only.
11. Add lint/type/test/build CI-ready scripts.

Required component slice

Prove these components with tests:

• StatusBadge;
• ReasonPanel;
• CapabilityGate;
• ProvenanceLink;
• UntrustedContent;
• HashDisplay;
• EmptyState;
• OperationStepper.

Verification

```bash
pnpm install --frozen-lockfile
pnpm lint
pnpm typecheck
pnpm test
pnpm build
cd services/application_api && uv run pytest -q
python -m engine.cli doctor
python -m pytest tests/ -q
```

Exit gate

• Web, API, and generated client build reproducibly.
• UI shows real unavailable capability states.
• No operational API mutation exists.
• Shared components pass accessibility unit checks.
• Existing tests remain green.

────────

Phase 2 — Local infrastructure, identity, RLS, capabilities, audit, and secrets

Context packet

• data_model/README.md
• data_model/schema.sql
• data_model/rls_policies.sql
• data_model/retention.sql
• data_model/notes.md
• _config/security/access_control.md
• _config/approval_matrix.md
• shared/taxonomies/roles_and_permissions.md
• orchestration/approvals.md
• orchestration/event_catalog.md
• .env.example

Objective

Build the secure application substrate before exposing canonical records or connector credentials.

Tasks

1. Add local Docker Compose services:
  • PostgreSQL 15+ with PostGIS;
  • S3-compatible private object storage;
  • application API;
  • web app;
  • optional local OIDC service only if it remains simple and clearly development-only.
2. Add idempotent bootstrap scripts that apply the existing SQL files and verify required constraints/RLS.
3. Implement connection pools:
  • wos_app;
  • wos_pii;
  • wos_audit_writer;
  • wos_readonly where needed.
4. Implement request identity resolution, local-development identity guard, role grants, market/deal scopes, and transaction-local session settings.
5. Implement AuthorizationService from the existing role matrix.
6. Implement CapabilityService with explicit adapter/runtime/permission/policy dimensions.
7. Implement append-only AuditService and sanitized structured logging.
8. Implement EnvironmentSecretStore and optional EncryptedFileSecretStore exactly as Section 14 specifies.
9. Implement object-store metadata/private read/write adapters with hash verification.
10. Add security headers, CSRF/origin behavior, rate-limit foundation, and sensitive-response cache headers.
11. Build /settings/security, /settings/access, /settings/system, and connection metadata shell.
12. Add a development-only seed script with synthetic organization/users/role grants; never seed real strategy or production approval.

Verification

• Run all RLS cases in Section 17.3.
• Verify a request without session settings returns no canonical rows.
• Verify normal pool cannot access PII.
• Verify secrets never appear in API response/log/test trace.
• Verify production startup refuses local auth/encrypted local secrets where disallowed.
• Verify audit update/delete attempts fail.

```bash
make local-reset
make local-bootstrap
make api-test
pnpm test
pnpm test:e2e -- --grep "platform|auth|secret|RLS"
python -m engine.cli doctor
python -m pytest tests/ -q
```

Exit gate

• Security and scope are enforced server-side and by RLS.
• Secret storage is one-way from UI perspective.
• Capability states are truthful.
• No operational surface can bypass authorization through direct API calls.

────────

Phase 3 — Setup wizard and connector/model configuration

Context packet

• .env.example
• integrations/apify/README.md
• integrations/apify/client.py
• _config/apify/actors.yaml
• _config/apify/runtime_policy.yaml
• _config/data_sources/registry.yaml
• shared/prompts/agent_system_contract.md
• orchestration/tool_allowlist.yaml
• shared/runbooks/model_regression.md
• setup and secret architecture docs from prior phases

Objective

Let a new open-source operator connect required infrastructure safely and understand exactly what remains unavailable.

Tasks

1. Implement the setup checklist and persistent completion state derived from live capabilities, not a browser checklist flag.
2. Build wizard steps from Section 10:
  • runtime mode;
  • database/object store;
  • identity;
  • Apify;
  • model provider/gateway;
  • workspace validation;
  • next steps.
3. Implement Apify credential metadata/test through the server-side reference client using authorization header, never query tokens.
4. Connection test must not start an Actor.
5. Implement model adapters:
  • external gateway;
  • OpenAI;
  • Anthropic;
  • reviewed OpenAI-compatible endpoint.
6. Validate custom endpoints against SSRF policy.
7. Implement model-profile draft and a minimal schema-output probe using synthetic content only.
8. Do not invoke repository stage prompts yet.
9. Build /settings/connections and /settings/models with status/replace/revoke/test behavior.
10. Show No-model mode clearly.
11. Add doctor execution as a tracked asynchronous local operation with real logs/results sanitized for the UI.
12. Generate an installation summary without secret values.

Verification

• Fresh install/no connections.
• Environment-secret read-only mode.
• Encrypted local-file mode with and without key.
• Replace and revoke.
• Invalid Apify key.
• Valid key connection test with no run.
• Model provider invalid/valid/synthetic schema probe.
• Custom endpoint SSRF tests.
• No credential in browser storage, bundle, URL, logs, audit payload, or screenshots.

Exit gate

A nontechnical user can determine exactly which connections are required, configure permitted secret modes, test them, and see reduced capabilities without any source run or model stage being executed.

────────

Phase 4 — Configuration Studio, market proposal, and Market Console

Context packet

• _config/README.md
• _config/market/target_market.yaml
• _config/market/target_market.schema.json
• _config/market/selection_criteria.yaml
• _config/apify/actors.yaml
• _config/apify/runtime_policy.yaml
• _config/data_sources/registry.yaml
• _config/underwriting/README.md
• _config/underwriting/*.yaml only when implementing the corresponding section
• _config/scoring/*.yaml only when implementing the corresponding section
• _config/buyers/*.yaml
• _config/contracts/deal_terms.yaml
• setup/market_selection/CONTEXT.md
• stages/00_market_activation/CONTEXT.md
• engine/config.py
• engine/cli.py
• shared/schemas/market_activation.schema.json

Objective

Create a blank-first, versioned, validated configuration experience and render market readiness without directly changing activation state.

Tasks

1. Implement ConfigCatalog, DraftStore, JSON-Schema/semantic validation, canonical JSON/hash, diff, history, and atomic local promotion.
2. Register only the strategy/config files identified in Section 11.
3. Build structured form components for target market and source/underwriting/scoring/buyer/contract/pilot groups.
4. Add expert YAML preview/editor with two-way parse synchronization only for the current draft.
5. Use explicit units, money, percentages, ranges, enums, nullable/unresolved states, and source-path help.
6. Enforce weight totals and cross-file semantic checks through server validators.
7. Run doctor and relevant tests before submit/promotion.
8. Build market proposal flow from pre-stage setup outputs; do not invoke deep public research automatically unless a separate research capability is deliberately connected later.
9. Build Market Console list/detail/readiness/config/policies/credentials/templates/tests/history.
10. Implement activation-request and approval records only through ApprovalService/WorkflowPort.
11. Enforce distinct principal/compliance identities.
12. If no workflow adapter exists, activation request remains NOT_CONFIGURED; do not update core.markets.status directly.
13. Add clear dependency expiry/suspension read models.
14. Ensure public/default config values remain draft/pending and are not represented as approved strategy.

Verification

• Empty draft blocks.
• Schema errors map to fields and summary.
• Expert YAML parse failure preserves prior valid revision.
• Concurrent ETag conflict.
• Hash stability for equivalent canonical content.
• Atomic promotion and rollback injection test.
• Changed config invalidates prior review/activation hash.
• One-user activation blocked.
• Missing/unresolved applicability blocked.
• Existing engine/config tests remain identical.

Exit gate

A user can define and validate their own strategy without editing repository files manually, but cannot activate it without the exact existing human/governance path.

────────

Phase 5 — Source Operations Console and guarded Apify integration

Context packet

• stages/01_source_ingestion/CONTEXT.md
• integrations/apify/README.md
• integrations/apify/client.py
• integrations/apify/actor_adapter.py
• integration normalization modules
• _config/apify/actors.yaml
• _config/apify/runtime_policy.yaml
• _config/apify/source_risk_profiles.yaml
• _config/apify/task_templates/
• _config/apify/schema_snapshots/
• _config/data_sources/registry.yaml
• orchestration/tool_allowlist.yaml
• orchestration/idempotency.md
• source sections of orchestration/temporal_workflow_pseudocode.md
• relevant source/run schemas

Objective

Expose source governance, run lifecycle, quality, spend, and quarantine without creating an arbitrary scraper console.

Tasks

1. Implement source/Actor/task/run read models from canonical tables/config.
2. Build Source list/detail/actors/tasks/runs/quality/rights/history.
3. Build source-run-intent form restricted to approved IDs/parameters/caps.
4. Materialize Actor input server-side from approved task template and target-market configuration.
5. Use existing source/market/tool gates before any connector call.
6. Implement ApifyPort as a wrapper around the reference client; no duplicate request/token logic.
7. Distinguish:
  • discovery read;
  • bounded sample;
  • production run.
8. In local mode, permit only explicitly configured bounded tests under existing caps and operator request. Production run remains unavailable without a durable workflow adapter.
9. Implement idempotency reservation and unknown-outcome reconciliation behavior through the proper backend service.
10. Implement run lifecycle and event stream, real step states, provider references, spend, hashes, schema/quality results.
11. Implement whole-batch quarantine, schema diff, and release request.
12. Implement source kill request with role/MFA/audit.
13. Never expose arbitrary Actor, arbitrary input JSON, arbitrary URL, bypass, proxy, or cap increase controls.
14. Add cost/quality metrics with explicit denominators.

Verification

• Unresolved Actor cannot execute.
• Disabled/Tier D/expired terms/out-of-footprint/unapproved purpose block.
• Cap boundary tests.
• Duplicate intent produces one run.
• Timed-out start produces unknown/reconciliation, not automatic second run.
• Missing durable snapshot prevents complete.
• Schema drift quarantines whole batch.
• Kill action and permission tests.
• Secret redaction in provider failures.

Exit gate

The source system is understandable and safely operable within connected capabilities. No route can turn the project into a general-purpose scraping runner.

────────

Phase 6 — Lead Inbox and core Deal Dossier read experience

Context packet

• stages/02_normalize_and_resolve/CONTEXT.md
• stages/03_property_owner_enrichment/CONTEXT.md
• stages/04_signal_extraction/CONTEXT.md
• stages/05_preliminary_underwriting/CONTEXT.md
• stages/06_deal_liquidity_scoring/CONTEXT.md
• data_model/schema.sql property/deal/underwriting sections
• data_model/notes.md
• _config/signals/signal_taxonomy.yaml
• _config/signals/prohibited_features.md
• _config/scoring/deal_score_model.yaml
• _config/scoring/buyer_liquidity_model.yaml
• shared/CANONICAL_SOURCES.md
• provenance schemas/taxonomies

Objective

Make the canonical pipeline legible without flattening source conflict, uncertainty, hypotheses, or hard gates.

Tasks

1. Implement scoped, paginated Lead Inbox read models and facets.
2. Build default columns/filters/prohibited filter tests from Section 12.4.
3. Preserve per-source assertions and conflict indicators.
4. Render facts, hypotheses, estimates, and unknowns with distinct semantics.
5. Render score only when gates passed; hard-gate failures show no numeric score.
6. Add estimated human minutes and next permitted action from canonical data.
7. Build dossier shell, persistent header, and stage rail.
8. Implement initial versions of all twelve tabs with canonical reads; tabs lacking data show exact stage/capability state rather than invented placeholders.
9. Add role-scoped PII owner/contact read path only in the ownership tab.
10. Add source/listing timeline, signals, preliminary underwriting, liquidity, and eligibility summaries.
11. Add URL-persisted filters and saved non-sensitive view preferences.
12. Optimize table/query behavior against a 10k synthetic dataset.
13. Add a provenance control to every material value, initially routing to a trace placeholder that identifies the reference.

Verification

• Cross-org/market/deal isolation.
• Source disagreement remains visible.
• Hypothesis cannot be styled/read as fact.
• Missing value does not receive favorable display/default.
• Blocked lead remains visible with reason.
• Protected-feature filter names cannot be added through URL/API.
• PII absent from list payload and browser cache.
• 10k dataset performance and keyboard table usage.

Exit gate

An operator can understand what each lead/deal is, why it is ranked or blocked, what is known/unknown, and what comes next without accessing raw repository artifacts manually.

────────

Phase 7 — Comp Workbench and deterministic underwriting presentation

Context packet

• stages/05_preliminary_underwriting/CONTEXT.md
• stages/11_final_underwriting_offer_strategy/CONTEXT.md
• _config/underwriting/comp_policy.yaml
• _config/underwriting/repair_model.yaml
• _config/underwriting/offer_model.yaml
• _config/underwriting/exit_models.yaml
• _config/underwriting/transaction_costs.yaml
• _config/contracts/deal_terms.yaml
• relevant engine/underwriting/ modules
• relevant schemas and tests: underwriting, offer model, strategy alignment, properties

Objective

Expose deterministic comp, repair, exit, and offer logic transparently while keeping all arithmetic in the existing engine.

Tasks

1. Implement engine adapter methods for comp, repair, exit, offer, and deliverability operations actually present.
2. Build API parity tests against direct engine calls.
3. Build Comp Workbench map/table/subject comparison/valuation panel.
4. Render all candidate inclusion/exclusion results and reason codes.
5. Render strict/preferred/tolerance bands and renovation/corroboration counts.
6. Implement exception-request UI only for rules marked exceptionable.
7. Build repair estimate presentation with estimate kind, evidence, binding/initial eligibility, contingency requirement, component breakdown, and missing evidence.
8. Build underwriting scenario view showing:
  • conservative/base/upside;
  • offer-rule sequence;
  • rule vs buyer ceilings;
  • controlling basis;
  • buyer pressure;
  • sensitivity;
  • gate result.
9. Do not implement any formula in TypeScript beyond formatting server-returned values.
10. Make changed input/version visibly invalidate exception/approval.
11. Provide accessible non-map equivalent.

Verification

• Engine/API semantic parity.
• Final strict/renovated/corroborated thresholds.
• Screening estimate cannot support offer.
• Per-square-foot offer shows required contingency.
• Adjustment ceilings disable further adjustment and block where required.
• Rule/buyer divergence warning is faithfully rendered.
• Impossible/negative economics show stop, not misleading negative score.

Exit gate

Every displayed number is reproducible and traceable, and no workbench interaction bypasses or reimplements the deterministic engine.

────────

Phase 8 — Approval Center, Audit Explorer, and Semantic Trace

Context packet

• orchestration/approvals.md
• orchestration/event_catalog.md
• orchestration/events.yaml
• orchestration/idempotency.md
• shared/schemas/event_envelope.schema.json
• shared/schemas/approval.schema.json
• shared/taxonomies/reason_codes.md
• shared/CANONICAL_SOURCES.md
• provenance engine modules/schemas
• data_model/schema.sql approvals/stage/model/tool/artifact/audit sections
• data_model/notes.md

Objective

Complete the explainability and human-governance foundation before enabling any contact or binding action.

Tasks

1. Build Approval Center list/detail/request/approve/deny/revoke with scope/hash/diff/auth assurance/expiry.
2. Enforce role and separation of duties server-side.
3. Implement a reusable ApprovalReview component.
4. Implement Audit Explorer with scoped filters and append-only behavior.
5. Implement audit-chain verification and incident state.
6. Implement TraceService that composes field provenance, artifacts, stage runs, versions, source records, object metadata, approvals, transitions, model/tool calls, and audit events.
7. Build field-level Semantic Trace route and expandable graph/list.
8. Add trace links throughout Market, Source, Lead, Dossier, and Comp screens.
9. Apply PII/object redaction and purpose-aware access.
10. Show gaps or inaccessible nodes honestly; do not break the trace or infer hidden values.
11. Add model/tool cost and refusal visibility.
12. Ensure stops/denials are as complete as successes.

Verification

• Approval for stale/wrong hash rejected.
• Approval expiry/revocation.
• Self/separation bypass rejected.
• Audit update/delete rejected.
• Chain tamper/gap detected.
• Trace from representative ARV, eligibility, source run, score, offer, and state transition.
• Cross-scope trace does not leak hidden resources.
• Every Phase 1 surface has one-click provenance.

Phase 1 release gate

The following must all be complete before any real outreach capability is considered:

• Market Console;
• Source Operations;
• Lead Inbox;
• Deal Dossier;
• Comp Workbench;
• Approval Center;
• Audit/Semantic Trace;
• authorization/RLS/secrets/capabilities;
• existing regression suite;
• synthetic E2E and accessibility tests.

If this gate is not met, stop. Do not build around it by enabling contact early.

────────

Phase 9 — Workflow adapter integration and truthful operation controls

Context packet

• docs/ARCHITECTURE.md
• orchestration/architecture.md
• orchestration/temporal_workflow_pseudocode.md
• orchestration/events.yaml
• orchestration/tool_allowlist.yaml
• orchestration/approvals.md
• orchestration/idempotency.md
• shared/prompts/agent_system_contract.md
• stage CONTEXT.md files only for operations wired in this phase

Objective

Connect the UI/API to a durable workflow runtime when one actually exists, without moving workflow logic into the application layer.

Tasks

1. Finalize WorkflowPort and capability metadata.
2. Implement UnavailableWorkflowPort as the default production-safe behavior when no runtime is configured.
3. Implement ReferenceLocalWorkflowPort for:
  • read-only operation state;
  • deterministic validation/analysis jobs;
  • synthetic demo workflows;
  • no deal-state advancement and no external actions.
4. Implement a TemporalWorkflowPort or equivalent adapter only against an actual deployed interface. The adapter maps requests/signals/events; it does not reproduce the pseudocode.
5. Implement operation state persistence/reference, SSE event streaming, cursor resume, reconnect, and terminal reconciliation.
6. Make every operation control request capability and state from backend.
7. Add approval/hold/release/opt-out/source-abort signals through the adapter.
8. Verify event IDs, correlation, at-least-once handling, idempotency, and unknown outcome.
9. Do not modify stage or orchestration contract files to fit an adapter limitation.
10. If no durable runtime is available, close the phase with production external capabilities still NOT_CONFIGURED and record the exact integration contract needed.

Verification

• Unavailable adapter never returns fake success.
• Browser reconnect does not duplicate or cancel work.
• Duplicate events are no-ops.
• Approval signal binds exact hash.
• Hold preserves state.
• Opt-out preempts next boundary/send path.
• Source timeout reconciliation.
• Runtime version/capability surfaced.

Exit gate

The application either has a verified durable runtime adapter or remains explicitly non-operational for durable/external actions. There is no middle state labeled complete.

────────

Phase 10 — Contact eligibility, Outreach Queue, and conversation intake

Context packet

• stages/07_contact_eligibility_compliance/CONTEXT.md
• stages/08_outreach_planning/CONTEXT.md
• stages/09_conversation_intake/CONTEXT.md
• _config/compliance/
• _config/outreach/channel_policy.md
• _config/outreach/templates/
• _config/outreach/disclosure_blocks.md
• _config/contracts/disclosure_matrix.yaml
• eligibility/outreach schemas and tests
• opt-out/suppression runbooks

Objective

Build a human-governed outreach review path with expiry, suppression, disclosures, and audit as primary controls.

Preconditions

• Phase 1 release gate passed.
• Durable workflow adapter verified for any real queued operation.
• Current certified market/channel policy.
• Human send adapter explicitly connected for real dispatch; otherwise preview only.

Tasks

1. Implement eligibility and outreach read models.
2. Build Outreach Queue and review drawer.
3. Implement deterministic eligibility path display and expiry countdown.
4. Build editable draft zone with immutable disclosure blocks and exact hash.
5. Implement merge-field validation and untrusted-content separation.
6. Implement approval request and invalidation on edit.
7. Implement send-window/frequency/idempotency display.
8. Implement immediate global opt-out from outreach and conversation surfaces.
9. Implement human-send adapter interface; do not ship a generic provider bypass.
10. Revalidate all channel-policy fields server-side at dispatch.
11. Build conversation intake view with recording permission, source, fact/commitment/unknown separation.
12. Keep blocked channels absent; no bulk send.

Verification

Run E2E scenarios 16–19 plus:

• expired eligibility;
• opt-out between approval and dispatch;
• duplicate provider timeout;
• changed draft hash;
• unresolved merge field;
• blocked SMS/automated voice;
• disclosure immutability;
• PII masking;
• no model send tool.

Exit gate

A real human can send only through a verified adapter after complete fresh preflight. Without that adapter, the surface remains a truthful review/preview tool.

────────

Phase 11 — Seller verification, final underwriting, offer/contract, and diligence

Context packet

• stages/10_seller_property_verification/CONTEXT.md
• stages/11_final_underwriting_offer_strategy/CONTEXT.md
• stages/12_offer_approval_delivery/CONTEXT.md
• stages/13_contract_execution_intake/CONTEXT.md
• stages/14_due_diligence_title/CONTEXT.md
• _config/contracts/
• _config/compliance/states/<activated-state>/
• _config/underwriting/
• approved template/disclosure schemas
• clause protection/document rendering runbooks

Objective

Create the controlled human offer and contract workspace without allowing model-authored legal text or unauthorized execution.

Preconditions

• Certified state pack and templates exist for the activated market.
• Final underwriting engine and Phase 7 workbench are verified.
• Approval/Audit/Trace complete.
• Document/object storage verified.

Tasks

1. Complete seller/property verification tab and structured discrepancy flow.
2. Complete final underwriting presentation and deliverability gate.
3. Build offer draft creation inside approved economic envelope.
4. Implement template/version/hash lock and canonical field mapping.
5. Implement protected-zone rendering and clause diff.
6. Render drafts with byte-level watermark.
7. Implement disclosure applicability/delivery checklist.
8. Implement offer approval request bound to rendered artifact hash.
9. Add human delivery/e-sign adapter ports; remain unavailable when not connected.
10. Ingest executed/counterparty documents as untrusted objects.
11. Compare contract to certified template and approved offer.
12. Build deadline extraction review; a human confirms before deadlines become authoritative.
13. Build diligence/title register with role, severity, cure, cost, date, citation.
14. Distinguish title/counsel determinations from model summaries.
15. Never let a model sign, accept, amend, cancel, or reinterpret legal text.

Verification

• Preliminary offer cannot deliver.
• Unverified buyer pool gate.
• Out-of-envelope value rejection.
• Unmapped field rejection.
• Protected-clause edit/add/remove block.
• Expired template/disclosure block.
• Wrong recipient authority block.
• Changed rendered bytes invalidate approval.
• Draft watermark present in output bytes.
• No legal text generated by model path.
• Missing e-sign adapter remains unavailable.

Exit gate

Every document/action is tied to current verified economics, exact template, disclosures, approval, and human authority. No application code can convert model output into legal execution.

────────

Phase 12 — Buyer Graph, disposition, transaction timeline, and postmortem

Context packet

• stages/15_buyer_matching/CONTEXT.md
• stages/16_disposition_offer_collection/CONTEXT.md
• stages/17_closing_transaction_coordination/CONTEXT.md
• stages/18_reconciliation_postmortem/CONTEXT.md
• _config/buyers/buy_box_spec.yaml
• _config/buyers/performance_scoring.yaml
• _config/scoring/buyer_liquidity_model.yaml
• _config/contracts/deal_terms.yaml
• _config/security/wire_and_settlement_controls.md
• _config/underwriting/transaction_costs.yaml
• buyer/disposition/settlement schemas and runbooks

Objective

Complete the buyer, disposition, closing, and learning surfaces while preserving human selection, title/finance authority, and source-level improvement governance.

Tasks

1. Build buyer list/detail with computed verification elements.
2. Build structured buy-box editor and freshness lifecycle.
3. Build POF metadata/verification/expiry workflow; store references, never generate proof.
4. Build performance event/metric views with denominators and provisional state.
5. Build liquidity heat map and contributing-buyer drilldown.
6. Build deal buyer-match explanations and objections.
7. Build disposition offer matrix ranked by expected close.
8. Implement buyer-selection approval request and backup requirement.
9. Enforce interest-marketed/ownership-title constraint in UI/API.
10. Validate assignee deposit and waiver path.
11. Build Transaction Timeline, deadlines, diligence, title, funding/deposit milestones.
12. Build settlement reconciliation and human approval request.
13. Build prominent wire lock/callback verification/release request; no wire details.
14. Build closing confirmation and postmortem views.
15. Build actual-vs-underwritten and source-change proposal workflow.
16. Changes proposed from postmortem return to versioned config/policy review; they never self-apply.

Verification

• Stale buy box/POF removes verified depth.
• Self-reported buyer not verified.
• Protected/proxy input absent from matching.
• Highest price not necessarily recommended.
• New/unproven buyer requires backup.
• Buyer selection cannot be model-authored.
• Ownership claim requires title.
• Deposit below policy requires named waiver.
• Wire lock blocks funding.
• Settlement variance/approval.
• Postmortem incomplete audit trail blocks closure.
• Source-change proposal requires evidence and review.

Exit gate

The full lifecycle is operable only through explicit capabilities and human gates, and terminal outcomes feed reviewed improvements rather than silent rule changes.

────────

Phase 13 — Open-source packaging, documentation, CI, and release hardening

Context packet

• all docs/ui/ decisions/status/traceability
• root README.md
• docs/ROLLOUT.md
• docs/ACCEPTANCE.md
• tests/README.md
• .gitignore
• all new build/deployment files
• repository security/access docs

Objective

Make the project understandable, reproducible, safe by default, and legitimately ready for public contribution without claiming capabilities not connected.

Tasks

1. Add a root-level application quick-start section that preserves the operating-system disclaimer and stage/gate model.
2. Add:
  • CONTRIBUTING.md;
  • SECURITY.md with private vulnerability reporting instructions;
  • CODE_OF_CONDUCT.md if the owner approves the selected standard;
  • issue/PR templates;
  • architecture and ADR index;
  • local setup and troubleshooting;
  • deployment guides;
  • connector/plugin guide;
  • config-strategy guide;
  • data/privacy/retention guide;
  • threat model;
  • accessibility statement;
  • backup/restore runbook;
  • release checklist.
3. Add synthetic demo data only; scan for real PII/tokens/documents.
4. Add one-command local bootstrap and reset.
5. Add CI for:
  • protected-boundary check;
  • existing Python doctor/tests;
  • API lint/type/test;
  • OpenAPI client drift;
  • web lint/type/test/build;
  • E2E/accessibility;
  • secret scan;
  • dependency/security scan;
  • container build;
  • bundle budget;
  • docs link/path checks.
6. Add Dockerfiles with non-root runtime, health checks, pinned dependencies, and minimal images.
7. Generate an SBOM and provenance/attestation where supported by the release environment.
8. Run backup and restore exercise.
9. Run manual security, accessibility, and operational review.
10. Confirm every unavailable production adapter is labeled and documented.
11. Confirm no UI control violates never_granted or hard-gate rules.
12. Do not add an open-source license on the agent’s own authority. Public release is blocked until the repository owner selects and approves an OSI-compatible license.
13. Create a release candidate, tag/version plan, migration/upgrade notes, and complete evidence bundle.

Final verification

```bash
make clean-room-verify
python -m engine.cli doctor
python -m pytest tests/ -q
make api-lint
make api-typecheck
make api-test
pnpm install --frozen-lockfile
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm test:e2e
make security-scan
make secret-scan
make bundle-budget
make docs-check
make container-build
make backup-restore-test
```

Exit gate

• A new contributor can clone, understand, configure, and run demo/local mode from documented steps.
• Production mode refuses unsafe/missing dependencies.
• All existing and new tests pass.
• No real secret/PII/data is committed.
• All ten surfaces meet their contracts within connected capabilities.
• License decision is complete before public release is described as open source.
• IMPLEMENTATION_STATUS.md contains no hidden “temporary” bypasses.

────────

19. Protected files, permitted changes, and drift controls

19.1 Files/directories the UI build must not alter

The implementation agent treats these as read-only unless the repository owner separately authorizes a business-system change outside this plan:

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
tests/**  # existing files; additive application tests go elsewhere
app/README.md
app/SURFACES.md
```

The running Configuration Studio may promote an operator-approved config draft into allowed canonical _config paths as an application feature. That is different from the implementation agent changing shipped defaults to make tests/demo/screens work. The code-build branch must not modify canonical strategy values.

19.2 Permitted additive areas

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
```

Potentially permitted targeted edits:

• .gitignore — add generated/local application files;
• root README.md — add application quick start without weakening existing disclaimers;
• pyproject/tool configuration only when additive and not changing engine behavior;
• documentation indexes to link new UI docs.

Any other existing-file edit requires a written decision explaining why an additive path is insufficient.

19.3 Protected-boundary CI check

Create a CI script that:

1. identifies changed files against the phase baseline;
2. fails when a protected path changed;
3. permits an explicit owner-approved exception file containing:
  • exact path;
  • reason;
  • issue/approval reference;
  • expected hash before/after;
  • tests;
4. always fails on changes to hard-gate/schema/workflow files under a UI-only change label.

Do not use this check as a substitute for code review; it is an early guard.

19.4 No duplicate business constants

Add static tests that search new TypeScript/Python application code for duplicated canonical constants, including:

• discount factors;
• fee floors;
• comp radii/ages/counts;
• repair multipliers;
• scoring weights/bands;
• buyer depth/freshness;
• contact channel defaults;
• earnest/deposit values;
• deal transition lists;
• reason-code definitions;
• role permissions.

Presentation-only values such as spacing, page size, animation duration, and route labels are allowed. Domain values must come from canonical config/schema/read models.

19.5 Generated-code policy

Generated files are permitted only for:

• OpenAPI client/types;
• schema-derived form/type helpers;
• build metadata;
• static route manifests;
• SBOM/attestations.

Each generated artifact has:

• source path;
• generator command/version;
• deterministic output check in CI;
• clear header;
• no hand edits.

────────

20. Open-source usability and extension architecture

20.1 What “usable by anyone” means

The base project should let a technically competent operator:

• clone and start synthetic demo mode;
• run a documented local stack;
• connect their own Apify and model credentials;
• create their own market/strategy draft;
• validate it against the repository’s controls;
• understand every unavailable dependency;
• inspect source runs, leads, deals, calculations, approvals, and provenance within connected capabilities;
• extend connectors through explicit adapters;
• operate only after their own legal/compliance/title/buyer evidence is certified.

It does not mean:

• a preapproved nationwide strategy;
• a generic “scrape anything” panel;
• legal conclusions inherited from the repository;
• automatic outreach/offer/signature/money actions;
• hiding complex requirements from beginners