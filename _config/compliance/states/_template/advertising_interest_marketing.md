# Advertising and Interest Marketing

The distinction this file exists to enforce: where the operator does not hold title, it markets **a contractual or equitable interest in a purchase contract**, not the real property. Advertising the property as though owned can constitute unlicensed brokerage and misrepresentation.

## Threshold determinations

- Does this jurisdiction permit marketing an equitable or contractual interest without a license:
- What exact language must accompany such marketing:
- What conduct converts interest marketing into brokerage of the property:
- Does advertising to a private buyer list differ from public advertising:
- Are there restrictions on advertising before the contract is executed:
- Are there restrictions on advertising during a seller cancellation window:
- Do MLS rules, brokerage agreements, or listing agreements restrict what may be republished:

Citation:
Effective date:
Counsel determination:

## Required language

| Context | Required language | Block ID | Placement | Citation |
|---|---|---|---|---|
| Public advertising of the interest | | | | |
| Private buyer-list distribution | | | | |
| Signage | | | | |
| Social media | | | | |
| Email to buyers | | | | |
| Any communication mentioning a specific property | | | | |

Rendered verbatim from `attorney_approved_templates/`. Never paraphrased, abbreviated, or moved to a footer, link, image, or collapsed section.

## Prohibited claims

Baseline prohibitions, enforced platform-wide. Add jurisdiction-specific items below.

- Stating or implying ownership of a property to which the operator does not hold title.
- Stating or implying a license, agency, brokerage relationship, or authority to represent the seller.
- "For sale by owner" or equivalent, where the operator is not the owner.
- Representing the property is listed with the operator.
- Any proof-of-funds, cash-position, or funding claim not verified and current.
- Guarantees of purchase, closing, price, timeline, or profit.
- ARV, rent, or return figures presented as the operator's assurance rather than the buyer's own analysis.
- Manufactured urgency, deadlines, competing-offer claims, or scarcity that does not exist.
- Any preference, limitation, or discrimination based on a protected characteristic, or a neighborhood description that functions as a demographic signal. See `../../federal/fair_housing.md`.
- Jurisdiction-specific:

## Media rights

- Photographs and creative descriptions from conditional-tier scraped sources are dropped before canonical storage and can never reach marketing materials.
- MLS-originated photos and remarks are subject to the MLS and brokerage agreements. Portal availability is not a license.
- Images used in disposition marketing must be the operator's own, the seller's with recorded written permission, or licensed — each with a rights record attached. The renderer refuses any asset without one.
- Do not recreate a restricted description by paraphrasing it.

## Channel-specific rules

| Channel | Permitted? | Required language | Restrictions | Citation |
|---|---|---|---|---|
| Public website | | | | |
| Social media | | | | |
| Paid advertising | | | | |
| Buyer email list | | | | |
| Investor groups / forums | | | | |
| Physical signage | | | | |
| MLS or brokerage channels | | | | |
| Third-party wholesale marketplaces | | | | |

Paid-channel audience targeting, exclusion, and lookalike construction are subject to fair-housing review before any campaign runs.

## Timing

- Earliest point at which the interest may be marketed:
- Does an executed contract permit marketing, or is separate seller consent required:
- Must marketing pause during a cancellation or rescission window:
- Must marketing cease on contract termination, and how quickly:
- Retention requirements for advertising records:

## Runtime enforcement

Before any disposition render, the engine verifies:

- an executed contract is in force and its marketing rights permit this distribution;
- title status is correctly represented;
- required language blocks are present, byte-exact, and correctly placed;
- no prohibited claim appears (deterministic scan plus human approval);
- every image carries a rights record;
- no cancellation window blocks marketing;
- fair-housing targeting review is recorded for paid channels.

Any failure blocks the render. There is no operator override on required language or on the ownership representation.

## Unresolved questions

