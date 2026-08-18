# Runbook — Apify Dataset Retention or Snapshot Loss

A Stage 01 run is not complete until its dataset is copied to approved private object storage, hashed, counted, and referenced by the run manifest.

If the provider dataset expires or a local snapshot is missing:

1. Block all records whose evidence chain depends only on the missing object.
2. Attempt recovery only through the recorded run/dataset and approved provider APIs.
3. Do not recreate evidence by claiming a new run is the old run.
4. If re-running, create a new run manifest and link it as replacement evidence with a new timestamp.
5. Investigate webhook/poller, object-storage, checksum, retention, and lifecycle-policy failures.
6. Restore only from verified backups and document hash reconciliation.
