# Runbook — Missed or At-Risk Contract Deadline

## Trigger

A deadline in the register is past due, or a durable timer fires inside its warning window with the obligation unsatisfied.

## Immediate

1. Freeze automated advancement for the deal. Do not let a workflow proceed past an unsatisfied deadline.
2. Identify the exact clause the deadline derives from, and whether time is of the essence.
3. Determine the consequence: option to terminate, loss of earnest money, waiver of a contingency, automatic extension, or default.
4. Notify the transaction lead and the principal. A missed hard deadline is escalated, never absorbed quietly.
5. Where the miss affects the counterparty's rights, involve counsel before any communication.

## Assess

- Is it actually missed, or is the register wrong? Recompute from the effective date and every amendment.
- Was performance tendered and refused, or documented elsewhere?
- Does an addendum or a course of dealing modify the date? Counsel decides; the model may only flag.
- Does a statutory cancellation or rescission period interact with it?
- What is the economic exposure — earnest money, cure cost, lost fee, buyer-side consequences?

## Respond

- Any extension, waiver, or amendment is a human act on an approved form. The model never drafts one.
- Where the operator benefits from the deadline, decide deliberately whether to enforce, extend, or renegotiate.
- Where the counterparty benefits, do not rely on their inattention. Assume it will be enforced.
- Update the register, downstream deadlines, and the disposition plan. Recompute derived dates rather than editing one field.
- If the miss makes the deal nonviable, move to `CANCELLED` through the normal path with reason codes, not by abandoning it.

## Prevent

Every deadline gets a durable timer, a named owner role, and a warning window sized to the action required — not a fixed 24 hours for everything. Derived deadlines recompute on every amendment. A deadline with no owner is a defect in the contract manifest.

## Closeout

Record cause, exposure, resolution, and whether the register or the warning window was wrong. Repeated misses on the same deadline type route to Stage 18 as a change proposal against the deadline derivation or the timer policy, not as a reminder to try harder.
