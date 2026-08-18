# Provider Outage

- Stop dependent stages; do not silently substitute an unapproved source.
- Preserve idempotency and last-good timestamp.
- Mark derived data stale according to policy.
- Retry with bounded exponential backoff.
- Escalate after SLA; require source-owner approval for fallback.
