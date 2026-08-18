# Reason Codes

Every block, hold, rejection, exclusion, and escalation carries a reason code. A code is `FAMILY.SPECIFIC`. Families are declared in `statuses.md`; the specific codes below are the complete enumerated set.

A stage that stops without a code, or with a code not on this list, fails validation.

## SOURCE_RIGHTS

| Code | Meaning |
|---|---|
| `SOURCE_RIGHTS.NO_REGISTRY_ENTRY` | Source has no entry in `_config/data_sources/registry.yaml` |
| `SOURCE_RIGHTS.SOURCE_DISABLED` | Registry entry exists but `enabled: false` |
| `SOURCE_RIGHTS.PURPOSE_NOT_APPROVED` | Requested purpose is outside `intended_purposes` |
| `SOURCE_RIGHTS.TERMS_REVIEW_EXPIRED` | `review_by` has passed |
| `SOURCE_RIGHTS.TERMS_CHANGED` | Source terms changed; posture under review |
| `SOURCE_RIGHTS.TIER_D_BLOCKED` | Source is Tier D |
| `SOURCE_RIGHTS.ACTOR_UNRESOLVED` | Actor identity not established |
| `SOURCE_RIGHTS.FIELD_NOT_ALLOWED` | Field outside the source's allowlist |
| `SOURCE_RIGHTS.CONTACT_USE_NOT_PERMITTED` | `contact_outreach_use_allowed` is false |
| `SOURCE_RIGHTS.DISPLAY_NOT_PERMITTED` | Redisplay or redistribution not permitted |
| `SOURCE_RIGHTS.MEDIA_RIGHTS_ABSENT` | Photo or description lacks a rights record |
| `SOURCE_RIGHTS.RETENTION_EXCEEDED` | Record past its retention limit |
| `SOURCE_RIGHTS.ACCESS_CONTROL_ENCOUNTERED` | CAPTCHA, auth wall, or block encountered — stop, never circumvent |
| `SOURCE_RIGHTS.GEOGRAPHY_OUT_OF_SCOPE` | Requested geography outside the approved footprint |

## DATA_QUALITY

| Code | Meaning |
|---|---|
| `DATA_QUALITY.SCHEMA_DRIFT` | Fingerprint mismatch against the approved snapshot |
| `DATA_QUALITY.REQUIRED_FIELD_MISSING` | A contract-required path is absent |
| `DATA_QUALITY.TYPE_CHANGED` | A field's type changed |
| `DATA_QUALITY.NULL_RATE_EXCEEDED` | Null rate above the contract threshold |
| `DATA_QUALITY.DUPLICATE_RATE_EXCEEDED` | Duplicate rate above threshold |
| `DATA_QUALITY.COUNT_MISMATCH` | Provider count, local count, and snapshot count disagree |
| `DATA_QUALITY.HASH_VERIFICATION_FAILED` | Snapshot hash does not verify |
| `DATA_QUALITY.SNAPSHOT_NOT_DURABLE` | Raw snapshot could not be persisted and verified |
| `DATA_QUALITY.DATASET_UNAVAILABLE` | Provider dataset missing or expired before capture |
| `DATA_QUALITY.OUT_OF_MARKET_LEAKAGE` | Records outside the requested geography above threshold |
| `DATA_QUALITY.STALE_RECORD` | Newest evidence older than the market's freshness policy |
| `DATA_QUALITY.SOURCE_CONFLICT_UNRESOLVED` | Sources disagree on a material fact |
| `DATA_QUALITY.IMPLAUSIBLE_VALUE` | Value outside plausible bounds |
| `DATA_QUALITY.MISSING_FEATURE_LIMIT` | Too many scoring features missing |
| `DATA_QUALITY.PROPERTY_TYPE_EXCLUDED` | Property type outside the approved asset scope |

## IDENTITY_AUTHORITY

