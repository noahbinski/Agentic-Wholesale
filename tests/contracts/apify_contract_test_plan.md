# Apify Actor Contract Test Plan

For every promoted Actor/build/task/purpose/market combination:

1. Resolve exact Actor identity and owner.
2. Snapshot current input schema and approved input.
3. Run a low-cap fixture in one included and one excluded geography.
4. Confirm asynchronous lifecycle, run identity persistence, dataset retrieval, pagination, record count, and SHA-256.
5. Inventory all recursively observed field paths/types and generate a schema fingerprint.
6. Validate source-specific required paths and semantic samples for URL, ID, status, price, address, property type, dates, beds/baths/area, and coordinates.
7. Measure null, parse-error, duplicate, pagination-overlap, out-of-market, stale, and anomalous-value rates.
8. Verify forbidden media/creative/contact fields are not promoted.
9. Confirm adapter output is preliminary and carries Actor/run/dataset/item/evidence provenance.
10. Confirm sold results remain comp candidates and fail closed when corroboration is absent.
11. Trigger controlled schema/type/path drift and verify complete-run quarantine.
12. Trigger budget, item, timeout, failed-run, webhook duplicate, retry, and missing-dataset cases.
13. Verify the registered fallback cannot run outside its own source-purpose approval.
14. Record run cost, cost per unique usable candidate, throughput, and expected monthly cost.
15. Human source owner signs the snapshot/build/adapter/test manifest before production promotion.
