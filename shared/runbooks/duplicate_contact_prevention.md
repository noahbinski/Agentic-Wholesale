# Duplicate Contact Prevention

- One contact ledger per canonical contact/entity.
- Re-check eligibility and suppression at send time.
- Use deterministic idempotency key: organization + campaign/action + contact + channel + approved draft version.
- Treat ambiguous duplicate owner/contact clusters as blocked.
- Apply opt-out before acknowledging any queued send.
