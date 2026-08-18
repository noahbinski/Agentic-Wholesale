# Layer 2 — 00 Market Selection, Configuration, and Policy Certification

## Objective

Convert a researched first-market proposal into one exact, versioned operating configuration and prevent sourcing, outreach, contracting, or disposition until its legal, source, buyer-liquidity, underwriting, title/closing, and operating assumptions are certified.

## Inputs

### Layer 3 — stable references

- `../../_config/identity.md`
- `../../_config/risk_appetite.md`
- `../../_config/approval_matrix.md`
- `../../_config/market/target_market.schema.json`
- `../../_config/market/selection_criteria.yaml`
- `../../_config/apify/actors.yaml`
- `../../_config/apify/runtime_policy.yaml`
- `../../_config/apify/source_risk_profiles.yaml`
- `../../_config/data_sources/registry.yaml`
- `../../_config/compliance/`
- `../../_config/contracts/`
- `../../_config/underwriting/`
- `../../_config/buyers/qualification.md`
- `./references/README.md` — candidate-market scorecards, the evidence register, and Actor bakeoff results for this activation attempt

### Layer 4 — working artifacts

- market-selection report, scorecard, evidence register, sensitivity analysis, legal/closing matrix, buyer-liquidity report, Actor bakeoff, source cost/quality report, proposed YAML, and unresolved questions;
- business entity/operator licensing and registration evidence;
- counsel-reviewed law/disclosure/advertising/contract/outreach materials;
- title or attorney-closing partner written acceptance of intended structures;
- verified buyer profiles and proof-of-funds evidence;
- approved Actor/build/task/schema/adapter/retention/fallback decisions.

Load only artifacts named in the activation manifest.

## Deterministic Process

1. Validate proposed YAML against `target_market.schema.json`.
2. Require exactly one initial state/metro scope, explicit included/excluded geographies, one residential property class, one primary exit, defined fallback, price/ARV/rehab bands, buyer archetype, source roles, budget, pilot, and expansion gates.
3. Apply every hard disqualifier and minimum threshold.
4. Validate policy-pack completeness/effective/review dates; licenses/registrations; approved templates/disclosures; title/closing support; DNC/outreach controls; and insurance/credential requirements.
5. Verify the minimum count of non-duplicate, identity-checked buyers matching each core buy box and current proof of funds.
6. Verify every production Actor is resolved, approved for this market/purpose, schema-pinned, adapter-tested, budget-capped, and has a fallback or explicit reduced-service policy.
7. Verify risk acceptance for Tier C sources and block Tier D sources.
8. Hash the exact market configuration, policy pack, Actor registry, source registry, buyer-liquidity snapshot, and template set.
9. Run market-pack, contract, source, and regression tests.

## Agent Process

- Synthesize the operating thesis, scope, constraints, evidence quality, source limitations, buyer demand, unit economics, and failure scenarios.
- Identify contradictions and unsupported assumptions; never transform uncertainty into an approval.
- Produce an operator runbook that states what is automated, reviewed, prohibited, or unavailable.

## Outputs

- `market_activation.json`
- approved `_config/market/target_market.yaml` proposal with exact SHA-256
- `market_runbook.md`
- `source_activation_matrix.md`
- `buyer_liquidity_certificate.json`
- `policy_and_template_manifest.json`
- `unresolved_questions.md`
- `stage_result.json`

## Verify

- Every approval references the exact artifact/configuration hash.
- The market recommendation remains valid under required sensitivity tests.
- No unresolved legal/source/title/buyer issue is labeled non-blocking without an authorized human decision.
- Actor identity, current schema/build, source site, cost, source risk, downstream uses, and fallback are explicit.
- The activation expires no later than the earliest constituent policy/source/counsel review date.

## Stop Conditions

- No decision-grade market research or invalid proposed configuration.
- Required license/registration/counsel certification missing or expired.
- No supportive title/closing partner for intended exit.
- Minimum verified buyer depth not met.
- Source stack cannot provide defensible discovery/comp-candidate coverage within budget.
- A critical Actor is unresolved, Tier D, untested, drifting, or lacks acceptable fallback.
- Portal/source terms or intended downstream use remain outside approved risk posture.
- Base/conservative unit economics or pilot kill criteria fail.

Return `blocked` or `needs_human`; do not reduce safeguards to make a market pass.

## Human Gate

Required approvals: operator, legal/compliance owner, source owner, and title/closing owner. No agent may self-approve. Promotion to `APPROVED` is an explicit signed action tied to all hashes.

## Allowed Tools

Read-only web/legal/data research; scoped Apify MCP for Actor details and bounded test inspection; deterministic schema/test/hash tools; approved database reads. Any Actor test run requires a separate capped discovery approval.

## Prohibited Actions

- Treat Actor availability as source permission.
- Guess the identity of `oK6j2USS803j7db5K` or any unresolved Actor.
- Activate nationwide scope or undefined catch-all property classes.
- Bypass source controls, fabricate buyers, legal conclusions, registrations, title support, or proof of funds.
- Start production sourcing, outreach, contracting, disposition, or money movement.

## Retry / SLA / Escalation

Do not auto-retry legal, licensing, source-rights, title, buyer-liquidity, or approval failures. Re-run only after the named source artifact changes. Suspend the market when any critical constituent expires.

## Output location

Local review: `output/`. Production: canonical activation record plus exact Git commit/configuration hashes.
