# Target Market Configuration

`target_market.yaml` is the only runtime configuration for the approved first market. Research proposals go under `setup/market_selection/output/` and must be reviewed before promotion.

## Status progression

```text
DRAFT → RESEARCHED → COUNSEL_REVIEW → APPROVED
                                  ↘ SUSPENDED
```

Stage 01 requires `APPROVED`, an activation record, and matching hashes. Changing geography, property class, primary exit, source role, legal posture, buyer threshold, or pilot risk limits requires Stage 00 re-certification.

- `target_market.schema.json`: validation contract.
- `target_market.example.yaml`: illustrative structure only.
- `target_market.yaml`: intentionally unactivated working file.
- `selection_criteria.yaml`: weighted deep-research rubric.
