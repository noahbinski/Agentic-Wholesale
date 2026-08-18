# Stage 00 — Market Selection, Configuration, and Policy Certification: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/market/target_market.yaml` + `.schema.json` — the configuration under review
- `_config/market/selection_criteria.yaml` — the 100-point rubric and hard disqualifiers
- `_config/apify/actors.yaml`, `source_risk_profiles.yaml` — Actor promotion state
- `_config/compliance/states/<STATE>/` — the pack being certified
- `_config/risk_appetite.md`, `_config/approval_matrix.md`
- `setup/market_selection/output/` — the research proposal being validated

## What belongs here

Candidate-market scorecards, the evidence register, Actor bakeoff results, buyer
interview notes, counsel and title correspondence, and the activation packet — all
for **this** activation attempt. Superseded attempts are retained, not overwritten.

## Stage-local aids

**Activation dependency checklist.** Every item must be evidenced, not asserted:

- [ ] 12+ markets compared through the rubric, with dated evidence per score
- [ ] No unresolved hard disqualifier on the recommendation
- [ ] `target_market.yaml` validates and its hash is recorded
- [ ] Every enabled Actor: identity, schema snapshot, adapter, contract tests, cost ceiling, retention rule, fallback, approval
- [ ] `oK6j2USS803j7db5K` still blocked, or discovered and approved through the runbook
- [ ] Policy pack complete: every `disclosure_matrix` applicability resolved by counsel in writing
- [ ] Credentials verified with the issuing authority, not merely on file
- [ ] Title partner has confirmed the primary **and** fallback exit in writing
- [ ] Buyer depth meets threshold with current buy boxes and issuer-verified funding
- [ ] Golden fixtures and regression suites pass
- [ ] Pilot budget, success criteria, and kill criteria approved
- [ ] Principal and compliance owner signed, as separate identities

**Sensitivity questions to answer before signing.** What breaks first if buyer
liquidity halves? If the primary Actor is unavailable for a month? If assignment
fees compress 25%? If the state legislates mid-pilot? A market whose case rests on
one unverified Actor is not a market.
