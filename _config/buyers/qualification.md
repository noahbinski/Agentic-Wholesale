# Buyer Qualification

Canonical structures: `buy_box_spec.yaml` (what a buy box must contain), `performance_scoring.yaml` (what is measured and what it triggers), `../scoring/buyer_liquidity_model.yaml` (depth thresholds and composite weights).

## Why the buyer system comes first

A wholesaler fails when a signed contract meets no real demand. Build and verify the buyer graph before scaling acquisition, then source only inside cells with proven depth. `buyer_liquidity_model.yaml` enforces this as a filter: `DRY` cells are removed from the sourcing queue, not merely flagged.

## Verified before a buyer receives anything

Every item must be currently true. A buyer failing any one of them is `UNVERIFIED`, does not count toward depth, and cannot receive a disposition package:

- [ ] Legal identity or entity verified, with authorized contacts named.
- [ ] Lawful contact permission recorded per channel — a buyer relationship is not blanket consent.
- [ ] Current structured buy box within `lifecycle.max_age_days_before_stale`.
- [ ] Current proof of funds or financing evidence, verified with the issuer where the method requires it.
- [ ] Assignment / double-close posture recorded. `REFUSES_BOTH` excludes the buyer from wholesale matching.
- [ ] Deposit and close capacity stated, with typical and minimum timelines.
- [ ] Title, funder, and access requirements captured.
- [ ] No active fraud, dispute, or suspension flag.
- [ ] Required buyer disclosures acknowledged for the activated market.

## Buy boxes are structured, never free text

A note that says "SFR in the metro, cash, $150–250k, light rehab" cannot be matched, cannot be expired, and cannot be audited. `buy_box_spec.yaml` defines the required fields. The one free-text field, `known_exclusions`, is advisory and can only narrow a match, never widen one.

## Stated versus observed

Buyers describe wider boxes than they buy. `capture_method: INFERRED_FROM_PAST_PURCHASES` never counts toward verified depth on its own, and `stated_buy_box_only_weight_cap` in the liquidity model prevents a self-described box from producing a `DEEP` rating without observed acquisition, bid, and close behaviour behind it.

## Proof of funds

`SELF_REPORTED_UNVERIFIED` is a recorded state, not evidence. Where a letter is presented, verification means contacting the issuer through independently obtained details — not the phone number printed on the letter. The platform never generates, edits, or vouches for a proof-of-funds document, for the operator or for a buyer.

## Ranking by expected close, not by headline price

The highest bid from an unproven buyer with a soft deposit and a 45-day close is frequently worth less than a slightly lower bid from a buyer who closes in 12 days. `expected_close_ranking` combines net proceeds, performance score, funding confidence, and timeline fit. A backup buyer is required whenever the top match scores below `backup_buyer_required_when_top_score_below`.

## Attribution discipline

`performance_scoring.yaml:attribution_rules` keeps title failures, seller cancellations, and the operator's own underwriting errors out of buyer metrics. Every attribution traces to a Stage 18 postmortem reason code, and a disputed attribution is excluded pending review rather than assigned to the more convenient party.

## Suspension is immediate and human-reversed

Requests for fabricated funding documents, altered paperwork, undisclosed fees, unauthorized access, or settlement funds routed outside the closing agent suspend the buyer immediately. Reinstatement requires the disposition lead and principal, a written explanation, corrected evidence, and a probation condition.

## Non-discrimination

Buyer selection is an economic decision. No protected characteristic or proxy may influence which buyers are contacted, ranked, or selected, and no marketing may steer. See `../signals/prohibited_features.md`.
