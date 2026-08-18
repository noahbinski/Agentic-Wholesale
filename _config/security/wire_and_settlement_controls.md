# Wire and Settlement Controls

Real-estate wire fraud is fast, well-targeted, and usually irreversible. These controls assume an attacker already reads the operator's email.

## Absolute prohibitions

The platform, and any model within it, **never**:

- generates, drafts, transcribes, completes, or formats wire instructions;
- modifies existing wire instructions;
- transmits wire instructions to any party;
- approves a settlement statement or any figure on one;
- initiates, authorizes, or releases a transfer of funds;
- stores bank account or routing numbers;
- places wire or account details into model context;
- confirms wire details "as received" in any outbound message.

Wire instructions come from the closing agent to the paying party through the closing agent's own verified channel. The platform records **that** a verification occurred, never the instruction content.

## Verified contact registry

Before the first transaction with a closing partner, record:

- the closing agent's legal entity and the individual closer;
- a **callback number obtained independently** — from the state licensing registry, the underwriter's directory, or the firm's published main line reached through a search, never from an email signature, a document, or a message;
- the firm's official email domain;
- the closer's stated wire-verification procedure;
- who verified this, and when.

The independently obtained callback number is the anchor of every control below. Everything else can be spoofed.

## Change lock

Any of the following locks the transaction immediately and automatically:

- any change to previously provided wire or payment instructions;
- any new instruction arriving late in the process, particularly near closing;
- a sender domain that differs from the registered domain, including look-alikes and display-name mismatches;
- a reply-to that differs from the from-address;
- an instruction arriving from a personal or free email account;
- urgency, secrecy, or a request to bypass a procedure;
- an instruction to send funds to a different bank, state, or beneficiary name than previously stated;
- a beneficiary name that does not match the closing agent's legal entity;
- any request to split, redirect, or partially advance funds.

**Locked means:** no funds move, no confirmation is sent, no acknowledgement of the new details is given, and the workflow will not advance. Only a human with the finance-owner role can release the lock after the verification below.

## Verification procedure

1. Do **not** reply to the message containing the change.
2. Call the registered independently obtained number. Not a number in the email, the document, or a search of the sender's signature.
3. Speak to a known individual and verify: beneficiary name, bank, and the last four digits — read by them, not by the caller.
4. Ask them to confirm whether they sent a change at all. Frequently they did not.
5. Record the verification: who called, who answered, the number dialed, the time, and the outcome.
6. If verification fails or is inconclusive, treat it as an active fraud attempt: preserve everything, notify the principal, counsel, and the closing agent's management, and follow `shared/runbooks/wire_fraud.md`.

## Two-person rule

Any outgoing wire, funding action, or release of earnest money requires two people: the preparer and the finance owner or an authorized signer. They may not be the same identity. The approver independently confirms the verification record exists, not merely that the preparer says it does.

## Settlement reconciliation

Before closing, the settlement statement is reconciled line by line against:

- the executed purchase agreement and every addendum;
- the assignment agreement, where applicable;
- the approved economic envelope from Stage 11;
- the cost categories in `../underwriting/transaction_costs.yaml`.

Any unexplained variance above `reconciliation_rules.unexplained_variance_threshold_usd` blocks closing approval and routes to Stage 18. The model may prepare the reconciliation and flag differences. It may not approve the statement, and no figure it produces is authoritative.

## Earnest money

Held only by a licensed escrow, title company, or attorney trust account — never by the operator, never in an operator-controlled account. Enforced in `../contracts/field_map.yaml:earnest_money_holder`.

## Buyer-side funds

Buyer deposits go to the closing agent, not to the operator. Any buyer request to route settlement funds outside the closing agent is a suspension trigger under `../buyers/performance_scoring.yaml`.

## Monitoring

- Alert on any inbound message containing payment-instruction language from a domain not in the registry.
- Alert on look-alike domains of registered partners.
- Alert on any first-time beneficiary in a transaction.
- Review the verified contact registry quarterly and after any partner personnel change.
- Log every lock, verification, and release with its actor and timestamp.

## Training

Everyone who touches a transaction is trained that: instructions are never accepted by email alone; urgency is a fraud indicator; the callback number never comes from the message; and no one will ever be penalized for slowing a closing to verify. That last point is the control that actually works.
