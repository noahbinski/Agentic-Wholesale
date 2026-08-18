# Seller Disclosures

Counsel must resolve every determination in `../../../contracts/disclosure_matrix.yaml` for this jurisdiction and record the answers here. The legal text itself goes in `attorney_approved_templates/` as versioned disclosure blocks. This file records **what, when, how, and what it blocks** — never the language.

## Determination table

For each row: `REQUIRED` / `NOT_REQUIRED` / `UNRESOLVED`, with citation, effective date, and counsel initials. `UNRESOLVED` blocks activation.

| Disclosure | Required? | Timing anchor | Form | Signature | Blocks | Block ID | Citation | Effective | Counsel |
|---|---|---|---|---|---|---|---|---|---|
| Wholesaler status | | | | | | | | | |
| Equitable / contractual interest | | | | | | | | | |
| Intent to assign and to profit | | | | | | | | | |
| Registration or license number | | | | | | | | | |
| Seller cancellation / rescission right | | | | | | | | | |
| Owner-occupied specific | | | | | | | | | |
| Distressed seller / foreclosure | | | | | | | | | |
| Home-equity purchase | | | | | | | | | |
| Lead-based paint (pre-1978) | | | | | | | | | |
| Property condition (state form) | | | | | | | | | |
| Agency / non-representation | | | | | | | | | |
| Method of valuation or offer basis | | | | | | | | | |
| Other (list) | | | | | | | | | |

Timing anchors are the named values in `disclosure_matrix.yaml:timing_anchors`. "Before contract execution" and "at contract execution" are different requirements; do not conflate them.

## Delivery and proof

- Permitted delivery methods (in person, mail, email, e-sign):
- Does electronic delivery satisfy the requirement, and under what conditions:
- Is a separate signed document required, or is a contract provision sufficient:
- Must it be a standalone document, or may it be combined:
- Font, size, placement, or conspicuousness requirements:
- Language requirements where the seller's primary language is not English:
- What constitutes proof of delivery:
- Retention period for the executed disclosure:

## Timing mechanics

- Is there a minimum interval between disclosure and execution:
- Does a counteroffer, price change, or amendment re-trigger any disclosure:
- Does a change in the intended exit (assignment to double close) re-trigger anything:
- Does re-disclosure restart a cancellation period:

## Cancellation and rescission

- Does a statutory cancellation or rescission right exist:
- Exact duration and how it is counted (calendar days, business days, from delivery or from execution):
- Method and address for the seller to exercise it:
- Effect on earnest money, on the assignment, and on any disposition already underway:
- Must notice of the right be delivered separately, and in what form:
- Remedies for failure to disclose it:

**Runtime effect:** an active cancellation window is a deadline in the register. Disposition marketing, assignment execution, and closing are gated on it where the jurisdiction requires. The model may never compute a party's rights; it renders the pack's rule and the recorded dates.

## Consequences of failure

- Statutory remedies (rescission, refund, damages, penalties):
- Regulator enforcement exposure:
- Effect on the enforceability of the contract:
- Effect on the assignment:

## Runtime enforcement

- Required set computed per deal from these determinations plus the deal's facts.
- Each required disclosure verified as delivered at the correct anchor, with signature where required, before the gated action.
- Any miss blocks deterministically. There is no model override and no operator "acknowledge and continue".
- Out-of-order delivery is a block, not a warning.
- Delivery, method, timestamp, recipient, block version, and acknowledgement are written to the audit ledger.

## Unresolved questions

