# Stage 15 — Verified Buyer Matching: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/buyers/qualification.md`, `buy_box_spec.yaml`, `performance_scoring.yaml`
- `_config/scoring/buyer_liquidity_model.yaml`
- `shared/schemas/buyer_profile.schema.json`, `buy_box.schema.json`, `disposition.schema.json`

## What belongs here

Buyer interview notes, buy-box refresh records, observed fit-versus-outcome
analysis, and notes on buyers whose stated box diverged from what they bought.

## Stage-local aids

**Verification is computed, not trusted.** A stale proof of funds or an expired
buy box removes a buyer from depth automatically. A flag reading `VERIFIED` while
the underlying evidence lapsed is the failure this prevents.

**Rank by expected close, not headline price.** The highest bid from an unproven
buyer with a soft deposit and a 45-day close is frequently worth less than a lower
bid that closes in twelve days.

**An inferred buy box never counts toward depth** on its own. It is a hypothesis
about a buyer, not a commitment from one.

**Selection is an economic decision.** No protected characteristic or proxy may
influence which buyers are contacted, ranked, or selected, and no marketing may
steer.
