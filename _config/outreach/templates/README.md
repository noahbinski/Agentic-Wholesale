# Approved Outreach Templates

Templates in this folder are **structural scaffolds**, not approved copy. Each one shows the required anatomy of a message and marks exactly where certified disclosure blocks and deal-specific merge fields go. None may be sent until counsel for the activated market has reviewed it and the market pack supplies the referenced blocks.

## Anatomy of a template

```
---
template_id: on_market.listing_agent.first_contact
version: "0.1"
status: DRAFT_NOT_APPROVED        # DRAFT_NOT_APPROVED | COUNSEL_REVIEW | APPROVED
channel: EMAIL
audience: LISTING_AGENT           # LISTING_AGENT | OWNER | BUYER | INBOUND_REPLY
jurisdictions: []                 # populated on approval; empty = sendable nowhere
required_disclosure_blocks: []    # block IDs from the certified market pack
merge_fields: []                  # allowlisted, factual, deterministic
approved_by: ""
effective_at: null
review_by: null
---
```

The frontmatter is enforced. `status: APPROVED` with an empty `jurisdictions` list, an unresolvable block ID, or a merge field outside the allowlist fails validation and the send adapter rejects it.

## Three zones

1. **Immutable zone** — disclosure blocks, referenced by ID and rendered verbatim from the market pack. Never edited, paraphrased, or conditionally dropped.
2. **Merge zone** — allowlisted deal facts substituted deterministically from canonical records: property address, the operator's legal name and role, contact details, a stated price or range within the approved envelope, dates. Every merge field resolves to a canonical value with provenance; nothing is invented at render time.
3. **Draft zone** — the short, deal-specific passage the model may compose, bounded by the template's claim allowlist and tone rules, and subject to human approval.

## Merge-field rules

- Allowlisted fields only. An unknown field is an error, not an empty string.
- A merge field that resolves to null blocks the render. Messages never go out with a gap where a fact belongs.
- No merge field may carry a number the model produced. Prices come from the approved offer envelope; property facts come from canonical records.
- No merge field may carry restricted content — portal photos, creative listing descriptions, or contact data whose source rights do not permit that use.

## What the draft zone may say

May: identify the operator and their role plainly; reference publicly listed facts about the property; state interest, a price or range within the approved envelope, timeline, and terms; ask questions; answer questions from the verified deal packet.

May not: claim ownership, licensure, agency, brokerage, or committed funding that does not exist; state or imply proof of funds that has not been verified; manufacture urgency or deadlines; give legal, tax, or financial advice; assert a property fact the deal packet does not contain; alter, restate, or summarize a disclosure block; imply a guarantee of purchase; use pressure language, particularly where a distress overlay is active.

## Files here

| File | Purpose |
|---|---|
| `on_market_listing_agent_email.template.md` | First contact with a listing agent on an on-market property |
| `inbound_reply.template.md` | Responding to a seller or agent who contacted the operator |
| `opt_out_confirmation.template.md` | Confirming a suppression request |
| `buyer_disposition_notice.template.md` | Presenting a contractual interest to a verified buyer |

Off-market owner-contact templates are deliberately absent. They carry the highest consumer-protection, privacy, and DNC exposure and must be authored by counsel for the specific activated jurisdiction rather than adapted from a generic scaffold.

## Approval lifecycle

`DRAFT_NOT_APPROVED` → counsel review → `APPROVED` with jurisdictions, block IDs, effective and review dates, and an approval hash. Any edit returns the template to draft, invalidates approvals whose scope names it, and re-renders in-flight drafts for fresh approval.
