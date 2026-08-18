# Layer 3 — Stable Configuration

Everything in `_config/` is a **stable reference**: it changes by review and version bump, not per run. Stage contracts name the exact files they load. Nothing here may be duplicated into a prompt, a database note, or a UI string.

## Index

| Folder | Canonical for |
|---|---|
| `market/` | The one approved operating footprint (`target_market.yaml`), its schema, and the selection rubric |
| `apify/` | Actor identity, promotion state, runtime ceilings, task templates, schema snapshots, risk tiers |
| `data_sources/` | Per-source purpose, rights basis, field policy, retention, fallback, owner |
| `compliance/` | Federal baselines and per-jurisdiction policy packs with counsel certification |
| `underwriting/` | Offer rule and discount factors, comp policy, repair model, exit models, transaction-cost assumptions |
| `scoring/` | Deal-score feature weights, hard gates, buyer-liquidity model |
| `signals/` | Signal taxonomy and prohibited-feature policy |
| `buyers/` | Buyer qualification, buy-box specification, performance scoring |
| `outreach/` | Channel router policy, disclosure blocks, approved templates |
| `contracts/` | Deal terms (inspection window, earnest money, assignee deposit, buyer verification), field maps, disclosure matrix, clause-protection policy |
| `security/` | Access control, PII/retention, document integrity, wire and settlement controls |
| `identity.md` | Legal/business identity and permitted self-description |
| `risk_appetite.md` | Economic floors and automatic reject/hold reasons |
| `approval_matrix.md` | Which role approves which action against which artifact hash |

## File-type convention

- `*.yaml` — machine-readable rules loaded by the deterministic engine. This is the canonical value.
- `*.md` — the human explanation, the review checklist, and the counsel-facing questions. It explains the YAML; it does not restate its numbers.
- `*.schema.json` — validation contract for the YAML or for a runtime artifact.

When a number appears in both a `.md` and a `.yaml`, the `.yaml` wins and the `.md` is a defect.

## Version discipline

Every YAML file in this tree carries a top-level `version`. A stage artifact records the exact versions it consumed. Changing a version invalidates:

- any approval whose scope references it;
- any cached eligibility decision derived from it;
- any underwriting result whose `assumptions` block names it.

## Blank-by-design files

Several files ship intentionally empty or `null`: `market/target_market.yaml`, `identity.md`, every `compliance/states/` pack, and every `approved_by` / `effective_at` / `review_by` field. Empty is a hard block, never a default-allow. The engine treats a missing required policy value as `blocked`, not as "no restriction."
