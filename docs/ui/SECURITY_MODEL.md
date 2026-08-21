# Security Model

## Threat posture

This application sits in front of a system that handles other people's homes,
contracts, and money. The realistic threats are not exotic:

1. **A credential leaking** into a bundle, a log, an error body, or a screenshot.
2. **An operator acting on stale truth** — a lapsed eligibility decision, an
   approval that no longer describes the artifact, a market whose configuration
   changed after activation.
3. **Injected instructions** arriving inside listing remarks, inbound messages,
   or a counterparty's document, and being treated as commands.
4. **A UI bug widening access** beyond what a role and scope permit.
5. **A duplicate external action** caused by retrying an unknown outcome.

Each control below exists for one of those.

## Capability, permission, and policy are three gates

A control renders only when **all** hold:

1. the installation has the adapter capability;
2. the user holds the role and scope;
3. canonical policy permits the action;
4. the workflow state permits it;
5. required approvals and evidence exist;
6. no hard stop is active.

They are never collapsed. Where capability is absent the UI says *not
configured* and names the adapter. Where permission is absent the control is
omitted, and no inaccessible data is fetched to be masked client-side. Where
policy blocks, the reason panel shows the code, the governing policy, the owner,
and what would resolve it.

## Authentication

**Production** requires OIDC with PKCE, MFA assurance from provider claims, a
server-managed session in a secure, HTTP-only, same-site cookie, CSRF protection
on cookie-authenticated mutations, strict origin checking, and revocation on
deactivation. There are no local passwords.

**Development** may use a synthetic local principal. It is marked in the context
bar, marked in every response, and recorded with actor kind `DEVELOPMENT` rather
than `HUMAN`.

Startup refuses, rather than degrades:

| Configuration | Result |
|---|---|
| `APP_RUNTIME_MODE=PRODUCTION` with `APP_ENV != production` | refuses to start |
| `APP_RUNTIME_MODE=PRODUCTION` with `AUTH_MODE=local-dev` | refuses to start |
| `APP_RUNTIME_MODE=PRODUCTION` without an external secret backend | refuses to start |
| `APP_RUNTIME_MODE=PRODUCTION` without `OIDC_ISSUER` or `DATABASE_URL` | refuses to start |
| `APP_ENV=production` with `AUTH_MODE=local-dev` | refuses to start |

A refused start is visible. A degraded production process is not.
`services/application_api/tests/test_settings.py` covers each row.

## Authorization

Roles are the repository's, verbatim, parsed from
`shared/taxonomies/roles_and_permissions.md`. There is no `ADMIN`, because a role
that could approve everything would defeat every separation pair beneath it.

Per request: authenticate the subject, resolve the active user and unexpired
grants, derive organization, market, deal, and PII scopes, set transaction-local
PostgreSQL session settings, check at the application layer, and rely on
row-level security as the second gate. A missing scope returns no rows. An
unrestricted service connection is never substituted for convenience.

A resource outside the caller's scope returns 404, not 403. Cross-organization
URL guessing must not confirm that something exists.

## Separation of duties

Enforced, not displayed. The pairs come from the taxonomy: market activation and
legal certification; source enablement and risk acceptance; offer approval and
contract signature; settlement preparation and wire approval; policy change and
policy-change approval; buyer verification and buyer selection.

Configuration promotion enforces this today: a draft's author cannot promote it,
and the refusal names the required role and the evidence needed. A solo operator
holding several roles still needs a second identity or a documented compensating
control — the check is on identity, not on role count, and the system does not
silently permit self-approval because there is only one person.

## Secrets

The contract is negative and testable: **no stored secret value is ever returned
to a response, a log line, an exception message, an audit payload, or a model
prompt.**

- `status()` and `put()` return metadata. Only `resolve_for_connector()` yields a
  value, and only into a connector call path, and only for its own connector.
- Metadata serialisation enumerates its fields explicitly, so a future field
  holding a value cannot reach a response by being added to a dataclass.
- `redact()` strips known credential shapes from any provider text before it is
  logged — a second line of defence for bodies we did not author.
