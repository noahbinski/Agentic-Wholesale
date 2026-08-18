# Pre-Stage Setup — First-Market Deep Research

## Objective

Produce a cited, decision-grade recommendation for one initial state, metro, residential property class, acquisition lane, primary exit strategy, buyer archetype, source stack, operating posture, and the pilot defined by `_config/market/target_market.yaml:pilot`. This stage proposes configuration; it cannot activate a market.

## Inputs

### Layer 3 — stable references

- `../../_config/market/selection_criteria.yaml`
- `../../_config/market/target_market.schema.json`
- `../../_config/apify/actors.yaml`
- `../../_config/apify/source_risk_profiles.yaml`
- `../../_config/risk_appetite.md`
- `deep_research_prompt.md`

### Layer 4 — working artifacts

- operator budget, location/time-zone constraints, license/registration posture, closing-funds constraints, risk tolerance, and available title/buyer relationships;
- current Actor details and capped bakeoff results where available;
- externally researched statutes, regulator guidance, title/closing practices, transaction and inventory data, buyer-demand evidence, source economics, and competition evidence.

## Process

1. Compare at least 12 plausible markets using the configured 100-point rubric.
2. Apply hard disqualifiers before weighted scoring.
3. Separate verified facts, estimates, inferences, and unknowns.
4. Research current law, registration/licensing/disclosure/advertising rules, outreach law, assignment/double-close practice, title/closing support, and local overlays.
5. Validate actual buyer liquidity rather than relying on generic investor-market rankings.
6. Run a controlled Actor/source bakeoff with cost, coverage, freshness, duplicates, nulls, sold-data quality, schema stability, and fallback tests.
7. Model conservative/base/upside unit economics and sensitivity cases.
8. Produce a ranked shortlist, one primary recommendation, one backup, disqualifiers, due-diligence queue, pilot, and exact proposed YAML.

## Outputs

- `output/market_research_report.md`
- `output/market_scorecard.csv`
- `output/evidence_register.csv`
- `output/actor_bakeoff.md`
- `output/legal_and_closing_matrix.md`
- `output/buyer_liquidity_report.md`
- `output/unit_economics.md`
- `output/target_market.proposed.yaml`
- `output/open_questions.md`

## Verify

- Every time-sensitive fact has an as-of date and source.
- Primary legal conclusions rely on statutes/regulators/counsel-quality sources.
- The selected market survives the configured sensitivity tests.
- The YAML validates against the schema and contains no invented approvals.
- The recommendation identifies what must be confirmed by local counsel, title/closing partner, buyers, and live source tests.

## Human Gate

The operator may accept the recommendation for Stage 00 review. Only Stage 00 can promote it into `_config/market/target_market.yaml` with an approved activation hash.
