# Traceability Matrix

Route → surface contract → stage → canonical source → API → capability required.

`app/SURFACES.md` is authoritative for the surface column. `CONTEXT.md` and
`stages/*/CONTEXT.md` are authoritative for the stage column.

## Surface coverage

| # | Surface (`app/SURFACES.md`) | Routes | Stages | Required capability | Built |
|---:|---|---|---|---|---|
| — | Operations Overview | `/` | — | `ENGINE_DOCTOR`, `CONFIG_READ` | yes |
| — | Setup and Readiness | `/setup/*` | pre-stage | none | yes |
| 1 | Market and Compliance Console | `/market`, `/market/readiness`, `/market/policies`, `/market/configurations*`, `/market/activation/:id` | 00 | `CONFIG_READ`, `ENGINE_VALIDATE` | readiness + config: yes · activation: `NOT_CONFIGURED` |
| — | Strategy and Configuration Studio | `/strategy/*` | 00 | `CONFIG_DRAFT_WRITE`, `CONFIG_PROMOTE_LOCAL` | yes |
| 2 | Source Operations Console | `/sources`, `/sources/:id`, `/sources/:id/runs`, `/sources/runs/:id`, `/sources/quarantine` | 01 | `CONFIG_READ` · runs need `DATABASE_READ` · execution needs `WORKFLOW_START` | governance: yes · runs: `NOT_CONFIGURED` |
| 3 | Lead Inbox | `/leads`, `/leads/:propertyId` | 02–06 | `DATABASE_READ` | `NOT_CONFIGURED` (demo fixtures in `DEMO`) |
| 4 | Deal Dossier | `/deals/:dealId` + 12 tabs | 02–18 | `DATABASE_READ`, `PII_READ` | `NOT_CONFIGURED` (demo fixtures in `DEMO`) |
| 5 | Comp Workbench | `/deals/:dealId/comps` | 05, 11 | `ENGINE_VALIDATE`, `DATABASE_READ` | `NOT_CONFIGURED` |
| 6 | Outreach Queue | `/outreach`, `/outreach/:planId` | 07–09 | `WORKFLOW_START`, `HUMAN_SEND_ADAPTER` | `NOT_CONFIGURED` — Phase 2 gate not met |
| 7 | Offer and Contract Workbench | `/deals/:dealId/offers-contracts` | 11–14 | `ESIGN_ADAPTER`, `OBJECT_WRITE` | `NOT_CONFIGURED` — Phase 3 gate not met |
| 8 | Buyer Graph and Disposition | `/buyers*`, `/deals/:dealId/buyers` | 15–16 | `DATABASE_READ` | `NOT_CONFIGURED` |
| 9 | Transaction Timeline | `/transactions/:dealId`, `/deals/:dealId/closing` | 17 | `DATABASE_READ` | `NOT_CONFIGURED` |
| 10 | Audit and Semantic Trace | `/audit*`, `/deals/:dealId/trace` | all | `AUDIT_READ` | `NOT_CONFIGURED` |
| — | Approvals | `/approvals*` | all | `WORKFLOW_SIGNAL`, `DATABASE_WRITE` | `NOT_CONFIGURED` |
| — | System administration | `/system/*` | — | none | yes |

## Canonical source bindings

| Screen region | Canonical source | Reached through |
|---|---|---|
| Market readiness gate | `engine.policy.market_gate.check_market()` | `GET /api/v1/markets/active/readiness` |
| Market configuration + hash | `_config/market/target_market.yaml`, `engine.config.configuration_hash()` | `GET /api/v1/config/files/{key}` |
| Source authorization | `engine.policy.source_gate.check_source_run()` | `GET /api/v1/sources/{id}/gate` |
| Source registry facts | `_config/data_sources/registry.yaml` | `GET /api/v1/sources` |
| Actor registry facts | `_config/apify/actors.yaml` | `GET /api/v1/sources/{id}/actors` |
| Tool permission | `engine.policy.tool_allowlist.check_tool()` | `GET /api/v1/system/tool-check` |
| Workspace consistency | `engine.cli doctor` logic | `POST /api/v1/system/doctor` |
| Reason-code explanation | `shared/taxonomies/reason_codes.md` | `GET /api/v1/taxonomy/reason-codes` |
| Deal states and families | `shared/taxonomies/statuses.md`, `deal_state_machine.md` | `GET /api/v1/taxonomy/statuses` |
| Roles and permissions | `shared/taxonomies/roles_and_permissions.md` | `GET /api/v1/taxonomy/roles` |
| Schema list and validation | `shared/schemas/**` via `engine.validation.schema_validator` | `GET /api/v1/config/schemas`, `POST /api/v1/config/drafts/{id}/validate` |
| Capability states | `CapabilityService` | `GET /api/v1/system/capabilities` |
| Connector status | `SecretStore` metadata only | `GET /api/v1/connections` |

## Test bindings

| Requirement | Test |
|---|---|
| API never re-decides an engine result | `services/application_api/tests/test_engine_parity.py` |
| Reason-code registry matches the taxonomy | `services/application_api/tests/test_registries.py` |
| No duplicated business constants in app code | `services/application_api/tests/test_no_duplicate_constants.py` |
| Secrets never returned or logged | `services/application_api/tests/test_secrets.py` |
| Capability-gated routes return `503` + metadata, never fake success | `services/application_api/tests/test_capabilities.py` |
| Problem envelope shape and HTTP mapping | `services/application_api/tests/test_envelope.py` |
| Config draft lifecycle, hashing, ETag conflict, atomic promotion | `services/application_api/tests/test_config_studio.py` |
| Class E controls absent from the built UI | `apps/web/tests/never-available.test.ts` |
| Status/reason/provenance components | `apps/web/tests/*.test.tsx` |
| Protected paths unchanged | `scripts/check_protected_boundaries.py` |
