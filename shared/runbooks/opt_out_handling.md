# Runbook — Opt-Out and Suppression Request

## Trigger

Any person, on any channel, in any wording, asks to stop being contacted. "Stop", "remove me", "don't call again", "not interested, take me off your list", hanging up with a clear statement, a reply to an email, or a verbal request during a call.

Ambiguity resolves toward suppression. "I'm not interested right now" is treated as an opt-out unless the person explicitly invites future contact.

## Immediate — before anything else

1. **Record** the request: channel, timestamp, exact wording, receiving system, recipient identity.
2. **Suppress the entity** across every channel. Not the address or number that received it — the person and household.
3. **Cancel every queued and scheduled action** for that entity, including already-approved drafts and scheduled follow-ups.
4. **Propagate** to every vendor, sending provider, dialer, and downstream system, and record their confirmation.
5. **Set the deal to `DO_NOT_CONTACT`.** From any state. It cannot be exited except by a new, independently verified, affirmative request from that person.

Only after all five: consider whether a confirmation is permitted, and send it using the approved template if so. The confirmation is never a prerequisite for suppression.

## Scope

Entity-wide by default. One opt-out by email suppresses calls, texts, and mail for that person and household.

Narrowing to a single channel requires an explicit statement from the person, captured verbatim — "you can still email me, just don't call." Absent that, the scope is everything.

## Verification and retention

The suppression record persists as long as legally required, even after contact details are minimized or deleted under the retention schedule. It stores hashed identifiers sufficient to enforce the block and nothing more, so a purged contact still cannot be contacted.

## Re-contact

Requires a new, documented, affirmative request from that person, independently verified, with its own consent evidence. Not sufficient: a purchased or refreshed list, a new campaign, a vendor "reactivation" file, a later inbound from a different address, the passage of time, or a different property.

## If contact occurs after suppression

This is a compliance incident, not a queue error.

1. Stop all outreach for that entity immediately.
2. Open an incident with the timeline: when the opt-out was recorded, when the contact went out, and what failed between them.
3. Determine root cause: propagation lag, vendor list not updated, eligibility cached past its expiry, entity resolution failing to link the endpoint, or a manual send bypassing the adapter.
4. Notify the compliance owner. Assess notification and remediation obligations with counsel.
5. Fix the mechanism — not the record. A one-off correction that leaves the propagation gap in place guarantees a repeat.

## Monitoring

Track opt-out rate by channel, template, campaign, and market. A rising rate is a signal that targeting or messaging is wrong, well before it becomes a complaint. Track time from opt-out to full propagation; it should be measured in seconds.

## Closeout

Record the request, the suppression, the propagation confirmations, and any confirmation sent. Recurring propagation failures route to Stage 18 as a change proposal against the suppression pipeline.
