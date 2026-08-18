# Application Surfaces

Specifications for the operator-facing application. This folder holds **surface
contracts** — what each screen must show, what it must never allow, and where its
data comes from. The application itself is a separate build; these are the
requirements it must satisfy.

`SURFACES.md` holds all ten contracts. Each states what it shows, where the data
comes from, what it must never allow, and how it fails:

| # | Surface | Covers |
|---:|---|---|
| 1 | Market and Compliance Console | Activation, policy packs, credentials, suspension |
| 2 | Source Operations Console | Actor registry, runs, cost, schema drift, quarantine, kill switch |
| 3 | Lead Inbox | The deduplicated lead queue |
| 4 | Deal Dossier | The twelve-tab deal record |
| 5 | Comp Workbench | Comp selection with mandatory reasons |
| 6 | Outreach Queue | Eligibility, drafts, approval, opt-out |
| 7 | Offer and Contract Workbench | Envelope, template lock, clause diff, e-sign |
| 8 | Buyer Graph and Disposition Board | Buyer graph, liquidity heat map, offer matrix |
| 9 | Transaction Timeline | Title, diligence, funding, wire controls, closing |
| 10 | Audit and Semantic Trace | Provenance replay from any value back to its source |

## Rules binding every surface

**The UI renders canonical data.** It never holds a second copy of a fact. Every
displayed value resolves to a record in PostgreSQL, an object in storage, or a
versioned file in `_config/`. A note field cannot override a source assertion, a
policy, a calculation, an approval, a legal template, or transaction state.

**Versions are visible.** Every screen showing a derived number also shows the
calculation, policy, and model versions that produced it, and links to the
evidence. A number with no visible provenance is a defect.

**Blocks show their reason.** A blocked action displays its reason code, the
policy that produced it, and what would resolve it. "Not available" with no
explanation trains operators to work around the system.

**Hard gates have no override control.** There is no button. Rendering a disabled
one implies the block is negotiable, which is worse than not rendering it. Soft
recommendations may be overridden with a recorded reason.

**Approvals show what they bind.** Before approving, the operator sees the exact
artifact hash, what changed since any prior version, and what specifically to
check. After approving, the record shows who, when, at what authentication
assurance, and against which hash.

**Drafts are unmistakable.** Watermarked in the rendered bytes, never styled to
resemble an executed document, never showing an unapproved figure in a
document-shaped view.

**Untrusted content is marked.** Listing remarks, inbound messages, and document
text render inside a visibly distinct container with their source and fetch time.
An operator should never have to guess whether they are reading a system statement
or something a counterparty wrote.

**Nothing sends, signs, or moves money without a human.** Those controls exist in
the UI and only in the UI, gated by the approval matrix.

## Access

Every surface is scoped by organization, market, role, and — for external
participants — deal, with the grants in
`shared/taxonomies/roles_and_permissions.md`. Row-level security enforces the same
boundaries at the database, so a UI bug cannot widen access.

## Build order

The surfaces map to the rollout phases in `docs/ROLLOUT.md`:

1. **Phase 1** — Market Console, Source Operations, Lead Inbox, Deal Dossier, Comp Workbench, Audit Trace.
2. **Phase 2** — Outreach Queue.
3. **Phase 3** — Offer & Contract Workbench, Buyer Board, Transaction Timeline.

Building the outreach queue before the audit trace produces a system that can
contact people before it can explain why.
