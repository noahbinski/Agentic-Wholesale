# Prohibited Features — Fair Housing and Vulnerability

This policy binds every stage that selects, ranks, prices, routes, or targets: signal extraction, deal scoring, buyer liquidity, contact eligibility, outreach planning, buyer matching, and disposition. It is enforced by `engine/`, tested in `tests/`, and reviewed at every model or feature change.

## Never an input

Do not use, infer, derive, or store as a decision input:

- race, color, or perceived ethnicity;
- national origin, ancestry, immigration status, or primary language;
- religion or religious observance;
- sex, gender identity, sexual orientation, or pregnancy;
- familial status, presence or number of children, marital status;
- disability, health condition, mental capacity, medical history, or use of assistive equipment;
- age, other than a property's year built or a legally required capacity check;
- source of income where protected, or receipt of public assistance;
- veteran or military status where protected.

This applies to selecting leads, ranking sellers, setting or adjusting price, choosing an outreach channel or script, routing to an operator, selecting buyers, and deciding who receives an offer.

## Proxies are also prohibited

A feature is prohibited when it functions as a stand-in for a protected class, whatever its label:

- neighborhood or ZIP-level racial, ethnic, religious, or national-origin composition;
- census tract demographic variables, diversity indices, or "area profile" scores from a vendor;
- surname, given-name, or language-of-name classification;
- school-district demographic composition (as distinct from documented resale-value evidence);
- proximity to places of worship, cultural institutions, or community centers used as a targeting variable;
- "neighborhood quality", "area desirability", or "transitional area" scores whose construction the operator cannot inspect;
- household composition inferred from photos, social media, or public posts;
- disability or health inference from photos (ramps, grab bars, medical equipment), obituaries, or remarks;
- vendor-supplied "distress", "life event", or "vulnerability" scores whose feature list is undisclosed.

**Rule of thumb:** if the operator cannot enumerate exactly what goes into a score, it cannot be used as a targeting or pricing feature. Vendor opacity is not a defense.

## What is permitted

Neutral, documented, property-economic and legal criteria applied consistently across the activated footprint:

- geographic boundaries drawn from the approved market configuration and stated in business terms (title practice, closing partner coverage, comp density, buyer demand, travel time, county recording practice);
- property physical facts: type, size, beds, baths, lot, year built, condition;
- listing dynamics: days on market, price changes, status history;
- recorded public-record facts: liens, taxes, permits, code cases, instruments;
- verified buyer demand in the specific buy-box cell;
- underwriting economics and confidence;
- legal and contractual constraints from the market pack.

Every geographic strategy must have a written, neutral business rationale recorded in the market pack, not merely an absence of prohibited variables.

## Monitoring for disparate targeting

Neutral inputs can still produce a skewed pattern. The system therefore:

1. records the geographic and property distribution of sourced, contacted, offered, and contracted deals;
2. reviews that distribution at least quarterly and at every material change to sourcing filters or score weights;
3. requires a documented business justification when the footprint is materially narrower than the activated market;
4. treats an unexplained concentration as a compliance finding for Stage 18, not as a performance result;
5. retains the review record with the reviewing owner and date.

Monitoring is an obligation of the operator and compliance owner. The model may prepare the distribution report; it may not conclude that a pattern is acceptable.

## Vulnerability and distressed sellers

Distress signals (pre-foreclosure, tax delinquency, probate, code enforcement) determine **which protections apply**, never **how much pressure to apply**. Under `_config/signals/signal_taxonomy.yaml:distress_overlay.prohibited_uses`, the system may not manufacture urgency, imply legal or financial advice, target perceived vulnerability, or optimize scripts for distressed response rates.

Elderly, disabled, confused, or coerced-seeming sellers, and any seller who asks for legal advice, route to a human immediately and to counsel where the market pack requires it. The model does not assess capacity.

## Advertising and disposition

Buyer-facing marketing describes the property and the interest being sold. It may not state or imply a preference, limitation, or discrimination based on any protected characteristic, and it may not describe the neighborhood in terms that function as a demographic signal. Disposition targeting selects buyers on verified economics and closing performance only.

## Enforcement

A feature that resolves to a prohibited attribute or proxy is a **build-blocking defect**, not a tuning decision. It is removed, the affected model version is withdrawn, prior decisions in scope are reviewed, and the finding is recorded as a compliance event. `tests/` includes fixtures that fail the build if a prohibited feature reaches a scoring or targeting path.

This policy does not replace counsel review of the activated market's fair-housing, advertising, and consumer-protection obligations.