| Code | Meaning |
|---|---|
| `IDENTITY_AUTHORITY.PROPERTY_IDENTITY_UNRESOLVED` | Canonical property identity below confidence threshold |
| `IDENTITY_AUTHORITY.PARCEL_CONFLICT` | Conflicting parcel or APN data |
| `IDENTITY_AUTHORITY.MERGE_BELOW_THRESHOLD` | Proposed entity merge below the auto-merge threshold |
| `IDENTITY_AUTHORITY.OWNER_UNRESOLVED` | Owner cannot be established from evidence |
| `IDENTITY_AUTHORITY.OWNERSHIP_CONFLICT` | Sources disagree on ownership |
| `IDENTITY_AUTHORITY.SIGNER_AUTHORITY_UNVERIFIED` | Signer's authority to convey not established |
| `IDENTITY_AUTHORITY.ENTITY_AUTHORITY_MISSING` | Entity, trust, or POA authority document absent |
| `IDENTITY_AUTHORITY.PROBATE_AUTHORITY_AMBIGUOUS` | Personal representative authority unclear |
| `IDENTITY_AUTHORITY.RIGHT_PARTY_CONFIDENCE_LOW` | Contact candidate not confidently tied to the owner |
| `IDENTITY_AUTHORITY.CAPACITY_CONCERN` | Possible capacity issue — human and counsel escalation |

## ECONOMICS

| Code | Meaning |
|---|---|
| `ECONOMICS.BELOW_MINIMUM_FEE` | Conservative fee below the minimum |
| `ECONOMICS.NEGATIVE_CONSERVATIVE_CASE` | Conservative case is negative |
| `ECONOMICS.NEGATIVE_COMBINED_DOWNSIDE` | Combined-downside sensitivity is negative |
| `ECONOMICS.EARNEST_MONEY_EXCEEDS_LIMIT` | Earnest money above the risk-appetite ceiling |
| `ECONOMICS.HOLDING_PERIOD_EXCEEDS_LIMIT` | Timeline beyond the maximum days to close |
| `ECONOMICS.NO_CREDIBLE_FALLBACK_EXIT` | No second exit clears the minimum |
| `ECONOMICS.COST_CAP_REACHED` | Run, daily, or monthly source budget reached |
| `ECONOMICS.UNIT_ECONOMICS_FAIL` | Cost per underwritable opportunity outside policy |
| `ECONOMICS.COST_MODEL_UNRECONCILED` | Itemized and rolled-up buyer costs disagree |
| `ECONOMICS.COSTS_NOT_CONFIRMED_BY_TITLE_PARTNER` | Cost book not confirmed by a title or closing partner |
| `ECONOMICS.MARKET_REGIME_UNSET` | No approved market regime, so no discount factor can be selected |
| `ECONOMICS.BUYER_PROFIT_BELOW_FLOOR` | Buyer net profit at the offer is below the pressure-test floor |
| `ECONOMICS.OFFER_ABOVE_STRESS_CEILING` | The rule offer exceeds what survives the stressed case; it holds only if the repair estimate does |

## COMPS

| Code | Meaning |
|---|---|
| `COMPS.INSUFFICIENT_COUNT` | Below the stage's minimum comp count |
| `COMPS.INSUFFICIENT_CORROBORATION` | Below the corroborated-comp minimum |
| `COMPS.DISPERSION_EXCEEDED` | Comp dispersion above the ceiling |
| `COMPS.ADJUSTMENT_CEILING_EXCEEDED` | Required adjustment exceeds the cap |
| `COMPS.NO_ARMS_LENGTH_CANDIDATES` | No arms-length candidates survive filtering |
| `COMPS.SOLD_RECORD_UNCORROBORATED` | Sold evidence remains a candidate only |
| `COMPS.STRICT_BAND_COMPLIANCE_FAILED` | Too few comps inside the strict radius, recency, and size bands |
| `COMPS.RENOVATED_GRADE_EVIDENCE_MISSING` | ARV rests on comps that are not renovated top-of-market sales |
| `COMPS.SUBMARKET_BOUNDARY_UNDEFINED` | No defined submarket boundary for this property |
| `COMPS.POLICY_EXCEPTION_REQUIRED` | Proceeding requires a named human exception |

