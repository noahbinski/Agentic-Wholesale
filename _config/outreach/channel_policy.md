# Channel Policy Router

The send adapter is the last deterministic gate before an external action. It is a mechanism, not a judgment: it accepts a request only when every required token is present, current, and internally consistent. It never evaluates whether contact is *appropriate* — Stage 07 did that, and its decision is an input here.

## Required on every send request

A send request missing any field is rejected with a reason code. There is no partial acceptance and no operator flag that skips a field.

| Field | Meaning |
|---|---|
| `market_certification_id` | The activated market pack, currently in date |
| `market_configuration_sha256` | Must match the active activation record |
| `eligibility_decision_id` | Stage 07 decision for this exact contact **and** channel |
| `eligibility_expires_at` | Must be in the future at send time, not at queue time |
| `suppression_snapshot_id` | DNC, internal opt-out, and entity suppression state, freshly read |
| `consent_evidence_id` | Consent or documented exception, where the channel requires one |
| `template_id` + `template_version` | Approved template from `templates/` |
| `draft_sha256` | Hash of the exact rendered body being sent |
| `human_approval_id` | Where the approval matrix requires one |
| `send_window` | Permitted local window for the recipient's location |
| `idempotency_key` | `org + campaign/action + contact + channel + draft_sha256` |
| `disclosure_block_ids` | Required disclosure and opt-out content actually present in the body |

## Re-check at send time, not at queue time

Eligibility, suppression, consent, ownership, and policy versions are read again immediately before dispatch. A queued message whose eligibility expired, whose recipient opted out, or whose policy pack lapsed between approval and dispatch is dropped and returned to Stage 07 — never sent on the strength of a stale token.

## Default deny

A new channel, a new campaign type, a new template, a new market, or a new recipient category starts `blocked`. Enabling requires an explicit entry in the activated market pack's outreach policy plus the approvals in `../approval_matrix.md`. Absence of a rule is never permission.

## Channel defaults

These are platform-wide floors. A market pack may only tighten them.

| Channel | Default | Notes |
|---|---|---|
| Manual outbound call by a human operator | Allowed after eligibility, within windows and frequency caps | Live human only; still subject to DNC, state rules, and recording law |
| Voicemail left manually by a human | Allowed on the same basis as the call | Not ringless voicemail |
| Individually composed email to a listing agent or business contact | Allowed after eligibility | Truthful headers, identity, role, physical address, working opt-out |
| Individually composed email to a consumer owner | Allowed only where the market pack permits | Same requirements, plus distress overlay checks |
| Physical mail | Allowed where the market pack permits | Suppression and frequency caps still apply |
| SMS / MMS | **Blocked by default** | Requires explicit market/channel approval and a documented consent basis |
| Automated or bulk text campaign | **Blocked** | Requires legal review and explicit approval; not an MVP capability |
| Ringless voicemail | **Blocked** | |
| Predictive or auto-dialer | **Blocked** | |
| AI, artificial, or prerecorded voice | **Blocked** | Requires the specific consent or exemption and explicit principal + counsel approval |
| Third-party or vendor-sent bulk campaign | **Blocked** | Sending responsibility cannot be outsourced |

## Frequency and windows

Per-contact and per-entity frequency caps come from the market pack. The router enforces both: three attempts to three numbers belonging to one household is three contacts with that entity, not three independent channels. Send windows are computed from the recipient's location, not the operator's.

## Opt-out is instantaneous and global

An opt-out received on any channel suppresses the entity across every channel before any other work proceeds, including work already queued. Confirmation of an opt-out is itself sent only where doing so is permitted, using the approved confirmation template. Suppression records are retained as required even after contact details are minimized.

## Identity and role

Every outbound message states who the operator is and that they act as a principal buyer / wholesaler, using the language approved in `../identity.md` and the market pack. No spoofed caller ID, no implication of ownership, brokerage, licensure, agency, or committed funding that does not exist.

## Idempotency

The key is deterministic and includes the draft hash. A retry after a provider timeout resolves to the same key and cannot double-send. A changed draft produces a new key, which correctly requires a fresh approval.

## Disposition and buyer-side sends

Buyer-facing sends route through the same adapter with the same required fields. A buyer relationship is not blanket consent, and disposition marketing carries its own required disclosures about the interest being sold.
