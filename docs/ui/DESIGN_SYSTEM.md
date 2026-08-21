# Design System

This is an operational console. It optimises, in order, for correctness,
traceability, fast scanning, clear action boundaries, low cognitive load,
predictable interaction, accessibility — and visual polish only once those hold.

There are no gradients, no glassmorphism, no hero areas, no decorative
animation, no gamification, and no metric theatre. Every one of those competes
with the thing this interface exists to do, which is let an operator see exactly
what is true and exactly what they may do about it.

## Tokens

One definition per token, in `packages/ui/src/tokens.css`. A feature component
that hard-codes a status colour has created a second definition, and the two
will diverge — so the rule is mechanical: status colour comes from a semantic
token, always.

| Token | Value | Use |
|---|---|---|
| `canvas` | `#F7F8FA` | Application background |
| `surface` | `#FFFFFF` | Panels, tables, drawers |
| `surface-sunken` | `#F2F4F7` | Inset areas, code, metadata strips |
| `ink` | `#111827` | Primary text |
| `ink-secondary` | `#5F6B7A` | Metadata and descriptions |
| `ink-tertiary` | `#646E7C` | De-emphasised metadata |
| `line` | `#DDE2E8` | Dividers and field outlines |
| `action` | `#1F5F4A` | Safe primary actions, active navigation |
| `info` | `#245FB3` | Informational states and links |
| `warning` | `#8C4E00` | Stale, expiring, thin evidence |
| `critical` | `#B42318` | Hard blocks, suspension, lock |
| `success` | `#237A4B` | Verified passes, completed states |
| `muted` | `#5D6675` | Unknown, not evaluated, unsupported |
| `synthetic` | `#6B3FA0` | Synthetic demo data only |

**Three of these are darker than the shade that first looked right.** `warning`,
`muted`, and `ink-tertiary` were each measured below 4.5:1 against their own
background at the 12px size they are actually used at. They are now 5.8:1,
5.2:1, and 5.2:1. Contrast is checked by `apps/web/tests/e2e/accessibility.spec.ts` on
every route, so a future palette change that loses this fails rather than ships.

`synthetic` is deliberately unlike every operational colour. Fabricated data
should never be mistakable for a real record at a glance.

## Typography

- System sans stack for prose.
- Monospace for identifiers, hashes, schema paths, config pointers, reason
  codes, and exact numeric formulas. These are things an operator copies, and a
  proportional font makes transcription errors likelier.
- Page title 26px · section 18px · body 14px · table 13px · metadata 12px.
- Tabular numerals globally, so figures align column-wise and a column of money
  can be scanned rather than read.
- `.wos-mono` sets `overflow-wrap: anywhere`. Reason codes and hashes contain no
  spaces, and without it a single long identifier sets the minimum width of its
  column and forces the page into horizontal scroll.

## Layout

- Left navigation ~240px, collapsible below 1024px.
- Persistent context bar, 48–56px, sticky.
- Main content capped at 1600px; wide tables scroll inside their own region.
- 8px spacing increments (`--spacing: 0.25rem`, so `gap-2` is 8px).
- One primary column plus a contextual panel, rather than grids of many cards.
- Critical blocks and holds render before charts and secondary content, always.

### Responsive

| Width | Behaviour |
|---|---|
| ≥1280px | Full navigation, tables, split panes |
| 768–1279px | Collapsed navigation, reduced columns |
| <768px | Triage and review priority |

Below 768px an operator can read status, approvals, deadlines, and evidence, and
can still reach an opt-out, a source kill, or a wire lock. Complex configuration,
comp, clause-diff, and financial workbenches are **not** squeezed into unsafe
mobile controls; they explain that they need a wider screen. A cramped contract
editor is how a wrong clause gets approved.

## Motion

Transitions are under 200ms and functional. Skeletons appear only for short
reads.

**No component animates a percentage toward completion.** Long operations render
`OperationStepper`: named lifecycle steps with real timestamps. Where progress is
genuinely unknowable, the honest display is the current step, elapsed time, the
last provider event, and the next reconciliation time. `prefers-reduced-motion`
reduces every duration to effectively zero.

## Status

Every status resolves through `packages/ui/src/status.ts`, which enforces two
rules.

**Never colour alone.** Each tone carries a text label and a glyph. The glyph is
`aria-hidden` — the label carries the meaning; the glyph is what makes the badge
survive greyscale and colour vision deficiency.

**Distinctions are preserved.** `NOT_CONFIGURED` and `BLOCKED_BY_POLICY` are
different tones with different words, because they lead an operator to different
actions: one is installation work, the other is a compliance decision.
`UNSUPPORTED` says "does not exist" rather than "unavailable", because
"unavailable" invites a search for the thing that would make it available.

An unrecognised status resolves to a neutral entry that says it is unrecognised,
rather than to a confident-looking default. A status this build does not know is
itself information.

## Components

Built before feature pages, because they are the system's shared vocabulary.

| Component | Responsibility |
|---|---|
| `StatusBadge` | Colour, glyph, and text for one status |
| `CapabilityBanner` | State, consequence, required adapter, remediation |
| `CapabilityGate` | Renders children, or **omits** them — never a disabled control |
| `ReasonPanel` | Primary code, contributing codes, exact detail, governing policy, owner |
| `ReasonCodeBadge` / `ReasonCodeDetail` | Resolves a code, or says the taxonomy does not define it |
| `ProvenanceLink` | One interaction from a value to its lineage, or the reason it is unreachable |
| `UntrustedContent` | External text as a text node, visibly framed |
| `SourceConflictPanel` | Every source assertion, unreconciled |
| `FactKindBadge` | FACT · ESTIMATE · HYPOTHESIS · UNKNOWN, weighted differently |
| `RangeValue` | Low, base, high together — never collapsed to one bold number |
| `UnknownValue` | Reads as unknown, never as zero |
| `HashDisplay` | Shortened for scanning, full value in the DOM |
| `VersionPill` | Path, version, hash, status, with an attention state |
| `OperationStepper` | Observed lifecycle steps and timestamps |
| `ArtifactDiffViewer` | Path-level diff with impact classification |
| `ScrollableRegion` | A wide table a keyboard can actually reach |
| `EmptyState` / `Panel` / `DefinitionRow` | Shared shells |
| `DoesNotExistNotice` | States an absence without offering a control for it |

## Accessibility

WCAG 2.2 AA across every core workflow, verified by axe on all sixteen principal
routes plus keyboard, focus, responsive, and reduced-motion checks.

Required behaviour:

- complete keyboard navigation, with a skip link as the first tab stop;
- visible focus, always — an operator working through an approval must never
  lose their place;
- one `h1` and one `main` per page, semantic landmarks throughout;
- status conveyed by text and glyph, never colour alone;
- tables carry accessible names via `<caption>`;
- horizontally scrollable regions are focusable and labelled;
- screen-reader text accompanies every abbreviated value — a shortened hash
  announces its full value, a range announces low, base, and high;
- no hover-only information;
- reduced-motion support;
- zoom to 200% without loss of function;
- no horizontal page scroll at 390px.

Automated checks do not replace a manual keyboard and screen-reader pass before
release. They catch regressions; a person still has to confirm the experience.

## Writing

The interface is prose, and the prose is part of the safety model.

- Say what is true, then what it costs, then what resolves it. A banner that
  only says something is off teaches operators to ignore banners.
- Prefer the specific verb: *Start approved source run*, *Grant approval for
  this hash*. Never *Continue*.
- Name the owner of a block. A reason with no owner is a dead end.
- Where a capability does not exist, say so plainly and do not render a control.
  A disabled button implies an override behind a permission.
