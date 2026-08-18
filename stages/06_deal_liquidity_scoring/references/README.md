# Stage 06 — Deal and Buyer-Liquidity Scoring: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/scoring/deal_score_model.yaml`, `buyer_liquidity_model.yaml`
- `shared/schemas/deal_score.schema.json`, `buyer_liquidity_snapshot.schema.json`
- `engine/scoring/`

## What belongs here

Score-model calibration evidence, observed conversion by band, and analysis of
where the score disagreed with the operator's judgment.

## Stage-local aids

**A gate failure is not a low score.** It is a stop with a reason code. Collapsing
gates into weights is how a compliance failure becomes a 61-point deal that someone
calls anyway.

**The score is not a probability** until enough closed *and* failed outcomes exist
to fit one. Presenting a weighted sum as "78% likely to close" is a fabricated
number wearing a decimal point.

**A missing feature scores at its worst.** Imputing a median systematically promotes
leads whose data is thin — exactly backwards.

**Liquidity is per cell.** Depth in three-bedroom cosmetic flips at $180–230k says
nothing about a gut-rehab duplex at $95k. A `DRY` cell leaves the sourcing queue.
