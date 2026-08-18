# Runbook — Buyer Failure or Retrade

## Trigger

The selected buyer requests a price or term reduction after acceptance, misses a deposit, fails funding verification, goes unresponsive, or terminates.

## Immediate

1. Record the event against the buyer with its date, amount, and stated reason. This feeds `_config/buyers/performance_scoring.yaml`.
2. Check the contract timeline. How many days remain, and which deadlines are now at risk?
3. Activate the backup buyer if one exists and is still verified. Backups exist for exactly this.
4. Notify the disposition lead and the principal. If the closing date is threatened, notify title and the seller-side per the communication plan — factually, without speculating about the buyer.

## Assess the retrade

Distinguish two cases, because the correct response differs:

**Legitimate new information** — the buyer discovered a real material issue the diligence packet did not disclose. Verify it independently. If real, the underwriting was wrong; the fee should absorb it or the deal should be renegotiated with the seller. Record it as a diligence gap.

**Opportunistic** — no new information, timed for maximum leverage near a deadline. Check the buyer's `retrade_rate` and `mean_retrade_percent` history. A pattern is the answer.

Never conceal a real defect to preserve a price. Never concede an opportunistic retrade merely because the deadline is close, if a backup exists.

## Decide

Compare, on net proceeds and probability of closing: accept the reduced terms; hold firm and risk termination; switch to the backup; extend; or terminate and remarket. The model prepares the comparison. The disposition lead and principal decide.

## If the buyer fails outright

1. Determine whether their deposit is at risk under the assignment or B–C agreement, and what the closing agent requires to release it.
2. Move to the backup, or re-open disposition with the remaining timeline stated honestly to new buyers.
3. Reassess whether the seller-side contract needs an extension, and negotiate one before it lapses rather than after.
4. If no path closes, terminate deliberately through the contract's mechanism, with counsel where the consequences are unclear.

## Attribution

Per `performance_scoring.yaml:attribution_rules`, a failure caused by title, the seller, or the operator's own error is excluded from the buyer's metrics. Attribution requires a Stage 18 reason code; a disputed attribution is excluded pending review rather than assigned to the convenient party.

## Buyer consequences

Deterministic, from the action thresholds: require verified deposit before exclusivity; flag retrade risk and mandate a backup; price expected retrade into ranking; demote to backup only. Requests for fabricated documents, altered paperwork, undisclosed fees, or funds routed outside the closing agent trigger immediate suspension.

## Closeout

Record the event, the response, the economic impact, and the final outcome. Recurring retrades in one buy-box cell suggest the underwriting or the packet is systematically off — a Stage 18 change proposal, not a buyer problem.
