# One Fact, One Canonical Home

| Information | Canonical system |
|---|---|
| Approved state/metro/property/exit/source configuration | `_config/market/target_market.yaml` plus activation hash |
| Actor identity, task templates, runtime ceilings, schema contracts | `_config/apify/` |
| Source purpose, risk/rights, field, use, and retention decisions | `_config/data_sources/registry.yaml` |
| Policies, prompts, calculation rules, schemas, templates | Git/ICM files |
| Market regime (which discount factor and comp window apply) | `_config/market/target_market.yaml:underwriting.market_regime` |
| Discount factors, target fee band, buyer profit floor, offer sequence | `_config/underwriting/offer_model.yaml` |
| Comp bands, renovation grade rules, comp count, evidence minimums | `_config/underwriting/comp_policy.yaml` |
| Per-sqft rehab multipliers, component catalog, contingency ladder | `_config/underwriting/repair_model.yaml` |
| Buyer cost stack, exit equations, sensitivity cases, approval gates | `_config/underwriting/exit_models.yaml` |
| Inspection window, earnest money bands, assignee deposit, buyer verification | `_config/contracts/deal_terms.yaml` |
| Deal/property/owner/contact/consent/buyer/task/transaction state | PostgreSQL |
| Raw Actor inputs/datasets, contracts, title, photos, media | Private object storage |
| Workflow state, timers, retries, approvals, signals | Durable workflow event history |
| Authentication/security/audit | Identity provider + append-only audit/database logs |
| Stage Markdown/JSON | Rendered artifact referencing canonical IDs/hashes; not independent truth |

Do not copy an editable fact into several files. Generated Actor inputs, UI views, and reports must reference the approved target-market and registry versions.