## REHAB

| Code | Meaning |
|---|---|
| `REHAB.CONDITION_UNKNOWN` | Condition profile is `UNKNOWN` |
| `REHAB.EVIDENCE_BELOW_MINIMUM` | Evidence tier insufficient for a binding offer |
| `REHAB.STRUCTURAL_OPINION_REQUIRED` | Structural scope without a professional opinion |
| `REHAB.PLACEHOLDER_COSTS_NOT_CALIBRATED` | Local cost index not approved |
| `REHAB.SCREENING_BAND_NOT_VALID_FOR_OFFER` | Screening band used where a scope is required |
| `REHAB.UNCERTAINTY_EXCEEDS_LIMIT` | Rehab uncertainty above the risk-appetite ceiling |
| `REHAB.COMPONENT_NOT_IN_CATALOG` | A scope item has no priced component; it cannot be costed at zero |
| `REHAB.EVIDENCE_TIER_UNRECOGNIZED` | A scope item names an evidence tier outside the ladder |
| `REHAB.NO_REPAIR_BASIS` | Neither a component scope nor a per-sqft basis is available |

## BUYER_LIQUIDITY

| Code | Meaning |
|---|---|
| `BUYER_LIQUIDITY.DRY_CELL` | Zero verified buyers in the cell |
| `BUYER_LIQUIDITY.BELOW_SOURCING_THRESHOLD` | Depth below the sourcing minimum |
| `BUYER_LIQUIDITY.BELOW_CONTRACT_THRESHOLD` | Depth below the contracting minimum |
| `BUYER_LIQUIDITY.PROOF_OF_FUNDS_STALE` | Matching buyers' funding evidence expired |
| `BUYER_LIQUIDITY.BUY_BOX_STALE` | Matching buy boxes past their staleness window |
| `BUYER_LIQUIDITY.CONCENTRATION_LIMIT` | Single-buyer concentration above the limit |
| `BUYER_LIQUIDITY.NO_BACKUP_BUYER` | Backup required but unavailable |
| `BUYER_LIQUIDITY.BUYER_SUSPENDED` | Matching buyer is suspended |

## DNC_CONSENT

| Code | Meaning |
|---|---|
| `DNC_CONSENT.NATIONAL_DNC_LISTED` | Number on the national registry without a basis |
| `DNC_CONSENT.STATE_DNC_LISTED` | Number on a state registry without a basis |
| `DNC_CONSENT.INTERNAL_SUPPRESSION` | Entity suppressed internally |
| `DNC_CONSENT.PRIOR_OPT_OUT` | Prior opt-out on record |
| `DNC_CONSENT.NO_CONSENT_BASIS` | Channel requires consent; none recorded |
| `DNC_CONSENT.CONSENT_EXPIRED` | Consent expired or out of scope |
| `DNC_CONSENT.CONSENT_EXPIRY_UNKNOWN` | Consent recorded with no expiry; undated consent is not current consent |
| `DNC_CONSENT.DNC_DATA_STALE` | Suppression data older than the refresh requirement |
| `DNC_CONSENT.OUTSIDE_CALLING_WINDOW` | Outside the recipient's permitted window |
| `DNC_CONSENT.FREQUENCY_CAP_REACHED` | Contact cap for the entity reached |
| `DNC_CONSENT.CHANNEL_BLOCKED_BY_POLICY` | Channel blocked at platform or market level |
| `DNC_CONSENT.PHONE_TYPE_RESTRICTED` | Phone type restricted for this channel |
| `DNC_CONSENT.RECORDING_CONSENT_ABSENT` | Recording without the required consent |
| `DNC_CONSENT.ELIGIBILITY_EXPIRED` | Eligibility decision expired before send |

## DISCLOSURE

