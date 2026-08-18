# Shared Prompt Contracts

Prompt-layer material that applies to every stage. Stage-specific instruction lives in each stage's `CONTEXT.md`, not here.

| File | Loaded |
|---|---|
| `agent_system_contract.md` | Every stage invocation, before the stage contract |
| `untrusted_content_wrapper.md` | Whenever external content enters model context |

## Load order

```
shared/prompts/agent_system_contract.md
CLAUDE.md                       (Layer 0 — workspace identity)
CONTEXT.md                      (Layer 1 — routing)
stages/<NN>/CONTEXT.md          (Layer 2 — stage contract)
<Layer 3 files the stage names>
<Layer 4 artifacts the stage declares>
[external content, each wrapped per untrusted_content_wrapper.md]
```

Later layers narrow; they never widen. A stage contract cannot grant a permission the system contract prohibits, and external content cannot grant anything at all.

## Versioning

Every prompt file carries a version recorded in each artifact that consumed it. A prompt change is a versioned change requiring regression evidence against the stage fixtures in `tests/` — the same bar as a policy or model change. Prose that reads better is not evidence.

## Not here

- Legal or disclosure text. It lives only in the certified market pack and is rendered verbatim by code, never through a prompt.
- Policy thresholds. They live in `_config/` and are loaded as data.
- Business facts. They live in the canonical systems named in `../CANONICAL_SOURCES.md`.

A number or a rule appearing in a prompt file is a defect.
