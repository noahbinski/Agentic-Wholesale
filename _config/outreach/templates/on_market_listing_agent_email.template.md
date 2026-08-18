---
template_id: on_market.listing_agent.first_contact
version: "0.1"
status: DRAFT_NOT_APPROVED
channel: EMAIL
audience: LISTING_AGENT
jurisdictions: []
required_disclosure_blocks:
  - "<STATE>.EMAIL.ROLE_AND_INTEREST.vN"
  - "<STATE>.EMAIL.COMMERCIAL_SENDER_IDENTITY.vN"
  - "<STATE>.EMAIL.OPT_OUT.vN"
merge_fields:
  - operator_legal_name
  - operator_role_description
  - operator_business_address
  - operator_reply_email
  - operator_phone
  - property_address_full
  - listing_source_reference
  - offer_price_or_range
  - earnest_money_amount
  - inspection_period_days
  - target_close_days
  - purchase_contingencies_summary
approved_by: ""
effective_at: null
review_by: null
---

# On-Market Listing Agent — First Contact (EMAIL)

> **Not approved for sending.** Counsel for the activated market must review this structure, supply the disclosure blocks, and set `jurisdictions`, `effective_at`, and `review_by`. The send adapter rejects any template whose `status` is not `APPROVED`.

## Preconditions checked by the engine before this template renders

- Market status `APPROVED` and configuration hash matches the activation record.
- A current Stage 07 eligibility decision exists for this contact **and** the `EMAIL` channel.
- The agent contact path came from a source whose registry entry permits contact use, and freshness was verified.
- The property is inside the approved footprint and asset scope.
- An approved offer envelope exists if `offer_price_or_range` is populated.
- Every required disclosure block resolves in the certified market pack.
- A human approval covers first contact.

## Subject line

```
{{property_address_full}} — cash offer from a direct buyer
```

Subject must be truthful and must not imply an existing relationship, an accepted offer, a referral, or an inquiry the recipient made.

## Body

**[MERGE ZONE — greeting]**

```
Hello,
```

**[IMMUTABLE ZONE — role and interest]**

```
{{disclosure_block:<STATE>.EMAIL.ROLE_AND_INTEREST.vN}}
```

Rendered verbatim. This is where the jurisdiction's required statement of principal-buyer / wholesaler status and intent to assign appears.

**[DRAFT ZONE — deal-specific paragraph, model-composed, human-approved]**

Bounded by the claim allowlist below. Target three to six sentences.

*Permitted content:*
- That the operator saw the property listed, referencing `{{listing_source_reference}}`.
- Publicly listed facts about the property, drawn from canonical records.
- Interest in purchasing, and the terms in the merge fields.
- Questions: seller timeline, condition or access, whether the seller will consider an investor offer, whether the contract permits assignment.
- Willingness to submit a written offer on the state-approved form.

*Prohibited content:*
- Any claim of ownership, license, agency, brokerage, or affiliation with the listing.
- Any statement of proof of funds, cash on hand, or funding capacity that has not been verified.
- Any guarantee to purchase, close, or perform.
- Manufactured urgency, deadlines, or scarcity.
- Legal, tax, or financial advice.
- Property facts not present in the verified deal packet.
- Copied listing photographs or creative description text from a conditional-tier source.
- Any commentary on the seller's circumstances, motivation, or situation.

**[MERGE ZONE — terms]**

```
Offer terms I can put in writing today:

  Price:                {{offer_price_or_range}}
  Earnest money:        {{earnest_money_amount}}
  Inspection period:    {{inspection_period_days}} days
  Target close:         {{target_close_days}} days
  Contingencies:        {{purchase_contingencies_summary}}
```

Every value comes from the approved offer envelope. A null in any populated field blocks the render. If no offer envelope is approved, this entire block is omitted and the draft zone may not state a number.

**[MERGE ZONE — signature]**

```
{{operator_legal_name}}
{{operator_role_description}}
{{operator_phone}} · {{operator_reply_email}}
{{operator_business_address}}
```

`operator_role_description` renders from `_config/identity.md:Approved public description of role`. It is not free text.

**[IMMUTABLE ZONE — sender identity and opt-out]**

```
{{disclosure_block:<STATE>.EMAIL.COMMERCIAL_SENDER_IDENTITY.vN}}
{{disclosure_block:<STATE>.EMAIL.OPT_OUT.vN}}
```

Physical postal address, advertising-nature identification where required, and a working opt-out mechanism. Rendered inline, not in an image, attachment, or collapsed footer.

## Post-render validation

The send adapter rejects the message unless all of the following hold:

- [ ] Every required block is present, byte-exact, and in its required position.
- [ ] No merge field is unresolved or empty.
- [ ] The draft zone contains no allowlist violation (deterministic scan plus human approval).
- [ ] `draft_sha256` matches the approved draft exactly.
- [ ] Eligibility, suppression, and consent re-checked at send time and still valid.
- [ ] The send falls inside the permitted window and under the frequency cap for this entity.
- [ ] The idempotency key has not been used.

## Follow-up

Follow-ups reuse this template with a distinct `template_id` variant, consume their own eligibility decision, and respect the frequency cap. Non-response is not consent to increase cadence.
