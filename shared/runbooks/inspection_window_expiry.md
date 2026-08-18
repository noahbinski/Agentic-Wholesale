# Runbook — Inspection Window Closing With No Assignee

## Trigger

A contract is inside its inspection contingency, the window closes within `_config/contracts/deal_terms.yaml:inspection_contingency.auto_flag_days_before_expiry`, and no executed assignment with a posted non-refundable deposit exists.

This is the highest-frequency way a wholesale deal turns into a liability. Up to the deadline the contract is cancellable and the exposure is the earnest money. After it, the contract is a live obligation to purchase.

## Immediate

1. Confirm the deadline from the effective date and every amendment. Recompute it; do not read a cached field.
2. Confirm assignment state directly from the title partner: an executed assignment is not the same as an interested buyer, and a promised deposit is not a posted one.
3. Set the decision deadline at `cancellation_notice_lead_days` before expiry. Notice has to be delivered before the window closes, not decided then.
4. Notify the disposition lead and the principal. This decision is theirs.

## Assess

- Is there a buyer at any price the contract supports? Re-run the offer rule against the current price. A deal that no longer clears the buyer pressure test will not be rescued by more marketing.
- Was the deal marketed on the day it was signed, or did marketing start late? The answer changes the closeout, not this decision.
- Is the gap price or product? A price gap can be renegotiated with the seller; a product gap — wrong submarket, wrong price band, no verified buyers in the cell — cannot be closed in the days remaining.
- Is a double close available and funded? Transactional funding costs are in `_config/underwriting/exit_models.yaml:wholesaler.double_close_additional_costs` and they change whether it is worth doing.
- What is actually at stake: earnest money at risk, any deposit taken from a buyer, reputational exposure with the seller and the listing agent.

## Respond

Choose one, deliberately, before the notice deadline:

- **Cancel.** File the cancellation notice on the approved form inside the window. This is the default when no assignee is secured, and it is a success, not a failure — the contingency existed for exactly this.
- **Extend.** Request an extension from the seller. A human act on an approved form; the model never drafts one. An extension that is requested but not executed is not an extension.
- **Renegotiate.** Where the block is price, take a revised number back to the seller. It goes through the normal offer path with its own approval, not as an edit to the existing contract.
- **Close on it.** Only with the principal's explicit decision and verified funding. Never as a consequence of a deadline passing unattended.

Never let the window lapse by inaction. An unmade decision here is the one outcome with no upside.

## Prevent

- Disposition marketing begins on the day the contract is signed, not when a buyer is sought.
- The window is registered as a durable deadline with the same treatment as any other, per `missed_deadline.md`.
- A deal whose buy-box cell had no verified buyers should not have reached contract. Repeated arrivals here point at the liquidity gate, not at the disposition effort.

## Closeout

Record the outcome, the exposure, how many days of the window were used before marketing began, and whether the cell had verified buyers at contract time. Route a pattern of cancellations in the same cell to Stage 18 as a change proposal against the buy-box or the sourcing filter — not as a note to market harder.
