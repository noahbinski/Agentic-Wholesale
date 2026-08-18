# Source-Specific Normalization

One module per promoted Actor, each declaring only the field paths that Actor
actually emits. `__init__.py` maps Actor ID to vocabulary; `../actor_adapter.py`
looks the vocabulary up and refuses any Actor that has none.

| Module | Actor | State |
|---|---|---|
| `redfin.py` | `4jJYDiYfxmj89iQh2` | Paths derived from the approved sample in `tests/fixtures/apify/redfin_active/` |
| `homes.py` | `xas1WwMuduwEYiZob` | **Unverified** — no bakeoff has run |
| `zillow.py` | `X46xKaa20oUA1fRiP` | **Unverified** — no bakeoff has run |

An unverified vocabulary is a starting point for the schema-snapshot review, not an
approved contract. Both unverified Actors are production-disabled.

## No generic mapper

Do not create one "best guess" mapper that tries every vendor's field names against
every vendor's output. It looks tolerant and behaves as a silent mis-mapper: while
the names happen to agree it produces plausible records, and the day one source
reuses another's field name for a different meaning, the wrong value lands in
canonical storage with provenance pointing confidently at the wrong path.

Redfin's `status` and Zillow's `homeStatus` are not one vocabulary because both
describe a listing. Redfin's `propertyId` and Zillow's `zpid` are not one identity
because both identify a home — the same physical property has a different ID at each
source, and reconciling them is Stage 02's work.

The practical payoff: when an Actor changes shape, its own paths stop resolving, the
contract test sees required paths disappear, and the batch quarantines. Under a
shared map another vendor's path quietly supplies a substitute and nothing fires.

`tests/test_apify_adapter.py` asserts no two Actors share a vocabulary, and that a
Zillow-shaped item does not adapt through the Redfin vocabulary.

## Adapter requirements

1. Preserve the exact Actor, run, dataset, raw object, item index/hash, source URL, source ID, fetch time, schema fingerprint, and adapter version.
2. Preserve source-specific price, status, sold date, and listing identity until Stage 02 resolves them.
3. Mark all output as preliminary and unverified.
4. Reject or warn on missing critical identity fields.
5. Never infer ownership, seller authority, final sale price, contact permission, property condition, or legal status.
6. Quarantine a run when required field paths disappear, types change, null rates exceed limits, or row counts deviate beyond approved thresholds.
7. Convert only facts permitted by the source registry; drop restricted media/description/contact fields before canonical promotion.

## Adding an Actor

Add a module with `ACTOR_ID`, `SOURCE_NAME`, and `FIELD_PATHS`, register it in
`__init__.py`, and add a golden fixture under `tests/fixtures/apify/`. Widening
another Actor's path list instead is the shortcut this package exists to prevent.
