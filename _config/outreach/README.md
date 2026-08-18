# Outreach Reference Pack

| File | Canonical for |
|---|---|
| `channel_policy.md` | Send-adapter required fields, channel defaults, frequency, opt-out, idempotency |
| `disclosure_blocks.md` | The disclosure-block mechanism, categories the market pack must populate, change control |
| `templates/` | Structural template scaffolds and their approval lifecycle |

Federal baselines live in `../compliance/federal/`. Jurisdiction-specific rules and the actual approved legal text live in `../compliance/states/<STATE>/` — never here.

## The four-layer gate

An outbound message passes four independent gates. Each can stop it; none can be skipped by another.

1. **Market** — activated, in date, hash-matched.
2. **Eligibility** (Stage 07) — this contact, this channel, this moment, with a signed expiring decision.
3. **Content** — approved template, required disclosure blocks present and byte-exact, draft zone within the claim allowlist.
4. **Send adapter** — every token present and re-verified at dispatch, inside the window, under the frequency cap, idempotency key unused.

## Default deny

Every channel, campaign type, template, jurisdiction, and recipient category starts blocked. SMS, automated texting, ringless voicemail, auto-dialers, AI and prerecorded voice, and vendor-sent bulk campaigns are blocked at the platform level and are not MVP capabilities.

## Nothing here is approved copy

Every template ships `status: DRAFT_NOT_APPROVED` with an empty `jurisdictions` list. They describe required structure. Counsel for the activated market supplies the legal text as versioned disclosure blocks in the certified pack and approves each template for each jurisdiction before anything can send.
