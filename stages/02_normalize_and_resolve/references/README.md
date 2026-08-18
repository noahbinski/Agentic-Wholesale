# Stage 02 — Normalization, Entity Resolution, and Deduplication: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `shared/taxonomies/property_types.yaml`, `listing_status_map.yaml`
- `shared/schemas/canonical_property.schema.json`, `entity_resolution.schema.json`
- `engine/resolution/` — address normalization, blocking, scoring, clustering

## What belongs here

County-specific address quirks, APN format notes, submarket boundary definitions,
and worked examples of merges that were held for review and why.

## Stage-local aids

**Merge review guidance.** The engine holds anything below the auto-merge
threshold. A reviewer deciding a held cluster should ask:

1. Is the unit number present on one side and absent on the other? That is a data
   gap, not evidence of a match. Two apartments merged into one property corrupts
   every downstream number invisibly.
2. Do the parcel numbers come from the same county? The same APN string exists in
   many counties.
3. Does a material fact disagree — living area, year built, property type? Merge if
   identity is confident, but the conflict stays visible; it never gets resolved by
   preferring the more convenient value.
4. Is either side an ambiguous sentinel (`SMALL_MULTIFAMILY_AMBIGUOUS`,
   `MANUFACTURED_AMBIGUOUS`)? Resolve the type from assessor or title data first.

**Never** merge to shorten the queue. An unmerged pair costs a duplicate review; a
wrong merge costs a wrong contract.
