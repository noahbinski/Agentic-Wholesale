# Configuration Lifecycle

The Strategy Studio gives an operator a usable way to author their own market
and operating assumptions while preserving one fact, one canonical home.

It is not a free-form YAML editor, and it is not a library of ready-made
strategies. This project ships **no approved market and no approved strategy**.
The default configuration is blank, `DRAFT`, and blocked — deliberately, because
a preconfigured real-estate strategy presented as ready is a claim nobody has
earned on the operator's behalf.

## Registration is an allowlist

`services/application_api/app/config_studio/catalog.py` registers each editable file with its owner role,
approval class, sensitivity, schema, and whether it is an activation dependency.

Recursively exposing every YAML file under `_config/` would make the editor's
reach an accident of the filesystem. A newly added configuration file is
read-only until somebody classifies it here.

Two registered files are marked `editable: false` — the disclosure matrix and
the contract field map. Legal text and field maps change through counsel review,
not a form, and the Studio refuses to open a draft on them with the owner named.

## Mutation classes

Every field and action in the interface belongs to one:

| Class | Meaning | Example |
|---|---|---|
| **A** Read-only canonical state | May be filtered, compared, annotated by a separate correction, or superseded — never overwritten | Property facts, calculation outputs, audit records |
| **B** Versioned configuration draft | Isolated draft, validation, diff, version bump, hash, impact, approval, then promotion | Target market, comp policy, scoring weights |
| **C** Structured operational proposal | The UI prepares; a deterministic service and a human gate decide | Source-run intent, comp exception, outreach draft |
| **D** Human-only external action | Authorized human, reauthentication where required, exact hash, server-side gate verification | Activating a market, sending a message, releasing a wire lock |
| **E** Never available | No control is rendered, at any permission level | Arbitrary Actor execution, gate override, model approval, wire details |

## The draft lifecycle

1. **Create** from the current canonical content, or from a blank shape.
2. **Lock**, with an owner and an expiry.
3. **Edit** structured fields. `_config/` is never written during editing.
4. **Client validation** for immediate feedback only.
5. **Server validation** is authoritative: JSON Schema where one is registered,
   plus semantic checks.
6. **Diff** by canonical path.
7. **Impact**: affected stages, approvals, and whether the market activation
   hash is invalidated.
8. **Version bump** — the final numeric segment increments. A scheme the Studio
   cannot express is refused rather than guessed at.
9. **Hash** the parsed canonical content.
10. **Review** binds to that exact hash.
11. **Revalidate** immediately before promotion.
12. **Promote** atomically, under the sequence below.
13. **Reactivation** is required wherever policy says the activation hash is
    invalidated.

A draft is a Layer 4 working artifact. While it exists, every gate still reads
the canonical value, and the draft has no effect on any decision. The payload
says so in `canonical_note`, and a test asserts the canonical hash is unchanged
after an edit.

### What editing costs you

Editing a reviewed draft returns it to `DRAFT` and drops its approvals. An
approval is a statement about specific bytes; if the artifact changes, the
approval no longer describes what would happen. The same rule invalidates an
outreach approval when the draft zone changes, expires a comp exception when an
input changes, and invalidates a market activation when its configuration
changes.

## Semantic validation

Beyond JSON Schema, the validator surfaces at edit time what the engine would
otherwise block at the gate. Every check restates a rule that already exists;
none introduces a threshold.

Most of them detect **absence**, because the operating system treats a null as a
question nobody has answered rather than as an absence of restriction:

- a footprint that names no county, city, or ZIP includes nothing;
- a null market regime blocks the offer rule rather than defaulting to baseline;
- an unresolved registration requirement is a block;
- an unresolved legal question blocks activation;
- a primary exit the closing partner has not confirmed blocks activation;
- a source enabled with no recorded approver, at Tier D, or with an unresolved
  Actor identity, is refused.

Each carries the reason code the engine would emit, so the message an operator
sees at edit time is the message they would have seen at the gate.

## Promotion

Ordering is the safety property.

1. Require `CONFIG_PROMOTE_LOCAL`.
2. Require the draft to be `IN_REVIEW`.
3. Refuse protected files outright.
4. Re-read the canonical file and compare its hash against the draft's base. A
   changed base is a `412` telling you to re-base and review the new diff.
5. Validate the draft content again.
6. Refuse if the author is also the approver, naming the required role and
   evidence.
7. Back up the exact prior bytes.
8. Render through a **round-trip YAML parser**, preserving comments and key
   order. Canonical files carry explanatory comments that are part of how an
   operator understands the policy; rewriting a whole file with default
   formatting because one number changed destroys that and makes every future
   diff unreadable.
9. Write a temporary file in the same directory, then `fsync`.
10. Re-parse and validate **that file**, not the in-memory value.
11. Atomically replace the original.
12. Clear the engine's configuration cache.
13. Re-read, re-hash, and run `doctor`.
14. **On any post-write failure, restore the exact prior bytes.** A
    half-promoted policy file is a value nobody chose, which is worse than a
    failed promotion.

Promotion writes locally only. Publishing to a remote repository is a deliberate
human action outside this application, and the response says so explicitly.

## Draft storage

`local_data/config_drafts/<draft-id>/` — gitignored, and explicitly
non-canonical.

```
manifest.json
revisions/<revision-id>/
  canonical.json      the proposed content
  content.sha256      its hash
  meta.json           reason, timestamps, previous hash
  validation.json     evidence, with tool and engine versions
  doctor.json         when doctor was run
  diff.json           against the canonical base
```

Every write is atomic — write, `fsync`, rename — so a crash mid-write leaves the
previous revision intact rather than a half-serialised one. Every revision is
immutable and retained.

Concurrency uses the revision id as an ETag. Two operators editing the same
draft get a `412` with both revisions, never a silent last-write-wins.

## Protected behaviour

These are displayed with their source path and rationale, and are never offered
as ordinary toggles. Rendering a switch for any of them would imply the
protection is negotiable:

never-granted tool capabilities · Tier D source prohibition · unresolved Actor
prohibition · whole-batch quarantine on contract failure · no source
access-control bypass · absent-is-not-permission · no model value as a
calculation input · protected-feature prohibition · audit append-only ·
`DO_NOT_CONTACT` absorbing · approval hash binding · no model approval · no
wire or bank storage · no automated proof-of-funds generation · no unverified
buyer counted toward depth · no arbitrary source or HTTP execution.

## Presentation metadata

`packages/config-ui-metadata` holds labels, grouping, mode, mutation class,
owner role, and a pointer to canonical documentation.

It holds **no** defaults, constraints, enums, formulas, or reason-code
behaviour. Those already exist in the canonical schema and the canonical file,
and a copy here would be a second source of truth that drifts.

`services/application_api/tests/test_config_ui_metadata.py` enforces both halves: every JSON pointer
resolves against the file it names, every help path exists, and no default,
constraint, enum, formula, or numeric policy value appears in the metadata.
