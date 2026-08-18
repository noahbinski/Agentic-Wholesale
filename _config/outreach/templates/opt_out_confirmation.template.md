---
template_id: suppression.opt_out.confirmation
version: "0.1"
status: DRAFT_NOT_APPROVED
channel: EMAIL
audience: ANY
jurisdictions: []
required_disclosure_blocks:
  - "<STATE>.EMAIL.OPT_OUT_CONFIRMATION.vN"
merge_fields:
  - operator_legal_name
  - operator_business_address
  - suppression_scope_description
  - suppression_effective_at
approved_by: ""
effective_at: null
review_by: null
---

# Opt-Out Confirmation

> **Not approved for sending.** Counsel review required.

## Order of operations — suppression first, always

1. Record the opt-out with channel, timestamp, exact wording, and the receiving system.
2. Apply entity-wide suppression across every channel, immediately.
3. Cancel every queued and scheduled action for the entity, including messages already approved.
4. Propagate suppression to every vendor, sending provider, and downstream system.
5. **Then**, and only if permitted, send this confirmation.

The confirmation is never a prerequisite for suppression, and a failure to send it never delays suppression.

## Whether to send at all

Some jurisdictions and channels treat a confirmation as a further commercial message. The market pack decides. Where it is not clearly permitted, suppression is recorded silently and no confirmation is sent. When in doubt, do not send.

## Scope

Default scope is the **entity**, not the address or number that received the request. One opt-out from one email suppresses every known channel for that person or household, because the alternative — continuing to call someone who asked by email to stop — is the behavior the rule exists to prevent.

Narrowing the scope requires an explicit, recorded statement from the person, captured verbatim.

## Body

**[MERGE ZONE]**

```
You asked us to stop contacting you. We have done that.

Scope:      {{suppression_scope_description}}
Effective:  {{suppression_effective_at}}

{{operator_legal_name}}
{{operator_business_address}}
```

**[IMMUTABLE ZONE]**

```
{{disclosure_block:<STATE>.EMAIL.OPT_OUT_CONFIRMATION.vN}}
```

## Prohibited in this message

- Any marketing, offer, price, or property reference.
- Any request to reconsider, any retention attempt, any "before you go".
- Any question, survey, or reason-for-leaving prompt.
- Any link other than one the market pack explicitly requires.
- Any suggestion that opting out is partial, temporary, or conditional.
- Any draft-zone content. This template has no draft zone; the model composes nothing here.

## Retention

The suppression record persists as long as legally required, even after contact details are minimized or deleted under the retention schedule. A suppression record whose underlying contact data has been purged still blocks contact — it stores the hashed identifiers needed to enforce the block and nothing more.

## Re-contact

Re-contacting a suppressed entity requires a new, documented, affirmative request from that person, verified independently and recorded with its own consent evidence. A stale list, a new campaign, a vendor's "reactivation" file, or a later inbound from a different address is not sufficient.
