# Implementation Decisions

Decisions taken during the application build, with their reasoning. A decision
that reinterprets a repository contract is recorded here rather than applied
silently.

---

## D-001 — The build adds an application API, not a frontend only

**Context.** `app/` holds `README.md` and `SURFACES.md` and no source. There is no
HTTP service, durable workflow runtime, or model gateway to call.

**Decision.** Build `services/application_api` as an adapter boundary alongside
`apps/web`.

**Consequence.** A React-only build would have had to reimplement gates and
formulas in TypeScript to render anything, which §19.4 of the plan and
`shared/CANONICAL_SOURCES.md` both forbid. The API imports `engine/` directly, so
the browser sees engine results, not a second opinion.

---

## D-002 — `app/` is preserved; the application lives in `apps/`

**Decision.** `app/README.md` and `app/SURFACES.md` remain untouched as binding
surface contracts. The Next.js application is `apps/web`.

**Consequence.** A path collision, not a semantic one. Recorded because the plan
requires conflicts of packaging to be written down rather than resolved silently.

---

## D-003 — Tailwind CSS v4 with CSS-first tokens

**Decision.** Design tokens are declared once in `apps/web/app/globals.css` under
`@theme`, and consumed as semantic utilities.

**Consequence.** There is exactly one place a status colour is defined. §8.2's
rule — never hard-code a status colour inside a feature component — becomes
mechanically checkable rather than a review convention.

---

## D-004 — The reason-code registry is parsed, never transcribed

**Decision.** `services/application_api/app/registries/reason_codes.py` parses the tables in
`shared/taxonomies/reason_codes.md` at runtime and caches by file hash.

**Consequence.** No second list can drift. A test asserts every parsed family
appears in `statuses.md` and that the parsed count is non-zero, so a format change
in the taxonomy fails loudly instead of silently emptying the registry.

---

## D-005 — Canonical state is unavailable until PostgreSQL is connected

**Context.** `data_model/schema.sql` is canonical, and no database is running.

**Decision.** `DATABASE_READ`, `PII_READ`, `AUDIT_READ`, and every route that
depends on them report `NOT_CONFIGURED` and return `503` with capability metadata
and remediation. Lead, deal, buyer, and audit surfaces render their real
unavailable state rather than placeholder rows.

**Consequence.** The surfaces exist, are navigable, and are honest. §3.3 makes
this the correct outcome: "A truthful disabled capability is correct."

---

## D-006 — Demo mode is a separate, watermarked runtime mode

**Decision.** Synthetic fixtures load only when `APP_RUNTIME_MODE=DEMO`. Every
demo response carries `"synthetic": true` in `meta`, the shell renders a permanent
banner, and no connector call path is reachable.

**Consequence.** Satisfies §4.4 and rule 13. Fabricated operational data never
appears outside an explicitly watermarked mode, and the mode is a server fact, not
a browser toggle.

---

## D-007 — `EnvironmentSecretStore` is the default and is read-only from the UI

**Decision.** The default secret backend reads names from the environment. The UI
shows the exact variable name, whether it is set, and that a restart is required.
It cannot write the value.

**Consequence.** The safest mode is the default. `EncryptedFileSecretStore` exists
behind an explicit opt-in with the §14.7 controls; production refuses both local
modes at startup.

---

## D-008 — `.gitignore` extended for application-local paths

**Decision.** Added `local_data/ui_build_evidence/`, `.turbo/`, `playwright-report/`,
`test-results/`, `*.tsbuildinfo`, and `.venv/`.

**Consequence.** The one permitted category of existing-file edit under §19.2.
No existing rule was removed or weakened.

---

## D-009 — Config draft promotion is implemented; market activation is not

**Decision.** The Configuration Studio can validate, diff, hash, and atomically
promote a draft into `_config/` under the §15.4 sequence. It cannot activate a
market: activation requires two distinct approving identities routed through
`ApprovalService`/`WorkflowPort`, and no durable workflow adapter is connected.

**Consequence.** Activation requests render as `NOT_CONFIGURED` with the exact
missing dependency. `core.markets.status` is never written directly, per Phase 4
task 12.

---

## D-010 — Progress is step-based or indeterminate, never a fabricated percentage

**Decision.** `OperationStepper` renders named lifecycle steps with real
timestamps. `progress_value` is populated only when `progress_kind` is
`DETERMINATE`, which today it never is.

**Consequence.** Satisfies rule 14 and §8.6. Where progress is unknowable the UI
shows elapsed time, current step, last provider event, and next poll time.

---

## D-011 — View projections for read-model payloads

**Context.** The plan requires TypeScript types generated from OpenAPI and
forbids hand-written duplicate request/response interfaces. Read models return
composed dictionaries, which FastAPI can only describe as `Any`, so OpenAPI
types them as `unknown`.

**Decision.** Generate the transport contract — paths, parameters, the success
envelope, the problem document — into `packages/api-client/src/generated/`, and
describe the `data` payloads as view projections in
`packages/api-client/src/views.ts`.

**Consequence.** The drift risk the rule exists to prevent is closed by
`services/application_api/tests/test_ui_contract.py`, which asserts every key the
projections name is present in the corresponding response. Renaming a read-model
key fails a test rather than silently blanking a cell in production. The
projections compute nothing; every value originates in the engine, in `_config/`,
or in a canonical taxonomy.

---

## D-012 — Per-request CSP nonce instead of a static header

**Context.** The plan asks for a CSP with no unsafe inline script except
framework-required nonces. A static header in `next.config.mjs` cannot carry a
per-request nonce, so it would have to allow `'unsafe-inline'`.

**Decision.** Set the Content-Security-Policy in `apps/web/middleware.ts` with a
fresh nonce per request. Next reads the nonce from the request's CSP header and
stamps it onto its own scripts.

**Consequence.** Exactly the framework's bootstrap is permitted; an injected
inline script is not. `'unsafe-eval'` is emitted in development only, for the hot
reloader, and is absent from every production response. An end-to-end test
asserts the served header contains a nonce, `frame-ancestors 'none'`, and
`object-src 'none'`.

---

## D-013 — Three status colours darkened from the plan's palette

**Context.** `#A85D00` (warning), `#667085` (neutral), and `#7B8695` (tertiary
text) measured 4.46:1, 4.43:1, and 3.9:1 against the backgrounds they are used
on, at the 12px size they are used at. All three fail WCAG AA.

**Decision.** Darkened to `#8C4E00`, `#5D6675`, and `#646E7C` — 5.8:1, 5.2:1,
and 5.2:1 respectively.

**Consequence.** The palette keeps its intended semantics and hue relationships
while passing AA. Axe runs against all sixteen principal routes in CI, so a
future palette change that loses this fails rather than ships.

---

## D-014 — Data-dependent surfaces render their unavailability rather than 404

**Context.** Lead, deal, buyer, approval, transaction, and audit surfaces have no
data source connected.

**Decision.** The routes exist, attempt the real call, and render whatever the
API refuses with — in the API's own vocabulary, with the missing adapter, the
consequence, and the remediation.

**Consequence.** An operator can discover what the system would do and what it
needs, which a 404 does not teach. Critically, none of these renders an empty
table: "there are no records" and "the record store is not connected" are
different facts with different remedies, and an empty table asserts the first.
