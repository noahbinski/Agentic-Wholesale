---
template_id: disposition.buyer.notice
version: "0.1"
status: DRAFT_NOT_APPROVED
channel: EMAIL
audience: BUYER
jurisdictions: []
required_disclosure_blocks:
  - "<STATE>.EMAIL.EQUITABLE_INTEREST_MARKETING.vN"
  - "<STATE>.EMAIL.BUYER_ASSIGNMENT_DISCLOSURE.vN"
  - "<STATE>.EMAIL.COMMERCIAL_SENDER_IDENTITY.vN"
  - "<STATE>.EMAIL.OPT_OUT.vN"
merge_fields:
  - operator_legal_name
  - operator_role_description
  - operator_business_address
  - operator_reply_email
  - property_address_full
  - property_facts_table
  - verified_condition_summary
  - title_status_summary
  - occupancy_status
  - contract_close_date
  - inspection_access_terms
  - asking_price
  - assignment_fee_disclosure_text
  - deposit_requirement
  - known_issues_list
  - diligence_packet_reference
approved_by: ""
effective_at: null
review_by: null
---

# Buyer Disposition Notice

> **Not approved for sending.** Counsel review required.

## What is being marketed

Where the operator has not taken title, this message markets **a contractual or equitable interest in a purchase contract**, not the real property. That distinction is the single most important thing this template enforces. Advertising the property as though owned can constitute unlicensed brokerage and misrepresentation.

The engine checks, before rendering:

- an executed A–B contract exists and is currently in force;
- its assignment and marketing rights actually permit this disposition;
- the market pack permits marketing this interest through this channel;
- title has **not** been taken, or if it has, the ownership-based variant of this template is used instead.

## Preconditions

- Buyer is `VERIFIED` under `../../buyers/qualification.md`.
- Buyer has a current eligibility decision for this channel.
- Diligence packet is sufficient for truthful marketing; unresolved material items appear in `{{known_issues_list}}`.
- Disposition plan and asking economics are approved by the disposition lead.
- No protected-class or steering input influenced buyer selection.

## Body

**[IMMUTABLE ZONE — what is being sold]**

```
{{disclosure_block:<STATE>.EMAIL.EQUITABLE_INTEREST_MARKETING.vN}}
{{disclosure_block:<STATE>.EMAIL.BUYER_ASSIGNMENT_DISCLOSURE.vN}}
```

**[MERGE ZONE — the deal]**

```
Property:            {{property_address_full}}
Facts:               {{property_facts_table}}
Condition:           {{verified_condition_summary}}
Occupancy:           {{occupancy_status}}
Title status:        {{title_status_summary}}
Known issues:        {{known_issues_list}}
Contract close date: {{contract_close_date}}
Access/inspection:   {{inspection_access_terms}}
Asking:              {{asking_price}}
Fee treatment:       {{assignment_fee_disclosure_text}}
Deposit required:    {{deposit_requirement}}
Diligence packet:    {{diligence_packet_reference}}
```

Every value resolves from verified records with provenance. `{{known_issues_list}}` renders every open material item from the diligence register; it is never abbreviated, filtered for attractiveness, or omitted because it is empty-looking.

**[DRAFT ZONE — buyer-fit note, model-composed, human-approved]**

Two to four sentences on why this deal fits this buyer's stated buy box and strategy.

*Permitted:* referencing the buyer's recorded buy box; describing fit on price, type, condition, submarket, and timeline; noting a specific value driver from the verified packet; noting the deadline structure factually.

*Prohibited:* any property fact absent from the packet; any ARV, rent, or profit projection presented as the operator's assurance rather than as the buyer's own analysis; comparative claims about the neighborhood that function as demographic signals; manufactured competition or urgency; representing that the operator owns the property; any statement that the operator has verified something they have not; copied portal photographs or creative listing text from a conditional-tier source.

**[MERGE ZONE — signature]**

```
{{operator_legal_name}}
{{operator_role_description}}
{{operator_reply_email}}
{{operator_business_address}}
```

**[IMMUTABLE ZONE — sender identity and opt-out]**

```
{{disclosure_block:<STATE>.EMAIL.COMMERCIAL_SENDER_IDENTITY.vN}}
{{disclosure_block:<STATE>.EMAIL.OPT_OUT.vN}}
```

## Media rights

Photographs and descriptions from conditional-tier portal sources are dropped before canonical storage and can never reach this template. Images used in disposition marketing must be the operator's own, the seller's with recorded permission, or licensed — with the rights record attached. The renderer refuses any asset without one.

## Post-render validation

- [ ] Contract is in force and permits this marketing and this exit.
- [ ] No ownership representation unless title was actually taken.
- [ ] Every required block present, byte-exact, in position.
- [ ] `{{known_issues_list}}` reflects the current diligence register.
- [ ] No unresolved merge field.
- [ ] Every image carries a rights record.
- [ ] Buyer verified, eligible, and not suppressed, re-checked at send time.
- [ ] Draft zone passed the claim scan and human approval.
