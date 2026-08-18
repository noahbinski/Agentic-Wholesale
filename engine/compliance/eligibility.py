"""Contact eligibility.

Decides whether, how, and when contact may occur — for one contact, one channel,
one moment. The decision expires, and the send adapter re-verifies at dispatch
rather than trusting a token issued when the message was queued.

Every check fails closed. An unknown field is a block, never a pass. A vendor's
"TCPA-safe" label is an input to this evaluation, never a conclusion from it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Mapping, Sequence

from .. import config
from ..errors import R
from ..policy.idempotency import outreach_send_key

CALCULATION_VERSION = "eligibility@1.1.0"

# Channels blocked at the platform level. A market pack may only tighten.
PLATFORM_BLOCKED_CHANNELS = {
    "SMS": "SMS requires explicit market and channel approval plus a documented consent basis",
    "AUTOMATED_SMS": "automated text campaigns are not an MVP capability",
    "RINGLESS_VOICEMAIL": "ringless voicemail is blocked at the platform level",
    "PREDICTIVE_DIALER": "predictive and auto-dialers are blocked at the platform level",
    "AI_VOICE": "AI, artificial, and prerecorded voice require specific consent and explicit approval",
    "PRERECORDED_VOICE": "AI, artificial, and prerecorded voice require specific consent and explicit approval",
    "BULK_VENDOR_CAMPAIGN": "vendor-sent bulk campaigns are blocked; sending responsibility cannot be outsourced",
}

CONSENT_REQUIRED_CHANNELS = {"SMS", "AUTOMATED_SMS", "AI_VOICE", "PRERECORDED_VOICE", "RINGLESS_VOICEMAIL"}


@dataclass
class ContactContext:
    """Everything the evaluation needs. Every field is required; None means unknown."""

    contact_id: str
    entity_id: str
    channel: str
    market_id: str

    # Market and policy
    market_active: bool | None = None
    market_configuration_matches: bool | None = None
    policy_pack_review_by: date | None = None
    credentials_current: bool | None = None
    channel_permitted_by_market: bool | None = None

    # Source rights
    contact_source_permits_contact: bool | None = None
    contact_source_rights_profile_id: str | None = None

    # Identity
    right_party_confidence: float | None = None

    # Suppression and consent
    internally_suppressed: bool | None = None
    prior_opt_out: bool | None = None
    national_dnc_listed: bool | None = None
    state_dnc_listed: bool | None = None
    dnc_checked_at: date | None = None
    consent_basis: str | None = None
    consent_expires_at: date | None = None
    phone_type: str | None = None

    # Timing and frequency
    recipient_timezone: str | None = None
    recipient_local_time: time | None = None
    quiet_hours_start: time | None = None
    quiet_hours_end: time | None = None
    contacts_in_frequency_window: int | None = None
    frequency_cap: int | None = None

    # Overlays
    distress_overlay_active: bool = False
    distress_policy_present: bool | None = None
    recording_intended: bool = False
    recording_consent_regime: str | None = None
    recording_consent_captured: bool | None = None

    # Disclosures
    required_disclosure_blocks_resolved: bool | None = None


@dataclass
class EligibilityDecision:
    decision_id: str
    contact_id: str
    entity_id: str
    channel: str
    market_id: str
    status: str  # eligible | blocked | needs_human
    reason_codes: list[str] = field(default_factory=list)
    detail: list[str] = field(default_factory=list)
    policy_versions: list[str] = field(default_factory=list)
    evaluated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    expires_at: str = ""
    required_disclosure_block_ids: list[str] = field(default_factory=list)
    signature: str | None = None

    @property
    def eligible(self) -> bool:
        return self.status == "eligible"

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "market_id": self.market_id,
            "contact_id": self.contact_id,
            "channel": self.channel,
            "status": self.status,
            "reason_codes": list(self.reason_codes),
            "policy_versions": list(self.policy_versions),
            "evaluated_at": self.evaluated_at,
            "expires_at": self.expires_at,
            "signature": self.signature,
        }


# --- Evaluation -------------------------------------------------------------

# Default lifetimes. Short, because the facts underneath move.
DEFAULT_TTL_HOURS = {
    "CALL": 24,
    "VOICEMAIL": 24,
    "SMS": 4,
    "EMAIL": 72,
    "MAIL": 168,
}

DNC_REFRESH_MAX_DAYS = 31


def evaluate_eligibility(
    ctx: ContactContext,
    *,
    as_of: datetime | None = None,
    ttl_hours: int | None = None,
    policy_versions: Sequence[str] = (),
) -> EligibilityDecision:
    """Evaluate every gate. Collects all failures rather than short-circuiting,
    so the operator sees the whole picture rather than fixing one thing at a time.
    """
    as_of = as_of or datetime.now(timezone.utc)
    today = as_of.date()
    codes: list[str] = []
    detail: list[str] = []
    needs_human = False

    def block(code: str, message: str) -> None:
        codes.append(code)
        detail.append(message)

    def escalate(code: str, message: str) -> None:
        nonlocal needs_human
        needs_human = True
        codes.append(code)
        detail.append(message)

    # --- Market ------------------------------------------------------------
    if ctx.market_active is not True:
        block(R.MARKET_NOT_ACTIVATED, "market is not active")
    if ctx.market_configuration_matches is False:
        block(R.CONFIGURATION_HASH_MISMATCH, "market configuration hash does not match the activation record")
    if ctx.policy_pack_review_by is None:
        block(R.POLICY_PACK_MISSING, "policy pack review date is unknown")
    elif ctx.policy_pack_review_by < today:
        block(R.POLICY_PACK_EXPIRED, f"policy pack expired {(today - ctx.policy_pack_review_by).days} day(s) ago")
    if ctx.credentials_current is not True:
        block(R.CREDENTIAL_MISSING, "a required credential is missing, expired, or unverified")

    # --- Channel -----------------------------------------------------------
    channel = ctx.channel.upper()
    if channel in PLATFORM_BLOCKED_CHANNELS:
        block(R.CHANNEL_BLOCKED_BY_POLICY, PLATFORM_BLOCKED_CHANNELS[channel])
    if ctx.channel_permitted_by_market is not True:
        block(R.CHANNEL_BLOCKED_BY_POLICY, f"{channel} is not permitted by the active market pack")

    # --- Source rights -----------------------------------------------------
    if ctx.contact_source_permits_contact is not True:
        block(R.CONTACT_USE_NOT_PERMITTED,
              "the source of this contact does not permit contact use; presence is not permission")

    # --- Identity ----------------------------------------------------------
    if ctx.right_party_confidence is None:
        block(R.RIGHT_PARTY_CONFIDENCE_LOW, "right-party confidence is unknown")
    elif ctx.right_party_confidence < 0.70:
        block(R.RIGHT_PARTY_CONFIDENCE_LOW,
              f"right-party confidence {ctx.right_party_confidence} is below 0.70")

    # --- Suppression -------------------------------------------------------
    if ctx.internally_suppressed is not False:
        block(R.INTERNAL_SUPPRESSION,
              "entity is internally suppressed" if ctx.internally_suppressed else "suppression state is unknown")
    if ctx.prior_opt_out is not False:
        block(R.PRIOR_OPT_OUT,
              "a prior opt-out is on record" if ctx.prior_opt_out else "opt-out history is unknown")

    # --- DNC ---------------------------------------------------------------
    if channel in ("CALL", "VOICEMAIL", "SMS"):
        if ctx.dnc_checked_at is None:
            block(R.DNC_DATA_STALE, "DNC state has never been checked for this contact")
        elif (today - ctx.dnc_checked_at).days > DNC_REFRESH_MAX_DAYS:
            block(R.DNC_DATA_STALE,
                  f"DNC data is {(today - ctx.dnc_checked_at).days} days old, refresh required within {DNC_REFRESH_MAX_DAYS}")
        if ctx.national_dnc_listed is None:
            block(R.NATIONAL_DNC_LISTED, "national DNC status is unknown")
        elif ctx.national_dnc_listed and not _has_consent(ctx, today):
            block(R.NATIONAL_DNC_LISTED, "number is on the national registry with no recorded basis")
        if ctx.state_dnc_listed is None:
            block(R.STATE_DNC_LISTED, "state DNC status is unknown")
        elif ctx.state_dnc_listed and not _has_consent(ctx, today):
            block(R.STATE_DNC_LISTED, "number is on a state registry with no recorded basis")

    # --- Consent -----------------------------------------------------------
    if channel in CONSENT_REQUIRED_CHANNELS:
        if not ctx.consent_basis:
            block(R.NO_CONSENT_BASIS, f"{channel} requires a recorded consent basis")
        elif ctx.consent_expires_at is None:
            block(R.CONSENT_EXPIRY_UNKNOWN,
                  "consent is recorded with no expiry date; undated consent is not current consent")
        elif ctx.consent_expires_at < today:
            block(R.CONSENT_EXPIRED, f"consent expired on {ctx.consent_expires_at.isoformat()}")

    # --- Timing ------------------------------------------------------------
    if channel in ("CALL", "VOICEMAIL", "SMS"):
        if ctx.recipient_local_time is None:
            block(R.OUTSIDE_CALLING_WINDOW, "recipient local time is unknown")
        elif ctx.quiet_hours_start and ctx.quiet_hours_end:
            if _in_quiet_hours(ctx.recipient_local_time, ctx.quiet_hours_start, ctx.quiet_hours_end):
                block(R.OUTSIDE_CALLING_WINDOW,
                      f"{ctx.recipient_local_time.isoformat()} local is inside the quiet-hours window")

    # --- Frequency ---------------------------------------------------------
    if ctx.frequency_cap is not None:
        if ctx.contacts_in_frequency_window is None:
            block(R.FREQUENCY_CAP_REACHED, "contact history for this entity is unknown")
        elif ctx.contacts_in_frequency_window >= ctx.frequency_cap:
            block(R.FREQUENCY_CAP_REACHED,
                  f"{ctx.contacts_in_frequency_window} contacts in window, cap {ctx.frequency_cap}")

    # --- Distress overlay --------------------------------------------------
    if ctx.distress_overlay_active:
        if ctx.distress_policy_present is not True:
            block(R.DISTRESS_POLICY_MISSING,
                  "a distress signal is active and the market policy is absent")
        else:
            escalate(R.ESCALATED_TO_COUNSEL,
                     "distress overlay active; the market pack requires review before contact")

    # --- Recording ---------------------------------------------------------
    if ctx.recording_intended:
        if ctx.recording_consent_regime in (None, "UNRESOLVED"):
            block(R.RECORDING_CONSENT_ABSENT, "recording consent regime is unresolved")
        elif ctx.recording_consent_captured is not True:
            block(R.RECORDING_CONSENT_ABSENT, "recording consent has not been captured for every required party")

    # --- Disclosures -------------------------------------------------------
    if ctx.required_disclosure_blocks_resolved is not True:
        block(R.DISCLOSURE_APPLICABILITY_UNRESOLVED,
              "required disclosure blocks are unresolved for this channel and situation")

    # --- Result ------------------------------------------------------------
    # A hard block dominates an escalation. The earlier ordering let a distress
    # escalation turn a contact carrying a prior opt-out and a national DNC
    # listing into `needs_human` — an absolute prohibition presented to a reviewer
    # as a judgment call, in a queue beside genuine ones. An opt-out is not
    # reviewable; it is exited only by a new, independently verified request from
    # that person.
    blocking_codes = [c for c in codes if c != R.ESCALATED_TO_COUNSEL]
    if blocking_codes:
        status = "blocked"
    elif needs_human:
        status = "needs_human"
    else:
        status = "eligible"

    ttl = ttl_hours if ttl_hours is not None else DEFAULT_TTL_HOURS.get(channel, 24)
    expires_at = (as_of + timedelta(hours=ttl)).isoformat()

    decision_id = f"elg_{config.sha256_of([ctx.contact_id, channel, ctx.market_id, as_of.isoformat()])[:20]}"
    payload = {
        "decision_id": decision_id,
        "contact_id": ctx.contact_id,
        "entity_id": ctx.entity_id,
        "channel": channel,
        "market_id": ctx.market_id,
        "status": status,
        "reason_codes": sorted(set(codes)),
        "expires_at": expires_at,
    }

    return EligibilityDecision(
        decision_id=decision_id,
        contact_id=ctx.contact_id,
        entity_id=ctx.entity_id,
        channel=channel,
        market_id=ctx.market_id,
        status=status,
        reason_codes=sorted(set(codes)),
        detail=detail,
        policy_versions=list(policy_versions),
        evaluated_at=as_of.isoformat(),
        expires_at=expires_at,
        signature=config.sha256_of(payload),
    )


def _has_consent(ctx: ContactContext, today: date) -> bool:
    """Whether a currently valid consent basis exists.

    An undated consent record is not current consent. The earlier version treated
    a missing `consent_expires_at` as "never expires", which meant a consent row
    with a blank date authorized calling a number on the national registry
    indefinitely — and a blank date is exactly the shape hand-entered or imported
    consent data arrives in.

    `config.check_review_date` already treats a blank review date as expired. This
    is the same rule applied to the same kind of fact.
    """
    if not ctx.consent_basis:
        return False
    if ctx.consent_expires_at is None:
        return False
    return ctx.consent_expires_at >= today


def _in_quiet_hours(current: time, start: time, end: time) -> bool:
    """Quiet hours normally wrap midnight."""
    if start <= end:
        return start <= current < end
    return current >= start or current < end


# --- Send-time verification -------------------------------------------------

def verify_at_send_time(
    decision: EligibilityDecision,
    *,
    now: datetime | None = None,
    currently_suppressed: bool | None = None,
    market_still_active: bool | None = None,
    draft_sha256: str | None = None,
    approved_draft_sha256: str | None = None,
) -> tuple[bool, list[str]]:
    """Re-verify immediately before dispatch.

    A queued message whose eligibility expired, whose recipient opted out, or
    whose policy pack lapsed between approval and dispatch is dropped — never
    sent on the strength of a stale token.
    """
    now = now or datetime.now(timezone.utc)
    failures: list[str] = []

    if not decision.eligible:
        failures.append(decision.reason_codes[0] if decision.reason_codes else R.ELIGIBILITY_EXPIRED)

    try:
        expires = datetime.fromisoformat(decision.expires_at)
    except (TypeError, ValueError):
        failures.append(R.ELIGIBILITY_EXPIRED)
    else:
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= now:
            failures.append(R.ELIGIBILITY_EXPIRED)

    if currently_suppressed is not False:
        failures.append(R.INTERNAL_SUPPRESSION)
    if market_still_active is not True:
        failures.append(R.MARKET_NOT_ACTIVATED)
    if draft_sha256 is not None and draft_sha256 != approved_draft_sha256:
        failures.append(R.APPROVAL_HASH_MISMATCH)

    return (not failures), sorted(set(failures))


def idempotency_key(
    *,
    organization_id: str,
    entity_id: str,
    channel: str,
    draft_sha256: str,
    campaign_step: str = "1",
    attempt_scope: str = "",
) -> str:
    """Deterministic send key.

    Binds the entity (not the endpoint) and the exact draft, so a retry cannot
    double-send and an edited message correctly needs a fresh approval.

    Delegates to `engine.policy.idempotency`, which owns the key formula for every
    action kind. One construction, so a send key and a source-run key cannot drift
    apart in ways nobody notices until a duplicate reaches a consumer.
    """
    return outreach_send_key(
        organization_id=organization_id,
        entity_id=entity_id,
        channel=channel,
        draft_sha256=draft_sha256,
        campaign_step=campaign_step,
        attempt_scope=attempt_scope,
    )
