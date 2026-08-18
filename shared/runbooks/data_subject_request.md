# Runbook — Data-Subject Request

## Trigger

A request to access, correct, delete, port, opt out of sale or sharing, opt out of targeted advertising, opt out of profiling, or limit use of sensitive data. It arrives in whatever words the person uses, through any channel, and is valid regardless of format.

## Immediate

1. **Apply any stop-contact element right now**, before processing the rest. Follow `opt_out_handling.md`. Never let a deletion request sit in a queue while outreach continues.
2. Log receipt with the exact date and time. The statutory clock starts here.
3. Route to the compliance owner. The model may organize and prepare; it does not decide scope, exemptions, or the response.
4. Acknowledge receipt where the applicable law requires it.

## Verify identity

Verify before acting, at the standard the applicable statute sets. Do not over-collect: verification should not require more personal data than the system already holds. A request from an address already on file for that person is usually sufficient; a request to send data to a new address needs more.

An unverifiable request is not silently ignored — respond explaining what verification is needed.

## Scope the request

Search every system, not just the primary database: PostgreSQL, object storage, search indexes, caches, analytics copies, backups, vendor systems, model call records, message logs, and conversation transcripts. Contact data appears in more places than the schema suggests.

Identify what is in scope and what is exempt. Common exemptions: records needed for a legal obligation, an active transaction, an existing contract, fraud prevention, or the exercise or defense of legal claims. Exemptions are determined by counsel against the applicable statute — never assumed and never applied broadly to avoid work.

## Fulfill

**Access** — deliver the personal data held, the categories, the sources, the purposes, and the recipients, in a usable format. Do not include another person's data.

**Correction** — correct the record and propagate. Where the incorrect value came from a third-party source, note that the source still holds it and, where required, notify the source.

**Deletion** — delete or irreversibly minimize across primary storage, backups, indexes, caches, and analytics; propagate to every vendor that received it and record their confirmation; preserve the evidence chain (object hashes, manifests, provenance pointers) so past decisions stay auditable; **preserve the suppression record**.

**Opt-out of sale/sharing or targeted advertising** — apply immediately, propagate, and honor universal opt-out signals where recognized.

## Respond

Within the statutory deadline, with any permitted extension documented before it is taken. State plainly what was done, what was withheld and on what basis, and how to appeal where an appeal right exists.

## Record

Request, receipt time, verification performed, scope, actions taken per system, vendor propagation confirmations, exemptions applied with their basis, response sent, and any appeal. Retain per the applicable retention rule.

## Prevent

Requests are easier to fulfill when there is less to fulfill. Minimization at the adapter, purpose-bound collection, and short retention are the actual controls. A system that collected only what it needed answers a deletion request in one operation.

## Closeout

Recurring difficulty locating data in a particular system is a Stage 18 change proposal against the data map or the retention implementation.
