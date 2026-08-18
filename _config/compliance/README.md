# Compliance Control Plane

Two layers, and the more protective one always wins.

## `federal/` — platform-wide baselines

Conservative floors that apply everywhere and are never relaxed by a market pack. They can only be tightened.

| File | Covers |
|---|---|
| `outreach_policy.md` | DNC, consent, automated technology, identity, calling posture |
| `email_policy.md` | Commercial email routing, identification, opt-out, vendor responsibility |
| `fair_housing.md` | Prohibited inputs across sourcing, pricing, outreach, matching, advertising; monitoring |
| `respa_settlement_services.md` | Referral compensation, settlement-service routing, assignment-fee treatment |
| `privacy_and_retention.md` | Minimization, source-rights binding, retention schedule, deletion, data-subject requests |

## `states/` — jurisdiction packs

No jurisdiction is active until its pack is complete and `certification.json` is approved by the designated counsel and compliance owner. Copy `states/_template/` to a state code, populate every file, add local overlays and attorney-approved templates, then certify.

An incomplete pack is a hard activation block. An expired pack suspends the market: sourcing, outreach, offers, contracts, and disposition all stop until it is renewed.

## What lives where

Legal *text* — disclosure language, approved clauses, required statements — lives in the certified pack under `states/<STATE>/attorney_approved_templates/` and nowhere else. It is referenced by block ID and rendered verbatim. It is never copied into a prompt, a template body, a UI string, or a stage contract.

Legal *determinations* — whether a disclosure applies, when it must be delivered, whether a signature is required — live in the pack and are resolved through `../contracts/disclosure_matrix.yaml`. `UNRESOLVED` is a block, never a default-allow.

## The headings are not conclusions

Every file in `_template/` is a set of questions counsel must answer for the specific jurisdiction, with citations and dates. Do not treat a heading, an example, or a placeholder as a statement of law. Do not populate a pack from general knowledge, a blog, a course, another state's pack, or a model's recollection.

## Re-certification triggers

Any of these suspends the market until re-certified: a statutory or regulatory change; new regulator guidance; a license or registration change, lapse, or renewal; a change to the operator's entity, role, or posture; a new exit, lane, asset class, or outreach channel; a title or closing partner change; a template or disclosure-block change; the pack's own review date passing.
