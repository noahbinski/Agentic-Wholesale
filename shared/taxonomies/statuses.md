# Status and Reason Codes

## Deal statuses

Canonical home: the `core.deal_status` enum in `data_model/schema.sql`. A state
that is not in that enum cannot be written, so the database is the control rather
than this list. `tests/test_orchestration.py` asserts the two stay in step.

**Forward path** — NEW, SOURCED, NORMALIZED, ENRICHED, SCREENED, UNDERWRITTEN_PRELIM, CONTACT_ELIGIBLE, OUTREACH_APPROVED, ENGAGED, VERIFIED, UNDERWRITTEN_FINAL, OFFER_APPROVED, OFFERED, CONTRACTED, DUE_DILIGENCE, DISPOSITION, CLOSING, CLOSED.

**Terminal and side states** — BLOCKED, REJECTED, DO_NOT_CONTACT, NO_AUTHORITY, WITHDRAWN, CANCELLED, TITLE_FAILED, BUYER_FAILED, FUNDING_FAILED, COMPLIANCE_HOLD, LEGAL_REVIEW, QUARANTINED, SOURCE_HOLD, MARKET_SUSPENDED.

Legal transitions between them are in `deal_state_machine.md`. The events that
record each transition are in `orchestration/events.yaml`.

## Minimum reason-code families

SOURCE_RIGHTS, DATA_QUALITY, IDENTITY_AUTHORITY, ECONOMICS, COMPS, REHAB, BUYER_LIQUIDITY, DNC_CONSENT, DISCLOSURE, LICENSE_REGISTRATION, CONTRACT, TITLE, OCCUPANCY, DISTRESS_OVERLAY, FUNDING, FRAUD_SECURITY, HUMAN_REVIEW.
