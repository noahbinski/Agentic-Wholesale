# Deal State Machine

States are declared in `statuses.md`. This file defines the **legal transitions**. Transitions are deterministic and permissioned; the model cannot write state.

## Main path

```
NEW
 → SOURCED               Stage 01 promoted a source record
 → NORMALIZED            Stage 02 resolved canonical identity
 → ENRICHED              Stage 03 added property/ownership/contact candidates
 → SCREENED              Stage 04 produced a signal assessment
 → UNDERWRITTEN_PRELIM   Stage 05 produced ranged economics
 → CONTACT_ELIGIBLE      Stage 07 issued an eligible decision   [| BLOCKED]
 → OUTREACH_APPROVED     Stage 08 draft approved by a human
 → ENGAGED               Stage 09 recorded a substantive two-way exchange
 → VERIFIED              Stage 10 verified authority and property facts
 → UNDERWRITTEN_FINAL    Stage 11 produced approved economics
 → OFFER_APPROVED        Stage 12 human approved price, terms, and document hash
 → OFFERED               Offer delivered and receipted
 → CONTRACTED            Stage 13 validated an executed contract
 → DUE_DILIGENCE         Stage 14 opened title and the diligence register
 → DISPOSITION           Stage 15/16 approved marketing to verified buyers
 → CLOSING               Stage 17 buyer selected, closing coordination active
 → CLOSED                Stage 18 reconciled
```

Deal scoring (Stage 06) runs at `UNDERWRITTEN_PRELIM` and again at `UNDERWRITTEN_FINAL`. It sets queue priority; it is not a state.

## Terminal and side states

| State | Meaning | Reachable from |
|---|---|---|
| `REJECTED` | Failed a hard gate or an economic floor | Any state up to `CONTRACTED` |
| `DO_NOT_CONTACT` | Entity suppressed. Overrides everything. | Any state |
| `NO_AUTHORITY` | Signer authority unresolvable | `ENGAGED` … `CONTRACTED` |
| `WITHDRAWN` | Counterparty withdrew | `ENGAGED` … `CONTRACTED` |
| `CANCELLED` | Contract terminated | `CONTRACTED` … `CLOSING` |
| `TITLE_FAILED` | Uncurable title or authority defect | `DUE_DILIGENCE` … `CLOSING` |
| `BUYER_FAILED` | Buyer failed to perform | `DISPOSITION`, `CLOSING` |
| `FUNDING_FAILED` | Funding failed | `CLOSING` |
| `COMPLIANCE_HOLD` | Policy, source-rights, or eligibility failure | Any state |
| `LEGAL_REVIEW` | Escalated to counsel | Any state |
| `QUARANTINED` | Contributing source batch quarantined | `SOURCED` … `SCREENED` |
| `SOURCE_HOLD` | Transient source freshness problem | `SOURCED` … `UNDERWRITTEN_PRELIM` |
| `MARKET_SUSPENDED` | Market-level dependency lapsed | Any state |

## Rules

**Forward transitions** require: the prior stage returned `completed`; the stage's declared outputs exist and validate; the human gate, where required, has an unexpired approval matching the artifact hash; the market is active and its configuration hash matches.

**`DO_NOT_CONTACT`** is entered immediately on any opt-out, from any state, before any other work. It cannot be exited except by a new, independently verified, affirmative request from that person, recorded with its own consent evidence.

**`COMPLIANCE_HOLD` and `MARKET_SUSPENDED`** freeze the deal in place. The prior state is preserved and restored on release; the deal does not restart, and it does not advance.

**`QUARANTINED`** attaches to the source batch. Every deal whose evidence depends solely on the quarantined batch enters it. Release requires the source owner and re-validation of the affected records.

**Backward transitions** are permitted only where new evidence invalidates a prior result:

| From | To | Trigger |
|---|---|---|
| `UNDERWRITTEN_FINAL` | `VERIFIED` | Material fact changed |
| `OFFER_APPROVED` | `UNDERWRITTEN_FINAL` | Counter outside the envelope |
| `DUE_DILIGENCE` | `CONTRACTED` | Amendment changing terms |
| `DISPOSITION` | `DUE_DILIGENCE` | New material diligence item |
| `CLOSING` | `DISPOSITION` | Selected buyer failed; backup engaged |
| Any | `SCREENED` | Contributing source batch re-validated after quarantine |

A backward transition invalidates every approval downstream of the target state and writes an audit event with its reason code.

**Skipping is prohibited.** There is no path from `SCREENED` to `OFFERED`, and no configuration that creates one.

## What the model may do

Propose a transition with evidence. Explain why a transition is or is not warranted. Prepare the artifact a transition requires.

## What the model may never do

Write a state. Skip a state. Re-enter a state to clear a hold. Exit `DO_NOT_CONTACT`, `COMPLIANCE_HOLD`, `MARKET_SUSPENDED`, or `QUARANTINED`. Advance past a pending human gate. Treat an expired approval as current.

## Audit

Every transition records: from-state, to-state, trigger, stage, run ID, artifact hashes, policy and configuration versions, approval ID where applicable, reason codes, actor identity, and timestamp. The audit ledger is append-only, and the full state history for any deal is replayable from it.
