# Operator Application

An operator console for the Agentic Wholesale operating system, plus the narrow
application boundary that makes it truthful.

It is **additive**. It renders canonical state and calls the deterministic
engine; it decides nothing the engine decides, and it stores no second copy of
any fact.

## Start here

| If you want to | Read |
|---|---|
| Run it locally | [DEVELOPMENT.md](DEVELOPMENT.md) |
| Understand the shape | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Know what works and what does not | [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) |
| Author a market or a policy | [CONFIGURATION_LIFECYCLE.md](CONFIGURATION_LIFECYCLE.md) |
| Review the security posture | [SECURITY_MODEL.md](SECURITY_MODEL.md) |
| Deploy it | [DEPLOYMENT.md](DEPLOYMENT.md) |
| Build a screen | [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) |
| Know what may not be edited | [PROTECTED_BOUNDARIES.md](PROTECTED_BOUNDARIES.md) |
| See a route's contract and tests | [TRACEABILITY_MATRIX.md](TRACEABILITY_MATRIX.md) |
| Understand a choice | [IMPLEMENTATION_DECISIONS.md](IMPLEMENTATION_DECISIONS.md) |

## The one idea

Most of this application is an argument with a single failure mode: **an
interface that looks more capable than the system behind it.**

A dashboard showing zero deals when no database is connected. A disabled button
implying an override behind a permission. A progress bar moving toward a
completion nobody observed. A score of zero where a gate actually failed. A tidy
row that quietly picked a winner between two sources that disagree.

Each of those is a small lie that an operator will eventually act on. So:

- `NOT_CONFIGURED`, `BLOCKED_BY_POLICY`, and `UNSUPPORTED` are three different
  states with three different remedies, and are never merged into one grey
  control;
- a value that is unknown renders as unknown, with the reason, never as zero;
- a gate failure produces **no score**, not a low one;
- a blocked lead stays in the list, and in the denominator, with its reason code;
- a hypothesis is styled, labelled, and typed unlike a fact, and says it can
  never be a calculation input;
- both sides of a source conflict are shown, unreconciled;
- where a capability does not exist, no control is rendered — and the page says
  so in words.

Every one of those has a test.

## Quick start

```bash
pip install -r requirements.txt
pip install -e "services/application_api[dev]"
pnpm install --frozen-lockfile
make api-dev     # terminal 1
make dev         # terminal 2
```

Open <http://localhost:3000>. It will tell you that nothing is configured. That
is the correct answer for a fresh clone, and the interface explains, per
capability, what each missing piece would unlock.

## Verifying

```bash
make verify
```

The repository's own `doctor` and test suite run first. If they are red, the
application build is not the problem to solve.
