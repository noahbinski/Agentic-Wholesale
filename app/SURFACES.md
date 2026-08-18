# Surface Contracts

Ten surfaces. Each states what it shows, where the data comes from, what it must
never allow, and how it fails.

---

## 1. Market and Compliance Console

**Shows.** Activation status per market with the configuration hash. Policy pack
completeness, with every unresolved `disclosure_matrix` applicability listed by
name. Credentials with issuing authority, verification date, and expiry countdown.
Counsel certification and review date. Title partner and which structures they have
confirmed in writing. Approved source, channel, and exit combinations. Template and
disclosure-block versions with review dates. Policy test results. Blocked runs with
reason codes.

**Sources.** `core.markets`, `market_configurations`, `market_activations`,
`policy_packs`, `credentials_registrations`, `approved_templates`.

**Never allows.** Activation without every dependency evidenced. Activation by a
single identity — the principal and compliance owner are separate approvals.
Editing a configuration in place; a change produces a new version and a new hash.

**Fails by.** Suspending the market and showing exactly which dependency lapsed,
with the runbook link. See `shared/runbooks/market_suspension.md`.

---

## 2. Source Operations Console

**Shows.** Actor identity, owner, build, pricing, maintenance status, risk tier,
promotion state. Task templates with their target-market parameters. Run history:
status, duration, item count, charge, proxy and compute use, failure reason.
Webhook and poll history with retries. Dataset ID, raw snapshot pointer, hashes,
retention countdown. Schema fingerprints and contract-test status with the diff.
Field completeness, duplicate rate, status conflicts, cross-source agreement. Cost
per raw record, canonical property, underwritable opportunity, offer, and close.
Terms review dates, approved purposes, prohibited uses. Quarantine queue with
operator release controls. The unresolved-Actor panel. A kill switch per source.

**Sources.** `core.data_sources`, `apify_actors`, `apify_tasks`, `source_runs`,
`actor_schema_snapshots`, `source_records`.

**Never allows.** Running an unresolved Actor. Running outside an approved purpose,
geography, or terms window. Raising a cost cap without the approval matrix.
Releasing a quarantine without the source owner. Any control that would evade a
block, CAPTCHA, or access control — the concept does not appear in the UI.

**Fails by.** Quarantining the whole batch, preserving the raw snapshot, and
showing the schema diff against the approved snapshot.

---

## 3. Lead Inbox

**Shows.** One deduplicated property card per canonical property. Source badges
with freshness and a conflict indicator where sources disagree. Signal evidence,
separated into facts and hypotheses. Preliminary economics as a range with
confidence. Buyer liquidity for the matching cell. Contact eligibility state.
Priority band and estimated human minutes to the next decision.

**Sources.** `core.properties`, `source_assertions`, `deal_signals`,
`underwriting_runs`, `deal_scores`, `buyer_liquidity`,
`contact_eligibility_decisions`.

**Never allows.** Sorting or filtering by any protected characteristic or proxy.
Displaying a hypothesis styled as a fact. Hiding a source conflict to make a card
look cleaner.

**Fails by.** Showing the reason code on a blocked lead rather than removing it
silently — an operator who cannot see why something was filtered cannot correct a
filter that is wrong.

---

## 4. Deal Dossier

Twelve tabs, each rendering canonical records with provenance:

1. Property and listing timeline, with per-source assertions preserved
2. Ownership and authority, with the capacity checklist
3. Comps and map
4. Repairs and condition, with evidence tier per component
5. Underwriting scenarios and sensitivity
6. Conversations and the fact/commitment ledger
7. Compliance and disclosures, with delivery timestamps
8. Offers and contracts
9. Title and diligence register
10. Buyers and disposition
11. Closing and financials
12. Provenance and audit

**Never allows.** A free-text note that overrides a structured value. Advancing
past a pending gate. Editing a prior artifact — a correction creates a new version
linked to what it supersedes.

---

## 5. Comp Workbench

**Shows.** Every candidate the engine generated, included or excluded, on a map and
in a list. The deterministic filter result and reason code per exclusion.
Side-by-side feature and condition comparison against the subject. Adjustments with
their evidence and the ceiling they consume. Low, base, high, and the conservative
case used for the offer ceiling. Dispersion. Source record and sale-verification
links per comp.

**Never allows.** Including a comp without a reason. Excluding one without a reason
code. Adjusting past the ceiling — at the ceiling the control disables and the
honest result is insufficient evidence. Using an uncorroborated sold record in a
final underwriting without a named, expiring exception approval.

---

## 6. Outreach Queue

**Shows.** Per contact and channel: eligibility state with expiry countdown, the
full DNC / consent / suppression reason path, the approved draft with disclosure
blocks visually distinct from the draft zone, send window, frequency count against
cap, idempotency key, and the human approval control.

**Never allows.** Editing a disclosure block. Sending without a current eligibility
decision — the control disables when it expires and the queue item returns to
Stage 07. Bulk send. Any blocked channel. Queueing a message with an unresolved
merge field.

**Must provide.** A single, always-available opt-out control that suppresses the
entity across every channel immediately, before anything else.

---

## 7. Offer and Contract Workbench

**Shows.** The approved economic envelope with the current values against their
bounds. Template and version lock with the hash. The disclosure checklist with
timing anchors and delivery state. Clause-level diff against the approved template,
classified as filled field, protected change, addition, or removal. The human
approval record. E-sign status. Extracted deadlines on a calendar with owners.

**Never allows.** Editing protected text. Filling an unmapped field. A price above
the approved maximum — the field rejects it rather than warning. Advancing on a
protected-clause difference. Signing, amending, or cancelling from the model path;
those controls are human-only and role-gated.

---

## 8. Buyer Graph and Disposition Board

**Shows.** Buyer records with verification state computed from its elements, not
trusted as a flag. Buy boxes with staleness countdown. Proof-of-funds expiry and
verification method. Liquidity heat map by cell. Recommended matches with reasons
and likely objections. The offer matrix ranked by expected close, with net
proceeds, certainty, deposit, funding, timeline, and retrade risk. Buyer
performance with denominators visible. The backup-buyer queue.

**Never allows.** Presenting an unverified buyer as verified. Ranking by headline
price alone. Any protected-characteristic or proxy input to matching. Marketing as
owner where title was not taken — the control is absent, not disabled.

---

## 9. Transaction Timeline

**Shows.** Title and escrow status. Diligence items with owner, severity, cure cost,
and due date. Funding and deposit milestones. Deadline risk with warning windows.
Settlement statement reconciliation line by line against signed agreements and the
cost categories. The wire verification checklist and lock state. Closing
confirmation.

**Never allows.** Displaying wire or bank details — the platform does not store
them. Approving a settlement from any automated path. Advancing while the wire lock
is engaged. Releasing a lock without the finance owner and a recorded callback to
the registry number.

**Must provide.** A prominent, always-visible lock control and the verified
callback number for the closing partner, so the correct number is the easy one to
reach for.

---

## 10. Audit and Semantic Trace

From any output sentence, number, or decision, the operator traces:

```
output field
  → calculation or model version
  → stage contract section
  → policy and configuration version
  → input artifact
  → source record
  → raw object and hash
  → human approval or override
```

**Shows.** The full chain, with hashes rendered as readable links. Every state
transition with its trigger, actor, and reason codes. Every model and tool call
with cost. Every approval and override. The audit hash chain with a gap indicator.

**Never allows.** Editing or deleting an audit record — the database rejects it,
and the UI does not offer it.

**This surface is the product.** A system whose decisions cannot be traced is not
auditable regardless of how well it performs, and this screen is what makes the
glass-box claim true rather than aspirational.
