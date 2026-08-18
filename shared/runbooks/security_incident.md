# Runbook — Security or Control-Failure Incident

## What is an incident

A control failure, not a warning that scrolls past. Any of:

- credential, token, or key exposed or suspected exposed;
- unauthorized access, or access outside an approved scope;
- prohibited data reaching canonical storage or model context — `FINANCIAL`, `SECRET`, or `RESTRICTED_MEDIA`;
- a tool call attempted outside the stage allowlist;
- confirmed prompt injection that reached a decision path;
- contact after suppression;
- a deletion that could not be verified;
- audit-chain gap or sequence discontinuity;
- wire-instruction anomaly (also `wire_fraud.md`);
- vendor breach affecting data the operator supplied;
- any suspected unauthorized data exfiltration.

## Immediate

1. **Contain.** Revoke the credential, disable the integration, lock the transaction, suspend the market — whichever bounds the blast radius. Contain before diagnosing.
2. **Preserve.** Snapshot logs, audit records, model and tool call records, message content, and the relevant object versions before anything is cleaned up.
3. **Notify** the security owner and the principal. Add the compliance owner where personal data is involved, and counsel where notification obligations may attach.
4. **Do not communicate externally** until counsel has directed the content and the recipients.

## Assess

- What was accessed, by whom, when, and through what path.
- Which data classes were involved, and whose data.
- Was it read, copied, exfiltrated, or modified.
- Is it ongoing.
- Which control should have prevented it, and why it did not.
- Whether other tenants, markets, or deals share the exposure.

The audit ledger is the primary evidence. A gap in its sequence is itself a finding of equal severity to the original incident.

## Notification

Breach definitions, deadlines, and recipients come from the applicable statute and the market pack's `privacy_retention_deletion.md`. Counsel determines whether a reportable breach occurred and what must be sent to whom. Do not have a model draft a notification, and do not send one on an assumption.

## Remediate

Rotate every credential in the blast radius, not just the exposed one. Revoke sessions. Close the specific gap. Re-verify access grants. Where data was modified, restore from a verified backup with hash reconciliation and record what changed.

Fix the mechanism, not the instance. A one-off correction that leaves the path open guarantees a repeat.

## Specific responses

**Credential exposure** — rotate immediately, audit everything the credential could reach for the exposure window, check for use from unfamiliar sources, purge it from history and logs.

**Prohibited data in canonical storage** — quarantine the affected records, delete or minimize under counsel direction, fix the adapter or field policy that let it through, backfill the check across prior runs.

**Tool call outside the allowlist** — the call was refused; treat the attempt as signal. Determine whether external content caused it and trace the injection path.

**Prompt injection reaching a decision** — quarantine every artifact derived from the affected content, re-run the stage with the content properly wrapped, and check whether other records from the same source carry the same payload.

**Contact after suppression** — see `opt_out_handling.md`. The propagation gap, not the message, is the incident.

## Closeout

Record: timeline, scope, data classes, root cause, the control that failed, remediation, notifications made, and prevention. Assign an owner and a date to each prevention item, and verify them rather than closing on intent.

Route systemic findings to Stage 18 as change proposals against the specific control, with regression evidence required before the fix is considered done.
