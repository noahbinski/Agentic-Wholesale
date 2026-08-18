# Human Approvals as Workflow Signals

An approval is a first-class state transition, not a checkbox. The workflow blocks on a signal; the signal arrives with a payload; the payload is validated before the workflow advances.

## Anatomy

Per `shared/schemas/approval.schema.json`:

| Field | Why |
|---|---|
| `approval_id` | Referenced by the resulting artifact and audit event |
| `action` | The specific act authorized, from `_config/approval_matrix.md` |
| `artifact_sha256` | **The binding.** The approval covers this exact artifact and no other. |
| `actor_id` + `actor_role` | Who, in what capacity. Checked against the approval matrix. |
| `scope` | Amount and term bounds, market, deal, channel |
| `approved_at` / `expires_at` | Approvals always expire |
| `auth_assurance` | The authentication strength at approval time |
| `comments` | Context, particularly for exceptions |

## The hash binding

`artifact_sha256` is what makes an approval provable. Editing an artifact changes its hash, and the approval no longer matches.

Re-approval is required unless a **documented diff rule** for that artifact type establishes the changed fields are outside the approved scope. Diff rules are narrow and explicit — a cover-note wording change on an offer whose price, terms, and disclosures are byte-identical may qualify; anything touching an economic or legal field never does.

There is no "the change was minor" path. Either a diff rule covers it or the approval is invalid.

## Expiry

Every approval expires. The window is sized to how fast the underlying facts move:

| Approval | Typical window |
|---|---|
| Market activation | Until the policy pack's review date |
| Source enablement | Until the terms review date |
| Contact eligibility | Hours to days; re-verified at send time regardless |
| First contact / draft | Short; the draft hash binds it anyway |
| Offer | Days, and it is void on any counter outside the envelope |
| Comp-policy exception | Void on any input change |
| Settlement / wire release | Single use, minutes to hours |

An expired approval is not a warning. The action is refused.

## Validation before advancing

The workflow checks, in order:

1. The approval exists and is not revoked.
2. `artifact_sha256` matches the current artifact.
3. `expires_at` is in the future **now**, not when the approval was granted.
4. The approver's role is authorized for this action in the approval matrix.
5. Separation of duties holds — the approver is not the preparer where the pair is enforced.
6. The scope covers the actual values: price within bounds, market matching, channel matching.
7. Every policy version named in the scope is still current.

Any failure returns `HUMAN_REVIEW.APPROVAL_EXPIRED` or `HUMAN_REVIEW.APPROVAL_HASH_MISMATCH` and the workflow holds.

## Separation of duties

Enforced at the signal, not by convention. The pairs are in `_config/security/access_control.md`; `market_activations` enforces one of them as a database constraint.

A solo operator still needs a second identity, or a documented and logged compensating control. The system does not silently permit self-approval because there is only one person.

## What an approval cannot do

- **Satisfy a hard gate.** Hard gates have no override path for any role. An approval authorizes an action within policy; it does not waive policy.
- **Be granted by the model.** `request_human_approval` raises a gate. Nothing in the agent's tool surface satisfies one.
- **Be inferred.** Silence, a passed deadline, a prior similar approval, or an operator's general instruction is not an approval.
- **Be reused.** One approval, one artifact hash, one action.
- **Be granted in advance of the artifact.** The hash must exist to be approved.

## Exceptions

A policy exception is an approval with `action: POLICY_EXCEPTION`, naming the exact rule, the deal, the justification, and an expiry. It is scoped to one deal and one rule — never a standing change.

Some rules cannot be excepted at all; each policy file lists them. Those require a version bump with the owning role's sign-off.

Three exceptions against the same rule in one market is evidence the rule is wrong. Stage 18 routes it as a change proposal rather than a fourth exception.

## Revocation

An approval can be revoked before the action executes. Revocation is immediate: queued actions are cancelled, and the workflow returns to the gate. Revocation after execution is not possible — that is an incident, not a revocation.

## Audit

Every approval writes an audit event with the approver, role, authentication assurance, artifact hash, scope, and policy versions. Every artifact produced under an approval names the `approval_id`. From any executed action, the chain back to the human who authorized it is complete.

## Notification

Gates notify the roles authorized to satisfy them, with the artifact, what changed since any prior version, and what specifically to check. A gate that sits unaddressed past its SLA escalates per the stage contract. Deadline-bearing gates escalate earlier, because the deadline does not wait for the approval.
