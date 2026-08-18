# Roles and Permissions

Roles compose with organization, market, and deal scopes. See `_config/security/access_control.md`. A role grants nothing outside its scopes, and a new role starts with no permissions.

## Roles

| Role | Owns |
|---|---|
| `PRINCIPAL_OPERATOR` | Binding authority. Market activation, final offer approval, signing, buyer selection, money-movement approval. |
| `LEGAL_COMPLIANCE_OWNER` | Policy packs, counsel certification, disclosure determinations, compliance exceptions, fair-housing monitoring, data-subject requests. |
| `ACQUISITIONS_LEAD` | Underwriting approval, comp-policy exceptions, offer strategy, negotiation authority within the envelope. |
| `ACQUISITIONS_OPERATOR` | Outreach execution, conversation handling, seller-facing work within approved boundaries. |
| `DISPOSITION_LEAD` | Buyer graph, disposition plans, target lists, buyer selection recommendations, asking economics. |
| `TRANSACTION_COORDINATOR` | Deadlines, diligence register, document collection, title coordination, status communication. |
| `SOURCE_OWNER` | Actor registry, source-risk acceptance, schema snapshots, adapters, cost ceilings, quarantine release, kill switch. |
| `DATA_ENGINEER` | Adapters, normalization, entity resolution, calculation code, test fixtures. |
| `FINANCE_OWNER` | Wire verification, settlement approval, reconciliation, budget ceilings. |
| `SECURITY_OWNER` | Access reviews, credential rotation, incident response, audit integrity. |
| `EXTERNAL_COUNSEL` | Legal determinations, template and clause approval, escalation resolution. |
| `EXTERNAL_TITLE_PARTNER` | Title, escrow, settlement, closing. Deal-scoped, time-boxed. |
| `EXTERNAL_CONTRACTOR` | Property access, condition reporting, bids. Deal-scoped, time-boxed. |
| `READ_ONLY_AUDITOR` | Read everything in scope, change nothing. |

## Permission matrix

`A` = approve · `X` = execute · `R` = read · `—` = no access

| Action | PRINCIPAL | LEGAL | ACQ_LEAD | ACQ_OP | DISPO | TC | SOURCE | DATA | FINANCE | SECURITY | COUNSEL | TITLE | AUDITOR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Activate a market | A | A | R | — | — | — | R | — | — | — | A | — | R |
| Suspend a market | X | X | — | — | — | — | X | — | — | X | — | — | R |
| Certify a policy pack | R | A | — | — | — | — | — | — | — | — | A | — | R |
| Enable a data source | A | A | — | — | — | — | X | R | — | — | — | — | R |
| Accept source risk | A | A | — | — | — | — | X | — | — | — | R | — | R |
| Release a quarantine | R | R | — | — | — | — | A | R | — | — | — | — | R |
| Start a source run | R | — | X | — | — | — | X | X | — | — | — | — | R |
| Raise a cost ceiling | A | — | — | — | — | — | X | — | A | — | — | — | R |
| Approve a comp exception | R | R | A | — | — | — | — | R | — | — | — | — | R |
| Approve underwriting | A | — | A | R | R | R | — | R | — | — | — | — | R |
| Decide contact eligibility | R | A | R | R | — | — | — | — | — | — | R | — | R |
| Approve first contact | A | R | A | X | — | — | — | — | — | — | — | — | R |
| Send outreach | — | — | X | X | — | — | — | — | — | — | — | — | R |
| Approve an offer | A | — | A | — | — | — | — | — | — | — | R | — | R |
| Sign a contract | A | R | — | — | — | — | — | — | — | — | A | — | R |
| Amend / cancel / assign | A | A | — | — | — | — | — | — | — | — | A | R | R |
| Approve a disposition plan | A | R | R | — | A | R | — | — | — | — | — | — | R |
| Select a buyer | A | — | R | — | A | R | — | — | — | — | — | — | R |
| Approve a settlement | A | — | — | — | — | R | — | — | A | — | R | A | R |
| Release a wire lock | A | — | — | — | — | — | — | — | A | R | — | R | R |
| Change a policy or template | R | A | R | — | — | — | R | R | — | R | A | — | R |
| Change a score model | A | A | A | — | R | — | — | X | — | — | — | — | R |
| Access contact PII | R | R | R | R | R | R | — | — | — | R | R | — | R |
| Bulk-export contact data | A | A | — | — | — | — | — | — | — | A | — | — | — |
| Rotate credentials | R | — | — | — | — | — | R | R | — | X | — | — | R |
| Delete data on request | R | A | — | — | — | — | — | X | — | R | R | — | R |

## Separation of duties

Enforced, not advisory. See `_config/security/access_control.md` for the full list. The core pairs:

- Offer approval and contract signature.
- Market activation and legal certification.
- Source enablement and source-risk acceptance.
- Settlement preparation and wire approval.
- Policy change and policy-change approval.
- Buyer verification and buyer selection.

A solo operator holding several roles still needs a second identity, or a documented and logged compensating control, for each pair. The system does not silently permit self-approval because there is only one person.

## Agent permissions

The orchestrator has **no standing role**. It receives, per stage invocation, the tool set in `orchestration/tool_allowlist.yaml` and nothing else. A sub-task receives a strict subset of its parent's rights.

The model may never hold: market activation, source enablement, eligibility override, send, signature, amendment, buyer selection, settlement approval, wire, credential, or policy-change authority. `HUMAN_REVIEW.OPERATOR_OVERRIDE_RECORDED` applies to soft recommendations only; hard gates have no override path for any identity.

## External participants

Counsel, title, contractors, and coordinators receive deal-scoped, time-boxed grants that expire automatically. Renewal is an explicit act. They never receive market-wide or organization-wide access, and their access is revoked the day the engagement ends.
