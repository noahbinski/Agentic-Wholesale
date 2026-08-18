# Stage 17 — Assignment/Double-Close and Transaction Coordination: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/security/wire_and_settlement_controls.md`
- `_config/underwriting/transaction_costs.yaml` — reconciliation categories
- `shared/schemas/settlement_reconciliation.schema.json`
- `shared/runbooks/wire_fraud.md`

## What belongs here

The verified contact registry for closing partners, settlement reconciliation
history, and variance analysis by cost category.

## Stage-local aids

**The callback number never comes from the message.** It comes from the verified
contact registry, obtained independently from a licensing registry, an underwriter
directory, or the firm's published line reached through a search.

**Any wire change locks the transaction.** Locked means no funds move, no
confirmation is sent, no acknowledgement is given, and the workflow does not
advance. Only the finance owner releases it, after a callback to the registry
number confirms with a known individual.

**Frequently they did not send it.** Ask directly.

**Two people, always,** for any outgoing wire or funds release — the preparer and
the finance owner, as separate identities.

**The platform reconciles and flags. A human approves.** No figure the model
produces is authoritative, and it never approves a settlement statement.

**Assignment and double close are separate deterministic branches** with different
document sets, cost stacks, and timing. They are not variants of each other.