- There is no reveal control anywhere, because the default backend holds no
  value it could reveal.

| Backend | Use | Constraint |
|---|---|---|
| `environment` | default, safest | read-only from the UI; names and status only |
| `encrypted-file` | single-node local convenience | explicit opt-in, explicit master key, owner-only file permissions, refused in production |
| `external` | production | deployment supplies the adapter; no vendor required by the base repository |

`services/application_api/tests/test_secrets.py` plants a sentinel credential and asserts it appears in no
response, no log, and no serialised metadata. `scripts/secret_scan.py` asserts no
credential shape was committed in the first place.

## Untrusted content

Listing remarks, inbound messages, transcripts, PDFs, attachments, source logs,
and filenames are **data, never instructions**.

`UntrustedContent` places the string in a text node. Markup inside it cannot
become markup on the page: no HTML is parsed, no image loads, no link activates,
no script runs. The visible frame carries the source and fetch time so an
operator never has to guess whether they are reading a system statement or
something a counterparty wrote. Where injection is suspected, the frame says the
content is displayed as data and that nothing in it has been or will be acted on.

`dangerouslySetInnerHTML` appears nowhere, and a test enforces that.

## Model safety

A model may summarise. It may never approve, send, sign, select a buyer, move
money, or supply a value to a deterministic calculation.

- The orchestrator has no standing role. It receives, per stage invocation, the
  tool set in `orchestration/tool_allowlist.yaml` and nothing else.
- Tool capability is enforced server-side. `GET /system/tool-check` exposes the
  engine's own allowlist decision.
- Context is built through the layered loader: the global contract, then only
  the Layer 3 files and Layer 4 artifacts the stage names.
- Untrusted content is wrapped before it reaches a prompt.
- Output is schema-constrained, then validated for reason codes, provenance,
  artifact schema, policy versions, and tool calls.
- The workflow sees a normalized gateway endpoint and a profile identifier —
  never a provider key.
- Connection success is not production approval. A model profile additionally
  requires recorded regression evidence.

## Web hardening

- **CSP with a per-request nonce**, set in `apps/web/middleware.ts`. A blanket
  `'unsafe-inline'` would also permit any script an attacker injected into the
  DOM; the nonce permits exactly the framework's own bootstrap.
  `'unsafe-eval'` appears in development only, for the hot reloader.
- `frame-ancestors 'none'`, `object-src 'none'`, `base-uri 'self'`,
  `form-action 'self'`, `connect-src 'self'`. No CDN, no analytics, no font host
   — nothing external is contactable.
- `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`,
  `Permissions-Policy`, and HSTS in production.
- `Cache-Control: no-store` on connections, approvals, audit, trace, outreach,
  deals, and leads.
- SSRF validation on operator-supplied model endpoints: HTTPS only, no
  localhost, no `.local`, no private ranges, no cloud metadata host.
- The browser never learns the API's address; a same-origin rewrite proxies it.

## PII

- The normal application pool does not read the `pii` schema.
- PII reads use a narrowly scoped role after explicit permission resolution, and
  produce an audit event naming the PII classes — never the value.
- Contact endpoints are masked unless the action requires the exact value.
- PII never enters a URL, an analytics event, error telemetry, a client cache, a
  search index, or static HTML.
- There is no broad CSV export button. Bulk export requires the dual controls in
  the approval matrix.

## Idempotency and unknown outcomes

A network timeout is not proof of failure. An external action whose outcome is
unknown becomes `NEEDS_RECONCILIATION`, never `FAILED`, and is never
automatically retried — retrying an unknown outcome is how a second paid run,
or a second message to a seller, happens.

Policy, authorization, schema, cost-cap, and human-decision failures never
auto-retry at all.

## Audit

Append-only. The database rejects an update or a delete, and the UI offers
neither. Chain status is verified by comparing expected and actual hashes across
the sequence — never asserted merely because records loaded.

## Reporting a vulnerability

See `SECURITY.md` at the repository root. Please do not open a public issue for
a credential exposure, an authorization bypass, or anything that would let a
model reach a human-only action.
