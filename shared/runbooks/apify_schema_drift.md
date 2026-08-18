# Runbook — Apify Schema Drift

## Trigger

Schema fingerprint mismatch; required paths disappear; types change; null/duplicate/error rates breach contract; or mapped values become implausible.

## Response

1. Quarantine the complete run before canonical upsert.
2. Keep the immutable raw snapshot and provider metadata.
3. Diff observed field paths/types against the approved snapshot and golden fixtures.
4. Determine whether the Actor build, input, source website, or adapter changed.
5. Do not auto-map a new field based only on its name.
6. Update the source-specific adapter, fixtures, output schema, and field contract in one reviewed change.
7. Re-run contract, normalization, comp, and provenance tests.
8. Human source owner approves the new snapshot/build before promotion.

Previously promoted records are not silently rewritten. Backfill requires a separate versioned migration and audit event.