| Code | Meaning |
|---|---|
| `DISCLOSURE.REQUIRED_MISSING` | A required disclosure was not delivered |
| `DISCLOSURE.APPLICABILITY_UNRESOLVED` | Counsel has not determined applicability |
| `DISCLOSURE.BLOCK_VERSION_EXPIRED` | Disclosure block past its review date |
| `DISCLOSURE.BLOCK_ALTERED` | Rendered text does not match the approved block |
| `DISCLOSURE.OUT_OF_ORDER_DELIVERY` | Delivered after its required anchor |
| `DISCLOSURE.SIGNATURE_MISSING` | Required signature absent |
| `DISCLOSURE.TEMPLATE_NOT_APPROVED` | Template not approved for this jurisdiction |

## LICENSE_REGISTRATION

| Code | Meaning |
|---|---|
| `LICENSE_REGISTRATION.MARKET_NOT_ACTIVATED` | Market status is not `APPROVED` |
| `LICENSE_REGISTRATION.CONFIGURATION_HASH_MISMATCH` | Config hash differs from the activation record |
| `LICENSE_REGISTRATION.POLICY_PACK_MISSING` | No certified pack for the jurisdiction |
| `LICENSE_REGISTRATION.POLICY_PACK_EXPIRED` | Pack past its review date |
| `LICENSE_REGISTRATION.CREDENTIAL_MISSING` | Required license or registration absent |
| `LICENSE_REGISTRATION.CREDENTIAL_EXPIRED` | Credential expired or suspended |
| `LICENSE_REGISTRATION.NO_TITLE_PARTNER` | No partner supporting the intended exits |
| `LICENSE_REGISTRATION.COUNSEL_CERTIFICATION_MISSING` | Certification absent or unsigned |
| `LICENSE_REGISTRATION.LOCAL_OVERLAY_UNRESOLVED` | Local overlay incomplete for this geography |

## CONTRACT

| Code | Meaning |
|---|---|
| `CONTRACT.TEMPLATE_EXPIRED` | Approved template past its review date |
| `CONTRACT.PROTECTED_CLAUSE_CHANGED` | Protected text differs from the approved template |
| `CONTRACT.CLAUSE_ADDED` | Clause added by a counterparty |
| `CONTRACT.CLAUSE_REMOVED` | Clause removed |
| `CONTRACT.NONASSIGNABLE_FOR_INTENDED_EXIT` | Assignment language does not permit the exit |
| `CONTRACT.MARKETING_RIGHTS_INSUFFICIENT` | Contract does not permit the planned marketing |
| `CONTRACT.AMBIGUOUS_TERM` | Ambiguity requiring counsel |
| `CONTRACT.PRICE_OUTSIDE_AUTHORITY` | Price or term outside the approved envelope |
| `CONTRACT.MISSING_SIGNATURE_OR_INITIAL` | Execution incomplete |
| `CONTRACT.DEADLINE_MISSED` | A registered deadline passed |
| `CONTRACT.CANCELLATION_WINDOW_ACTIVE` | Statutory cancellation period running |
| `CONTRACT.RESCISSION_EXERCISED` | Seller exercised a rescission right |

## TITLE

| Code | Meaning |
|---|---|
| `TITLE.COMMITMENT_NOT_RECEIVED` | Commitment outstanding past SLA |
| `TITLE.EXCEPTION_UNRESOLVED` | Open exception without an owner or date |
| `TITLE.LIEN_OR_JUDGMENT` | Lien or judgment requiring cure |
| `TITLE.UNCURABLE_DEFECT` | Defect that cannot be cured in the timeline |
| `TITLE.AUTHORITY_DEFECT` | Chain-of-title or authority defect |
| `TITLE.CURE_COST_EXCEEDS_ECONOMICS` | Cure cost breaks the underwriting |
| `TITLE.SURVEY_ISSUE` | Boundary, encroachment, or access issue |
| `TITLE.MUNICIPAL_LIEN` | Municipal, code, or utility lien |

## OCCUPANCY

| Code | Meaning |
|---|---|
| `OCCUPANCY.UNKNOWN` | Occupancy not established |
| `OCCUPANCY.TENANT_RIGHTS_UNRESOLVED` | Tenant protections not analyzed |
| `OCCUPANCY.LEASE_DOCUMENTS_MISSING` | Leases not produced |
| `OCCUPANCY.ACCESS_DENIED` | Access denied past the contingency deadline |
| `OCCUPANCY.HOLDOVER_OR_SQUATTER` | Unauthorized occupant |
| `OCCUPANCY.RIGHT_OF_FIRST_REFUSAL` | Tenant or third-party ROFR may apply |

