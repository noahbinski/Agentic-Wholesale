# Access Control

## Authentication

- Managed OIDC identity provider. No local password store.
- MFA required for every human account.
- Phishing-resistant MFA (hardware key or platform authenticator) required for administrators, the finance owner, the compliance owner, and anyone with production database or object-storage access.
- Session lifetime bounded; re-authentication required for approval actions, credential changes, and any money-adjacent screen.
- Service accounts use short-lived credentials from a secret manager. No shared human credentials, ever.

## Authorization

Four scopes compose; a grant must satisfy all four:

1. **Organization** — tenant boundary. Enforced in the database, not only in the application.
2. **Market** — a user granted one market sees no data from another.
3. **Role** — see `shared/taxonomies/roles_and_permissions.md`.
4. **Deal** — contractors, transaction coordinators, and title contacts receive per-deal grants with an expiry, not standing access.

Least privilege is the default. A new role starts with no permissions and receives them explicitly.

## Separation of duties

These pairs may not be held by the same identity on the same transaction. A single founder wearing several hats still needs a second identity — or a documented, logged compensating control — for each pair:

| Must be separate | Why |
|---|---|
| Approving an offer / signing the contract | Prevents an unreviewed commitment |
| Approving a market activation / certifying its legal posture | Legal review must be independent of the business decision |
| Enabling a data source / accepting its risk | Technical enablement is not risk acceptance |
| Preparing a settlement / approving a wire | The core wire-fraud control |
| Changing a policy or template / approving that change | Prevents self-approved rule changes |
| Recording a buyer's verification / selecting that buyer | Prevents fabricated verification |

## Data-layer enforcement

- PostgreSQL row-level security on every tenant-scoped table. The application is not the only gate.
- Separate schemas and separate encryption keys for contact and identity data.
- Field-level access logging on contact data, with actor, purpose, and timestamp.
- Object storage buckets private by default; access only through short-lived signed URLs tied to an authenticated request.
- Executed documents in immutable, versioned storage with object-lock where available.
- No public buckets, no permanent share links, no unauthenticated endpoints.

## Environments

- Production data does not flow to development or staging. Fixtures are synthetic or minimized.
- No production contact data on developer machines.
- Production credentials exist only in the secret manager and are never checked in, logged, or placed in model context.
- Production database access requires a named, time-boxed, logged elevation with a recorded reason.

## Model and tool boundary

- The orchestrator receives only the current stage's allowed tools. See `orchestration/tool_allowlist.yaml`.
- A sub-task receives a strict subset of its parent's rights, never more.
- Secrets, tokens, bank details, and full contact tables never enter model context.
- Tool arguments are validated against the stage contract before execution. A tool call outside the allowlist is refused and logged as a security event.
- External content cannot expand tool access. See `shared/runbooks/prompt_injection.md`.

## Vendors and integrations

- Each connector gets its own credential, scoped to its own purpose and environment.
- Webhook endpoints verify signature or shared secret, enforce a replay window, and are idempotent.
- Third-party access is inventoried with its data categories, purpose, and review date.
- A compromised or deprecated integration is revoked at the credential, not merely disabled in the UI.

## Review and offboarding

- Quarterly access review by the security owner: every human account, every role grant, every service credential, every per-deal grant.
- Per-deal grants expire automatically; renewal is an explicit act.
- Offboarding revokes access the same day: identity provider, database, object storage, secret manager, vendor consoles, and shared devices.
- Credential rotation on any suspected exposure, on offboarding of anyone who held it, and on the routine schedule.

## Logging

Record: authentication events and failures; permission and role changes; elevation requests and their reasons; contact-data field access; source access and raw object hashes; every model and tool call with cost; every approval and override; message sends and opt-outs; document creation, signature, and version; title and closing milestones; financial reconciliation; retention and deletion actions.

Audit records are append-only and are not writable by the application role that generates them.
