# Buyers Reference Pack

| File | Canonical for |
|---|---|
| `qualification.md` | The verification checklist and the reasoning behind it |
| `buy_box_spec.yaml` | Required buy-box fields, types, validation rules, staleness |
| `performance_scoring.yaml` | Measured events, derived metrics, attribution, action thresholds, suspension |

Depth thresholds, cell definitions, and composite weights live in `../scoring/buyer_liquidity_model.yaml` — one fact, one home.

Buyer *records* (identities, contacts, consents, proofs of funds, event history) are canonical in PostgreSQL, never in this folder. See `shared/CANONICAL_SOURCES.md`. Files here define the shape and the rules those records must satisfy.
