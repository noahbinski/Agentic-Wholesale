# Runbook — Market Suspension and Reactivation

## Triggers

Automatic suspension on any of:

- policy pack past its `review_by`, or `certification.json` invalid;
- required license or registration missing, expired, suspended, or unverified;
- counsel certification withdrawn or lapsed;
- title or closing partner lost, or their structure confirmation expired;
- verified-buyer depth falling below the activation threshold;
- a critical source disabled with no approved fallback;
- source terms changed such that a critical purpose is no longer permitted;
- statutory or regulatory change affecting the operating posture;
- an unresolved local overlay for an in-footprint geography;
- the target-market configuration hash no longer matching the activation record;
- a material Actor, pricing, schema, or cost change that breaks the approved source plan.

Manual suspension by the principal, compliance owner, security owner, or source owner is always available and needs no justification to take effect.

## What suspension does

`MARKET_SUSPENDED` freezes the market. Deals hold at their current state with the prior state preserved.

**Stops immediately:** new source runs; new outreach, including queued and approved sends; new offers; new contracts; new disposition marketing; new buyer solicitation.

**Continues, because stopping would cause harm:** deadline tracking and timers on executed contracts; title and diligence work in flight; closing coordination on contracts already executed; opt-out and suppression processing; retention and deletion obligations; audit logging.

An executed contract is a legal obligation. Suspension does not abandon it — it stops new commitments while existing ones are honored or deliberately unwound with counsel.

## Immediate steps

1. Set the market status and record the trigger with its reason code.
2. Cancel every queued external action that has not executed.
3. Notify the principal, compliance owner, and every operator with an in-flight deal.
4. Inventory deals in flight, grouped by state, with exposure: earnest money at risk, deadlines running, buyers committed, disposition promises made.
5. For each in-flight deal, decide with counsel: honor, renegotiate, extend, or unwind.
6. Where the trigger has consumer-facing implications — a missing registration, a defective disclosure — get counsel's direction on notification before communicating anything.

## Reactivation

Suspension does not expire. Reactivation requires:

1. The trigger resolved, with evidence: the renewed credential verified with its issuing authority, the re-certified pack, the new partner's written structure confirmation, the restored buyer depth.
2. Stage 00 re-run against the current configuration.
3. Every activation dependency re-verified — not just the one that failed.
4. Regression tests passing: market pack, source contract, underwriting, compliance.
5. A new activation record with a new hash, signed by the principal and the compliance owner.
6. Frozen deals released to their preserved prior state, each re-checked against the new configuration hash.

A deal whose economics or compliance posture changed under the new configuration is re-underwritten or re-evaluated, not resumed on stale approvals.

## Closeout

Record trigger, duration, deals affected, exposure realized, decisions made, and reactivation evidence. A trigger that was foreseeable — a credential expiring on a known date, a review date passing — is a Stage 18 change proposal against the monitoring and warning-window policy.
