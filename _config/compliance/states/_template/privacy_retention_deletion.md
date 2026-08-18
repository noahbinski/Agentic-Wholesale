# Privacy, Retention, and Deletion — Jurisdiction Overlay

The federal baseline is `../../federal/privacy_and_retention.md`. This file records what this jurisdiction adds. The **shortest** applicable retention and the **strictest** applicable duty always win.

## Applicable law

- Comprehensive state privacy statute? Name, effective date, applicability thresholds:
- Does the operator meet the applicability threshold (revenue, volume, sale/share of data):
- Does the operator "sell" or "share" personal information as those terms are defined:
- Sector-specific statutes (real estate, consumer protection, foreclosure, home-equity purchase):
- Data-breach notification statute, deadline, and notification recipients:
- Any statute restricting the collection or use of public-record data for solicitation:
- Any restriction on obtaining or using contact data for real-estate solicitation:

Citation:
Effective date:
Counsel determination:

## Consumer rights

| Right | Applies? | Response deadline | Verification standard | Exceptions | Citation |
|---|---|---|---|---|---|
| Access / know | | | | | |
| Correction | | | | | |
| Deletion | | | | | |
| Portability | | | | | |
| Opt out of sale or sharing | | | | | |
| Opt out of targeted advertising | | | | | |
| Opt out of profiling / automated decisions | | | | | |
| Limit use of sensitive data | | | | | |
| Non-discrimination for exercising a right | | | | | |
| Appeal of a denial | | | | | |

## Notice obligations

- Is a privacy notice required, and where must it appear:
- Required content and update cadence:
- Notice at or before collection, and how that is satisfied when data comes from a third-party source rather than the consumer:
- "Do not sell or share" link requirement:
- Universal opt-out signal recognition:

## Retention overlay

Record only where this jurisdiction is **shorter or stricter** than the federal baseline.

| Data category | Baseline | This jurisdiction | Governing | Citation |
|---|---|---|---|---|
| Owner contact data | 24 months from last use | | | |
| Unconverted lead data | 12 months | | | |
| Consent and eligibility records | 5 years | | | |
| Recordings and transcripts | Per market pack | | | |
| Executed contracts and disclosures | Per counsel | | | |
| Suppression records | Indefinite, minimized | | | |

## Public-record data

- Restrictions on using assessor, recorder, court, or tax data for solicitation:
- Restrictions on re-publishing or redistributing public-record data:
- Restrictions specific to pre-foreclosure, probate, tax-delinquency, or code-enforcement lists:
- Required disclosures when contacting from such a list:
- Any registration or filing required to use such a list commercially:

This is frequently stricter than the general privacy statute and is a common blind spot.

## Deletion mechanics

- Verification standard before acting on a deletion request:
- Permitted exceptions (legal obligation, transaction completion, fraud prevention, existing contract):
- Deadline and permitted extension:
- Backup and archive treatment:
- Vendor propagation and confirmation requirements:
- Documentation to retain proving deletion occurred:

## Breach notification

- Definition of a reportable breach:
- Notification deadline to individuals and to the regulator:
- Content requirements:
- Attorney-general or agency notification threshold:
- Credit-monitoring or remediation obligation:
- Internal escalation path and who declares a breach:

## Runtime enforcement

- Retention rules load into the deletion scheduler; the shortest applicable period governs per record.
- Data-subject requests route to the compliance owner with the statutory clock started at receipt.
- Any stop-contact element of a request applies immediately, before the rest is processed.
- Deletion runs verify propagation to vendors and write an audit event with rule, count, and verification.
- Suppression records survive deletion of the underlying contact data.
- Evidence chains (object hashes, manifests, provenance pointers) survive so past decisions remain auditable without retaining personal data.
- A deletion failure is an incident, not a warning.

## Unresolved questions

