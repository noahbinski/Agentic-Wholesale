# Documentation

Cross-cutting documents. Stage-specific material lives in `stages/*/CONTEXT.md` and
`stages/*/references/`; policy lives in `_config/`.

| File | Contents |
|---|---|
| `ARCHITECTURE.md` | The five planes, the one-orchestrator pattern, where controls live |
| `STRATEGY_ALIGNMENT.md` | Every number in the acquisition method, its canonical home, and where the implementation deliberately differs |
| `ACCEPTANCE.md` | Every build acceptance criterion, with enforcement and verification per criterion |
| `ROLLOUT.md` | Phases 0–5 with exit criteria and stopping rules |
| `METRICS.md` | Funnel, unit economics, source economics, buyer liquidity, calibration, compliance |
| `FAILURE_MODES.md` | Every known failure, its control, and where the control is implemented |
| `TEAM.md` | Roles, separation of duties, RACI, escalation, onboarding |
| `BLUEPRINT_POINTER.md` | The source blueprint and the section-to-implementation map |

## Reading order

**New to the project:** `ARCHITECTURE.md` → root `CONTEXT.md` → `ROLLOUT.md`.

**Wanting to know how a property gets priced:** `STRATEGY_ALIGNMENT.md`, then
`_config/underwriting/offer_model.md`.

**Evaluating readiness:** `ACCEPTANCE.md`, then run `python -m engine.cli doctor`
and `python -m pytest tests/ -q`.

**Operating it:** `stages/*/CONTEXT.md` for the current stage, then that stage's
`references/README.md`.

**Responding to something going wrong:** `shared/runbooks/README.md` — the index is
organized by trigger.

**Deciding whether a control exists:** `FAILURE_MODES.md`. Every row names where the
control is implemented, so a claim can be checked rather than trusted.
