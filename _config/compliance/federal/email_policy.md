# Federal Commercial Email Baseline — Requires Counsel Review

Conservative baseline. State law and the activated market pack may add requirements. Transactional and relationship messages are treated as commercial by default until counsel classifies them.

## Required in every commercial message

- **Truthful routing.** Accurate From, To, Reply-To, originating domain, and header information. No spoofed, borrowed, or misleading sender identity.
- **Non-deceptive subject.** The subject must reflect the message. It may not imply an existing relationship, an inquiry the recipient made, a referral, an accepted offer, a reply in a thread that does not exist, or a non-commercial purpose.
- **Identification as an advertisement**, where required and not otherwise clear from the message.
- **Valid physical postal address** of the operator.
- **Working opt-out mechanism**, clear and conspicuous, functional for the required period, requiring no fee, no account, no login, and no information beyond an email address and an opt-out preference.

These render as disclosure blocks from the certified market pack. The renderer verifies presence and byte-exactness; missing or altered blocks are a hard send failure.

## Opt-out handling

- Honor within the legal period; the platform default is **immediate**.
- Suppression is entity-wide across every channel by default, not merely the address that received the message. See `../../outreach/templates/opt_out_confirmation.template.md`.
- No fee, no condition, no retention attempt, no "are you sure" step.
- Suppression records persist as long as legally required, even after contact details are minimized under the retention schedule.
- Sending to a suppressed address after the honoring period is a compliance incident with an incident record, not a queue error.

## Address sourcing

An email address obtained through a conditional-tier scraped source carries **no** contact permission by default. `_config/data_sources/registry.yaml:contact_outreach_use_allowed` governs, and it is `false` for every seed source. Harvested, purchased, appended, or dictionary-generated addresses are prohibited outright.

Where a listing agent's business address is used, the source registry must permit that specific use and the freshness of the contact must be verified before send.

## Vendor and provider responsibility

Sending responsibility cannot be outsourced. Using an ESP, CRM, or agency does not transfer the obligation. The operator must:

- know exactly what is being sent, to whom, and on whose behalf;
- ensure the vendor honors the operator's suppression list and propagates opt-outs both directions;
- retain send logs, bounce and complaint data, and suppression state;
- monitor for the vendor sending outside approved templates, audiences, or cadence;
- terminate a vendor that cannot demonstrate compliance.

Third-party or vendor-sent bulk campaigns are blocked at the platform level under `../../outreach/channel_policy.md`.

## Volume and content posture

Individually composed, deal-specific messages to a small, eligible, verified recipient set. Bulk campaigns, list blasts, drip sequences to non-consenting consumers, and automated multi-step nurture flows are **blocked** and are not MVP capabilities.

## Records

Retain per message: recipient, eligibility decision ID, consent evidence where applicable, template ID and version, disclosure block versions, rendered draft hash, human approval ID, idempotency key, send timestamp, provider message ID, delivery, bounce, complaint, and opt-out events.

## Interaction with other rules

An email may be permitted here and still prohibited by state law, the market pack's outreach policy, a DNC or suppression state, a distress overlay, or a source-rights restriction on the address. Every gate must pass independently; satisfying this baseline is never sufficient on its own.
