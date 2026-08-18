# Scoring Reference Pack

| File | Canonical for |
|---|---|
| `deal_score_model.yaml` | Hard gates, weighted features, normalization, bands |
| `buyer_liquidity_model.yaml` | Buy-box cell definition, verified-buyer definition, depth thresholds, performance scoring |

## Gates before weights, always

A hard gate is not a heavily weighted feature. It is a stop. A property in an inactive market, sourced from a record with no permitted use, or with zero verified buyers does not receive a low score — it receives a reason code and leaves the queue. Collapsing gates into weights is how a compliance failure becomes a 61-point deal that someone calls anyway.

## Why the score is not a probability

`calibration.learned_model_enabled` is `false` and stays false until enough closed **and** failed outcomes exist to fit something. Until then the score is a transparent weighted sum of deterministic features and is labeled as such. Presenting it as "78% likely to close" would be a fabricated number wearing a decimal point.

When calibration does happen, it goes through Stage 18 as a versioned proposal with held-out evaluation, not as an in-run adjustment.

## Missing features fail unfavourably

`missing_feature_policy` scores a missing feature at its worst value and flags it. The alternative — imputing a neutral or median value — systematically promotes leads whose data is thin, which is exactly backwards.

## Buyer liquidity is measured per cell

A market is not liquid. A *cell* is liquid: this submarket, this property type, this price band, this condition, this buyer strategy. Depth in three-bedroom cosmetic flips at $180–230k says nothing about a gut-rehab duplex at $95k. `DRY` cells are removed from the sourcing queue entirely, which is the buyer-first rule expressed as a filter rather than as advice.

## Observed behaviour outranks stated preference

`stated_buy_box_only_weight_cap` limits how much a buyer's self-description can contribute to a `DEEP` rating. Buyers describe wider boxes than they buy. Recent acquisitions, bid rate, and close rate are the evidence; the buy box is the hypothesis.

## Feature values come from the engine

`llm_generated_feature_values_prohibited: true`. Every feature resolves to a deterministic calculation with a named source path. The model explains the score and argues the counter-case; it does not supply an input to it.

## Prohibited inputs

Neither model may consume a protected class or a proxy for one. `_config/signals/prohibited_features.md` holds the policy and the proxy list. A feature that resolves to one is a build-blocking defect, not a tuning question.
