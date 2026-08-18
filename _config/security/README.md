# Security, Privacy, and Financial Controls

| File | Covers |
|---|---|
| `access_control.md` | Authentication, authorization scopes, separation of duties, data-layer enforcement, environments, model/tool boundary, review and offboarding |
| `pii_retention.md` | Data classification, minimization at the adapter, retention implementation, legal hold, model exposure, access logging |
| `document_integrity.md` | Versioning, immutability, signature trails, approval binding, inbound documents, proof of funds |
| `wire_and_settlement_controls.md` | Verified contact registry, change lock, callback verification, two-person rule, settlement reconciliation |

Legal obligations live in `../compliance/`. These files are how the platform implements them.

## The four rules that matter most

1. **The platform never moves money and never touches wire instructions.** Not generated, not modified, not transmitted, not stored, not in model context.
2. **Separation of duties is real, including for a solo operator.** Approving and signing, enabling and risk-accepting, preparing and wiring — each pair needs two identities or a documented, logged compensating control.
3. **Minimization happens at the adapter,** before canonical storage. A field with no declared purpose never lands.
4. **Every external action is logged, hashed, and traceable** to the policy version, the approval, and the human who authorized it.

## Incident posture

A control failure is an incident with a record, an owner, and a closeout — not a warning that scrolls past. Deletion failures, prohibited data reaching canonical storage, tool calls outside the allowlist, and wire anomalies all open incidents. See `shared/runbooks/security_incident.md`.
