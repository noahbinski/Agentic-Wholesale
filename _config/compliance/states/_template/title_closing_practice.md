# Title and Closing Practice

Completed with the actual title, escrow, or attorney-closing partner who will handle transactions in this jurisdiction. A partner who has not confirmed the intended structures in writing is not a partner, and the market cannot activate.

## Closing partner of record

- Company / firm:
- Primary closer and contact:
- Attorney-closing state? Which functions require an attorney:
- Coverage: counties served:
- Underwriter(s):
- E&O and fidelity coverage confirmed:
- Written confirmation of the below on file (date):

## Structure acceptance — confirm in writing

| Structure | Accepted? | Conditions | Confirmed by / date |
|---|---|---|---|
| Assignment of contract | | | |
| Assignment with fee disclosed on the settlement statement | | | |
| Assignment with fee paid outside closing | | | |
| Simultaneous / back-to-back double close | | | |
| Funded double close with transactional funding | | | |
| Double close with the same underwriter on both legs | | | |
| Wholesaler as an unrepresented principal buyer | | | |
| Remote or mail-away closing | | | |
| Electronic signature and remote online notarization | | | |

A `no` on the primary exit and its fallback is an activation block.

## Assignment specifics

- Documentation the closer requires (assignment agreement, consent, W-9, entity docs):
- Is seller consent required or customary:
- How and when the assignment fee is paid:
- Fee caps or scrutiny thresholds:
- Handling when the assignee is an entity formed after the A–B contract:
- Handling of the original earnest money on assignment:

## Double-close specifics

- Are simultaneous closings permitted, or is separate funding required:
- Transactional funding sources the closer will work with:
- Seasoning requirements imposed by the closer or underwriter:
- Two full cost stacks — itemize into `../../../underwriting/transaction_costs.yaml`:
- Minimum time between the two legs:
- Are the two settlement statements disclosed to either party:
- Recording sequence and gap risk:

## Earnest money

- Who may hold it (licensed escrow, title, attorney trust). **Never the operator.**
- Delivery deadline and method:
- When it becomes non-refundable:
- Release mechanics on cancellation and on dispute:
- Interest treatment:

## Title process

- Typical turn time for a commitment:
- Standard exceptions in this jurisdiction:
- Common curative issues and typical cure time:
- Survey requirement:
- Payoff and lien-release process:
- Probate, trust, entity, and power-of-attorney authority requirements:
- Municipal lien, code, utility, and HOA estoppel searches:
- Tax certificate process:

## Cost allocation

Populate `../../../underwriting/transaction_costs.yaml:market_overrides` from the partner's actual fee schedule. Record here who customarily pays each item and the confirmation date. Placeholder national defaults may not support a binding offer.

| Item | Customarily paid by | Amount / rate | Confirmed |
|---|---|---|---|
| Owner's title policy | | | |
| Lender's policy | | | |
| Settlement / closing fee | | | |
| Recording | | | |
| Transfer / excise tax | | | |
| Survey | | | |
| Municipal / HOA searches | | | |
| Wire and courier | | | |

## Wire and funds control

- Closer's wire-verification procedure:
- Verified callback number, obtained independently and recorded:
- Whether the closer accepts wire instructions by email:
- Two-person approval on the closer's side:
- Good-funds rules in this jurisdiction:

The platform never generates or alters wire instructions. See `../../../security/wire_and_settlement_controls.md`.

## Runtime enforcement

- A structure the partner has not confirmed cannot be selected as a primary or fallback exit.
- Loss of the partner, or expiry of their confirmation, suspends the market.
- Title opens immediately on contract acceptance; the deadline register schedules commitment receipt, objection, and cure dates.
- Disposition commitments are gated on the diligence stage, not on contract execution alone.
- Settlement figures reconcile to signed agreements and to `transaction_costs.yaml` categories; unexplained variance above the threshold routes to Stage 18.

## Backup partner

- Name and contact:
- Structures confirmed:
- Trigger for switching:

## Unresolved questions