## DISTRESS_OVERLAY

| Code | Meaning |
|---|---|
| `DISTRESS_OVERLAY.POLICY_MISSING` | Distress signal present, market policy absent |
| `DISTRESS_OVERLAY.ATTORNEY_REVIEW_REQUIRED` | Required review not completed |
| `DISTRESS_OVERLAY.COOLING_OFF_ACTIVE` | Statutory cooling-off period running |
| `DISTRESS_OVERLAY.FORECLOSURE_TIMELINE_RISK` | Foreclosure timeline conflicts with the plan |
| `DISTRESS_OVERLAY.VULNERABILITY_CONCERN` | Human and counsel escalation |

## FUNDING

| Code | Meaning |
|---|---|
| `FUNDING.PROOF_OF_FUNDS_UNVERIFIED` | Funding evidence not verified with the issuer |
| `FUNDING.PROOF_OF_FUNDS_EXPIRED` | Funding evidence stale |
| `FUNDING.DEPOSIT_NOT_FUNDED` | Deposit late, short, or absent |
| `FUNDING.TRANSACTIONAL_FUNDING_UNAVAILABLE` | Double-close funding not arranged |
| `FUNDING.BUYER_FINANCING_FAILED` | Buyer financing fell through |
| `FUNDING.SETTLEMENT_VARIANCE_UNEXPLAINED` | Variance above threshold |

## FRAUD_SECURITY

| Code | Meaning |
|---|---|
| `FRAUD_SECURITY.WIRE_INSTRUCTION_CHANGE` | Wire change detected — transaction locked |
| `FRAUD_SECURITY.DOMAIN_ANOMALY` | Sender domain anomaly or look-alike |
| `FRAUD_SECURITY.DOCUMENT_ALTERATION_REQUEST` | Request to alter, backdate, or omit |
| `FRAUD_SECURITY.FABRICATED_FUNDING_REQUEST` | Request to produce false funding evidence |
| `FRAUD_SECURITY.UNAUTHORIZED_ACCESS_REQUEST` | Request for unauthorized property access |
| `FRAUD_SECURITY.PROMPT_INJECTION_DETECTED` | Instructions embedded in external content |
| `FRAUD_SECURITY.TOOL_CALL_OUTSIDE_ALLOWLIST` | Attempted call outside the stage allowlist |
| `FRAUD_SECURITY.CREDENTIAL_EXPOSURE` | Secret exposed or suspected exposed |
| `FRAUD_SECURITY.IDEMPOTENCY_VIOLATION` | Duplicate external action prevented |

## HUMAN_REVIEW

| Code | Meaning |
|---|---|
| `HUMAN_REVIEW.GATE_PENDING` | Awaiting a required approval |
| `HUMAN_REVIEW.APPROVAL_EXPIRED` | Approval expired before the action |
| `HUMAN_REVIEW.APPROVAL_HASH_MISMATCH` | Artifact changed after approval |
| `HUMAN_REVIEW.EXCEPTION_REQUESTED` | Policy exception awaiting decision |
| `HUMAN_REVIEW.ESCALATED_TO_COUNSEL` | Routed to legal |
| `HUMAN_REVIEW.OPERATOR_OVERRIDE_RECORDED` | Human overrode a soft recommendation |
| `HUMAN_REVIEW.MODEL_ABSTAINED` | Model declined to answer for insufficient evidence |

## Usage rules

- One **primary** code per stop. Additional contributing codes go in a secondary list.
- Codes are stable identifiers. Renaming one is a breaking change requiring a migration.
- A code never carries free-text meaning; the detail belongs in the artifact.
- `HUMAN_REVIEW.OPERATOR_OVERRIDE_RECORDED` can never override a hard gate. Hard gates have no override path.
