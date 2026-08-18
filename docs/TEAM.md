# Lean Team and Accountability

## Minimum operating group

| Role | Owns | Fractional? |
|---|---|---|
| Principal / operator | Binding authority: market activation, final offer approval, signing, buyer selection, money-movement approval | No |
| Acquisitions lead | Underwriting approval, comp exceptions, offer strategy, negotiation within the envelope | No |
| Disposition / buyer-liquidity lead | Buyer graph, disposition plans, buyer selection recommendations | Can combine with acquisitions early |
| Transaction coordinator | Deadlines, diligence register, document collection, title coordination | Yes |
| Real-estate counsel, per market | Legal determinations, policy pack certification, template and clause approval, escalations | Yes, external |
| Title / closing professional | Title, escrow, settlement, closing | External |
| Product / backend engineer | Platform, integrations, workflow | No, during build |
| Data / underwriting engineer or analyst | Adapters, normalization, calculations, calibration, fixtures | Can combine with the above early |
| Compliance owner | Policy packs, disclosure determinations, fair-housing monitoring, data-subject requests, exceptions | Yes, but a distinct identity |
| Security / finance owner | Access reviews, credential rotation, incident response, wire verification, settlement approval | Yes, but a distinct identity |

## A single founder wearing several hats

Common and workable. What is **not** workable is collapsing the separation of
duties. For each enforced pair, either a second identity holds one side, or a
documented and logged compensating control exists:

| Must be separate | Minimum compensating control if one person holds both |
|---|---|
| Approve an offer / sign the contract | Counsel or a named advisor reviews and records approval before signature |
| Activate a market / certify its legal posture | External counsel holds certification; the principal cannot self-certify |
| Enable a data source / accept its risk | External counsel or a named advisor records the risk acceptance |
| Prepare a settlement / approve a wire | The closing agent's own two-person control, plus a recorded callback by the principal |
| Change a policy / approve that change | A 24-hour delay and a written rationale, reviewed at the next compliance review |
| Verify a buyer / select that buyer | Verification evidence attached and reviewable; issuer verification recorded |

`market_activations.separation_of_duties_on_activation` enforces one of these at
the database level. The rest are procedural, which means they need to be written
down and reviewed — not remembered.

## RACI by decision

`A` = accountable (one only) · `R` = responsible · `C` = consulted · `I` = informed

| Decision | Principal | Acq lead | Dispo lead | TC | Compliance | Security/Finance | Counsel | Title |
|---|---|---|---|---|---|---|---|---|
| Activate a market | A | C | C | I | R | I | R | C |
| Suspend a market | A | I | I | I | R | R | C | I |
| Certify a policy pack | I | I | I | I | A | I | R | C |
| Enable a data source | A | C | I | I | R | C | C | — |
| Accept source risk | A | I | I | I | R | I | C | — |
| Approve underwriting | C | A | C | I | I | I | — | — |
| Approve a comp exception | I | A | I | I | I | I | — | — |
| Decide contact eligibility | I | C | — | — | A | I | C | — |
| Approve first contact | A | R | — | — | C | I | — | — |
| Approve an offer | A | R | C | I | C | I | C | — |
| Sign a contract | A | C | I | I | C | I | R | I |
| Approve a disposition plan | C | C | A | I | C | I | — | — |
| Select a buyer | A | C | R | I | I | I | — | — |
| Approve a settlement | A | I | I | R | I | R | C | R |
| Release a wire lock | A | — | — | I | I | R | — | C |
| Change a policy or model | C | C | C | I | A | C | C | — |
| Close a postmortem | I | C | C | C | A | I | — | — |

## Escalation

| Situation | Goes to | Timing |
|---|---|---|
| Any legal question, ambiguity, or seller request for advice | Counsel | Before the next communication |
| Capacity, coercion, or vulnerability concern | Principal and counsel | Immediately; no reply drafted |
| Wire anomaly or instruction change | Finance owner and principal | Immediately; transaction locked first |
| Suspected fraud from a counterparty | Principal, compliance, counsel | Immediately |
| Compliance defect | Compliance owner and principal | Immediately; incident opened |
| Security incident | Security owner and principal | Immediately; contain first |
| Source terms change | Source owner and counsel | Before the next run |
| Title defect affecting economics | Transaction lead, counsel, title | Before the next deadline |
| Buyer failure threatening a closing date | Disposition lead and principal | Same day |

## What no role may delegate to the system

Activating a market. Certifying legal posture. Accepting source risk. Approving an
offer. Signing, amending, or cancelling. Selecting a buyer. Approving a settlement.
Releasing a wire lock. Deciding a disclosure does not apply. Overriding a hard gate.

These are not configuration choices. The capabilities are absent from the agent's
tool surface — see `orchestration/tool_allowlist.yaml:never_granted`.

## Onboarding

Before independent operation, every person who touches sourcing, outreach, offers,
or disposition completes: fair-housing training; the market pack's disclosure and
advertising rules; the wire-fraud drill, including that **no one is ever penalized
for slowing a closing to verify**; the opt-out procedure; and the escalation list
above. Completion is recorded, and refreshed at least annually.
