# State / Local Policy Pack Template

Copy this directory to a state code — `_config/compliance/states/` plus the two-letter code, for example `TX` — then answer every question in every file with a citation and a date. An unanswered question is a hard activation block, never a default-allow.

## Files

| File | Must establish |
|---|---|
| `market_policy.md` | Jurisdiction, asset scope, approved exits, operator posture, effective and review dates |
| `wholesaling_status.md` | How this jurisdiction treats wholesale transactions |
| `licensing_registration.md` | License, registration, bonding, entity, and renewal requirements |
| `seller_disclosures.md` | What must be disclosed to a seller, when, in what form, with what signature |
| `buyer_disclosures.md` | What must be disclosed to an end buyer or assignee |
| `advertising_interest_marketing.md` | What may be advertised, in what terms, with what required language |
| `outreach_policy.md` | DNC, consent, windows, automated technology, identity, per channel |
| `recording_transcription.md` | Consent regime for recording and transcription |
| `distressed_seller_policy.md` | Foreclosure, home-equity-purchase, and vulnerable-owner overlays |
| `contract_policy.md` | Approved forms, assignability, earnest money, cancellation, prohibited edits |
| `title_closing_practice.md` | Closing practice, assignment and double-close acceptance, cost allocation |
| `privacy_retention_deletion.md` | State privacy law, retention limits, deletion and data-subject duties |
| `certification.json` | The signed activation record binding all of the above |
| `local_overlays/` | County, city, and MLS/brokerage rules that differ from the state baseline |
| `attorney_approved_templates/` | The actual legal text: disclosure blocks, contract forms, addenda |

## Rules for populating a pack

1. **Cite primary sources.** Statutes, regulations, regulator guidance, and counsel's written determination. Not blogs, courses, forums, other states' packs, or a model's recollection.
2. **Date everything.** Every determination carries the source's version or effective date and the date counsel reviewed it.
3. **`UNRESOLVED` is a valid answer** and it blocks. Guessing is not.
4. **Legal text lives in `attorney_approved_templates/` only.** Every other file references it by block ID. Never paste legal language into a policy file, a template body, a prompt, or a UI string.
5. **The model does not populate this pack.** It may organize counsel's answers, produce a question list, and flag internal inconsistencies. It may not supply a determination, and it may not fill a gap with a plausible-sounding rule.
6. **Local overlays are checked separately.** State-level compliance does not establish county, municipal, MLS, or brokerage compliance.

## Certification

`certification.json` validates against `certification.schema.json` and records jurisdiction, business model, asset scope, approved exits, approved sources, approved channels, counsel, effective date, review date, blocking issues, status, and the approval hash.

`status: approved` with any entry in `blocking_issues` is invalid. `blocking_issues` must be empty and every referenced file must be complete before the market can leave `COUNSEL_REVIEW`.

## Review cadence

Set `review_by` no more than twelve months out, and sooner where the jurisdiction is actively legislating. The market suspends automatically when the review date passes. See `../../../../shared/runbooks/policy_expiry.md`.
