# Deployment

## Before anything else

This application does not make an operation legal, licensed, or ready. It makes
the state of an operation legible. Deploying it changes nothing about whether a
market may be worked, a source may be run, or a person may be contacted — those
remain governed by the evidence and approvals the operating system requires.

Read `docs/ui/IMPLEMENTATION_STATUS.md` first. Several capabilities are not
built, and the list of release blockers is real.

## Runtime modes

| Mode | Identity | Secrets | External effects |
|---|---|---|---|
| `DEMO` | synthetic local principal, permanent banner | none accepted | none possible |
| `LOCAL_CONNECTED` | local-dev, development only | environment, or opt-in encrypted file | bounded, operator-initiated |
| `PRODUCTION` | managed OIDC + MFA | external manager required | only through connected, verified adapters |

## Production requirements

The API **refuses to start** unless all of these hold. A refused start is
visible; a degraded production process is not.

- `APP_ENV=production` and `APP_RUNTIME_MODE=PRODUCTION`
- `AUTH_MODE=oidc` with `OIDC_ISSUER` set
- `SECRET_BACKEND=external`
- `DATABASE_URL` set

Readiness (`/health/ready`) additionally requires `DATABASE_READ`,
`AUDIT_WRITE`, `OBJECT_READ`, and `WORKFLOW_START` to be usable. Production
fails readiness rather than serving in a reduced state.

> Production mode is **not currently reachable**: no OIDC flow and no external
> secret adapter are implemented. This is stated in the status document, and the
> startup guard means it cannot ship silently.

## Local stack

```bash
cp .env.application.example .env.application
docker compose up -d db objectstore
make local-bootstrap
docker compose up -d api web
```

Everything binds to loopback. The database holds operational records and must
never be reachable from outside the machine that runs it.

The workspace is mounted read-only by default. The Configuration Studio needs
write access to promote a draft; enable that deliberately by switching the mount
in `compose.yaml`, and understand that promotion then edits `_config/`.

## Container images

Both images run as a non-root user with a health check and pinned dependencies.

The API image **does not vendor the engine**. The workspace mounts at
`/workspace` and is imported from there, so the container and a local checkout
run the same deterministic code. A vendored copy could drift from the
configuration it is meant to enforce.

The web image ships Next's standalone output only: no package manager, no source,
no development dependencies.

## PostgreSQL

Apply `data_model/schema.sql`, `rls_policies.sql`, and `retention.sql`
**unchanged and in that order**. The application does not own the domain schema:
it does not generate it, migrate it through an ORM, or reinterpret its columns.

Provision separate least-privilege roles:

| Role | Access |
|---|---|
| `wos_app` | Normal operational reads and writes. **No access to the `pii` schema.** |
| `wos_pii` | Contact and owner detail, used only after explicit permission resolution, and audited |
| `wos_audit_writer` | Append to the audit ledger. Cannot update or delete. |
| `wos_readonly` | Reporting and verification |

Startup readiness must fail if RLS policies, required roles, or constraints are
missing. Never run the application as a superuser.

Set transaction-local session context (`app.organization_id`, `app.user_id`,
`app.role`) before any domain query. A request without them must see nothing —
that is the property that makes row-level security a real second gate rather
than a decoration.

## Object storage

Private, versioned, encrypted. Canonical records store a URI and a hash;
verify the hash before presenting content as the artifact it claims to be.

Reads go through backend streaming or short-lived signed URLs bound to the
object, the user, and the purpose. No object is ever served from a guessable
permanent URL, and a source filename is never trusted as a download name.

## Durable workflow

Required for any externally consequential operation: production source runs,
stage advancement, approval signals, opt-out, outreach dispatch.

The adapter maps requests, signals, and events onto a real runtime. It does not
reproduce `orchestration/temporal_workflow_pseudocode.md` in the application
layer — if an adapter limitation makes that tempting, the adapter is wrong, not
the contract.

Until one is connected, `UnavailableWorkflowPort` refuses every durable method.
It does not queue, simulate, or optimistically acknowledge, because an
acknowledgement the runtime never received is indistinguishable, to the
operator, from work that is actually happening.

## Reverse proxy

- Terminate TLS; the application assumes HTTPS in production.
- Forward `X-Request-Id` when present; the API echoes it and logs it.
- Do not add a permissive CSP. The application sets a per-request nonce policy
  and a broader proxy policy would silently weaken it.
- Do not cache `/api/v1/*`. Sensitive routes already send `no-store`; a proxy
  that ignores it reintroduces exactly the staleness the header prevents.

## Observability

Instrument browser, API, database, connector, and workflow adapter with
OpenTelemetry-compatible traces. Required correlation fields: request id, trace
and span ids, organization, user or safe actor id, role, market, deal, stage,
operation id, artifact hash, provider run id where permitted, outcome and reason
codes, runtime mode, and versions.

**Never** include raw secrets, raw contact endpoints, full prompts, full
documents, or wire data.

Business metrics remain the repository's defined metrics. Do not let page views,
records scraped, or messages sent stand in for the north-star metric.

## Backup and restore

Document and **demonstrate**:

- PostgreSQL backup and restore, including the PII and audit schemas;
- object-store versioning and backup;
- configuration repository backup;
- draft-store backup;
- audit-chain verification after restore.

A backup file existing is not recovery evidence. This build has not run a
restore exercise, and must not be described as production-ready until it has.

## Upgrades

1. Run `make verify` against the target commit.
2. Regenerate the API client and confirm no drift.
3. Apply any `data_model/` changes through their own documented process — never
   through the application.
4. Restart the API; configuration caches are process-local and clear on restart.
5. Re-check `/health/ready` and the capability register before announcing the
   upgrade complete.
