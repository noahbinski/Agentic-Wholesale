"""Contact eligibility.

The property under test throughout: every unknown field blocks. A system that
treats "we didn't check" as "it's fine" will eventually call someone on the DNC
registry, and the log will show it had no idea.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

import pytest

from engine.compliance.eligibility import (
    ContactContext,
    evaluate_eligibility,
    idempotency_key,
    verify_at_send_time,
)
from engine.errors import R

NOW = datetime(2026, 8, 15, 15, 0, tzinfo=timezone.utc)
TODAY = NOW.date()


def clean_context(**overrides) -> ContactContext:
    """A context where every gate passes, so failures can be isolated."""
    base = dict(
        contact_id="ct_1", entity_id="ent_1", channel="EMAIL", market_id="mkt_1",
        market_active=True, market_configuration_matches=True,
        policy_pack_review_by=date(2027, 1, 1), credentials_current=True,
        channel_permitted_by_market=True,
        contact_source_permits_contact=True, contact_source_rights_profile_id="rp_1",
        right_party_confidence=0.95,
        internally_suppressed=False, prior_opt_out=False,
        national_dnc_listed=False, state_dnc_listed=False, dnc_checked_at=TODAY,
        recipient_local_time=time(14, 0),
        quiet_hours_start=time(21, 0), quiet_hours_end=time(8, 0),
        contacts_in_frequency_window=0, frequency_cap=3,
        required_disclosure_blocks_resolved=True,
    )
    base.update(overrides)
    return ContactContext(**base)


def test_clean_context_is_eligible():
    decision = evaluate_eligibility(clean_context(), as_of=NOW)
    assert decision.eligible, decision.detail


# --- Undated consent --------------------------------------------------------
# A blank expiry is the shape hand-entered and imported consent data arrives in,
# and it used to read as "never expires" — which is the one interpretation that
# grants unlimited permission.

def test_undated_consent_does_not_override_the_national_registry():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", national_dnc_listed=True,
                      consent_basis="EXPRESS_WRITTEN", consent_expires_at=None),
        as_of=NOW,
    )
    assert not decision.eligible
    assert R.NATIONAL_DNC_LISTED in decision.reason_codes


def test_undated_consent_does_not_override_a_state_registry():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", state_dnc_listed=True,
                      consent_basis="EXPRESS_WRITTEN", consent_expires_at=None),
        as_of=NOW,
    )
    assert not decision.eligible
    assert R.STATE_DNC_LISTED in decision.reason_codes


def test_dated_and_current_consent_still_works():
    """The fix must not break legitimate consent."""
    decision = evaluate_eligibility(
        clean_context(channel="CALL", national_dnc_listed=True,
                      consent_basis="EXPRESS_WRITTEN", consent_expires_at=date(2026, 12, 1)),
        as_of=NOW,
    )
    assert decision.eligible, decision.detail


def test_expired_consent_does_not_override_the_registry():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", national_dnc_listed=True,
                      consent_basis="EXPRESS_WRITTEN", consent_expires_at=date(2026, 1, 1)),
        as_of=NOW,
    )
    assert not decision.eligible
    assert R.NATIONAL_DNC_LISTED in decision.reason_codes


def test_a_consent_required_channel_reports_a_missing_expiry_distinctly():
    decision = evaluate_eligibility(
        clean_context(channel="SMS", consent_basis="EXPRESS_WRITTEN", consent_expires_at=None),
        as_of=NOW,
    )
    assert R.CONSENT_EXPIRY_UNKNOWN in decision.reason_codes


# --- Escalation never softens a prohibition ---------------------------------

def test_a_hard_block_outranks_an_escalation():
    """`needs_human` puts an item in a review queue beside genuine judgment calls.

    A prior opt-out is not a judgment call — it is exited only by a new,
    independently verified request from that person. Presenting it as reviewable
    invites exactly the approval it exists to prevent.
    """
    decision = evaluate_eligibility(
        clean_context(channel="CALL", prior_opt_out=True, national_dnc_listed=True,
                      distress_overlay_active=True, distress_policy_present=True),
        as_of=NOW,
    )
    assert decision.status == "blocked"
    assert R.PRIOR_OPT_OUT in decision.reason_codes


def test_an_escalation_alone_still_reaches_a_human():
    """The fix must not swallow legitimate escalations."""
    decision = evaluate_eligibility(
        clean_context(channel="CALL", distress_overlay_active=True,
                      distress_policy_present=True),
        as_of=NOW,
    )
    assert decision.status == "needs_human"
    assert R.ESCALATED_TO_COUNSEL in decision.reason_codes


def test_suppression_with_an_escalation_stays_blocked():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", internally_suppressed=True,
                      distress_overlay_active=True, distress_policy_present=True),
        as_of=NOW,
    )
    assert decision.status == "blocked"


def test_no_status_other_than_eligible_permits_contact():
    for context in (
        clean_context(channel="CALL", prior_opt_out=True),
        clean_context(channel="CALL", distress_overlay_active=True, distress_policy_present=True),
    ):
        assert not evaluate_eligibility(context, as_of=NOW).eligible


def test_empty_context_blocks_on_everything():
    """A context with nothing filled in must not accidentally pass."""
    decision = evaluate_eligibility(ContactContext("c", "e", "CALL", "m"), as_of=NOW)
    assert decision.status == "blocked"
    assert len(decision.reason_codes) > 8


@pytest.mark.parametrize("field,value,expected", [
    ("market_active", False, R.MARKET_NOT_ACTIVATED),
    ("market_active", None, R.MARKET_NOT_ACTIVATED),
    ("market_configuration_matches", False, R.CONFIGURATION_HASH_MISMATCH),
    ("credentials_current", False, R.CREDENTIAL_MISSING),
    ("credentials_current", None, R.CREDENTIAL_MISSING),
    ("channel_permitted_by_market", False, R.CHANNEL_BLOCKED_BY_POLICY),
    ("contact_source_permits_contact", False, R.CONTACT_USE_NOT_PERMITTED),
    ("contact_source_permits_contact", None, R.CONTACT_USE_NOT_PERMITTED),
    ("right_party_confidence", None, R.RIGHT_PARTY_CONFIDENCE_LOW),
    ("right_party_confidence", 0.4, R.RIGHT_PARTY_CONFIDENCE_LOW),
    ("internally_suppressed", True, R.INTERNAL_SUPPRESSION),
    ("internally_suppressed", None, R.INTERNAL_SUPPRESSION),
    ("prior_opt_out", True, R.PRIOR_OPT_OUT),
    ("prior_opt_out", None, R.PRIOR_OPT_OUT),
    ("required_disclosure_blocks_resolved", False, R.DISCLOSURE_APPLICABILITY_UNRESOLVED),
    ("required_disclosure_blocks_resolved", None, R.DISCLOSURE_APPLICABILITY_UNRESOLVED),
])
def test_each_gate_blocks_independently(field, value, expected):
    decision = evaluate_eligibility(clean_context(**{field: value}), as_of=NOW)
    assert not decision.eligible
    assert expected in decision.reason_codes


def test_expired_policy_pack_blocks():
    decision = evaluate_eligibility(
        clean_context(policy_pack_review_by=date(2026, 1, 1)), as_of=NOW)
    assert R.POLICY_PACK_EXPIRED in decision.reason_codes


def test_missing_policy_pack_date_blocks():
    decision = evaluate_eligibility(clean_context(policy_pack_review_by=None), as_of=NOW)
    assert R.POLICY_PACK_MISSING in decision.reason_codes


# --- Channel policy ---------------------------------------------------------

@pytest.mark.parametrize("channel", [
    "SMS", "AUTOMATED_SMS", "RINGLESS_VOICEMAIL", "PREDICTIVE_DIALER",
    "AI_VOICE", "PRERECORDED_VOICE", "BULK_VENDOR_CAMPAIGN",
])
def test_platform_blocked_channels_are_refused_even_when_the_market_permits(channel):
    decision = evaluate_eligibility(clean_context(channel=channel), as_of=NOW)
    assert not decision.eligible
    assert R.CHANNEL_BLOCKED_BY_POLICY in decision.reason_codes


def test_manual_call_is_permitted_when_every_gate_passes():
    decision = evaluate_eligibility(clean_context(channel="CALL"), as_of=NOW)
    assert decision.eligible, decision.detail


# --- DNC --------------------------------------------------------------------

def test_national_dnc_listing_blocks_a_call():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", national_dnc_listed=True), as_of=NOW)
    assert R.NATIONAL_DNC_LISTED in decision.reason_codes


def test_dnc_listing_with_recorded_consent_does_not_block():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", national_dnc_listed=True,
                      consent_basis="EXPRESS_WRITTEN", consent_expires_at=date(2027, 1, 1)),
        as_of=NOW)
    assert R.NATIONAL_DNC_LISTED not in decision.reason_codes


def test_unknown_dnc_status_blocks():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", national_dnc_listed=None), as_of=NOW)
    assert R.NATIONAL_DNC_LISTED in decision.reason_codes


def test_stale_dnc_data_blocks():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", dnc_checked_at=TODAY - timedelta(days=45)), as_of=NOW)
    assert R.DNC_DATA_STALE in decision.reason_codes


def test_never_checked_dnc_blocks():
    decision = evaluate_eligibility(clean_context(channel="CALL", dnc_checked_at=None), as_of=NOW)
    assert R.DNC_DATA_STALE in decision.reason_codes


def test_email_does_not_require_a_dnc_check():
    decision = evaluate_eligibility(clean_context(channel="EMAIL", dnc_checked_at=None), as_of=NOW)
    assert R.DNC_DATA_STALE not in decision.reason_codes


# --- Timing and frequency ---------------------------------------------------

def test_quiet_hours_block_a_call():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", recipient_local_time=time(22, 30)), as_of=NOW)
    assert R.OUTSIDE_CALLING_WINDOW in decision.reason_codes


def test_quiet_hours_wrap_midnight():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", recipient_local_time=time(3, 0)), as_of=NOW)
    assert R.OUTSIDE_CALLING_WINDOW in decision.reason_codes


def test_unknown_local_time_blocks_a_call():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", recipient_local_time=None), as_of=NOW)
    assert R.OUTSIDE_CALLING_WINDOW in decision.reason_codes


def test_frequency_cap_blocks():
    decision = evaluate_eligibility(clean_context(contacts_in_frequency_window=3), as_of=NOW)
    assert R.FREQUENCY_CAP_REACHED in decision.reason_codes


def test_unknown_contact_history_blocks():
    decision = evaluate_eligibility(clean_context(contacts_in_frequency_window=None), as_of=NOW)
    assert R.FREQUENCY_CAP_REACHED in decision.reason_codes


# --- Overlays ---------------------------------------------------------------

def test_distress_without_a_policy_blocks():
    decision = evaluate_eligibility(
        clean_context(distress_overlay_active=True, distress_policy_present=False), as_of=NOW)
    assert not decision.eligible
    assert R.DISTRESS_POLICY_MISSING in decision.reason_codes


def test_distress_with_a_policy_escalates_rather_than_passing_silently():
    decision = evaluate_eligibility(
        clean_context(distress_overlay_active=True, distress_policy_present=True), as_of=NOW)
    assert decision.status == "needs_human"
    assert R.ESCALATED_TO_COUNSEL in decision.reason_codes


def test_recording_without_a_resolved_regime_blocks():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", recording_intended=True,
                      recording_consent_regime="UNRESOLVED"), as_of=NOW)
    assert R.RECORDING_CONSENT_ABSENT in decision.reason_codes


def test_recording_without_captured_consent_blocks():
    decision = evaluate_eligibility(
        clean_context(channel="CALL", recording_intended=True,
                      recording_consent_regime="ALL_PARTY", recording_consent_captured=False),
        as_of=NOW)
    assert R.RECORDING_CONSENT_ABSENT in decision.reason_codes


# --- Decision properties ----------------------------------------------------

def test_decision_always_expires():
    decision = evaluate_eligibility(clean_context(), as_of=NOW)
    assert decision.expires_at
    assert datetime.fromisoformat(decision.expires_at) > NOW


def test_decision_is_signed_over_its_content():
    a = evaluate_eligibility(clean_context(), as_of=NOW)
    b = evaluate_eligibility(clean_context(), as_of=NOW)
    assert a.signature == b.signature

    c = evaluate_eligibility(clean_context(channel="CALL"), as_of=NOW)
    assert c.signature != a.signature


def test_call_ttl_is_shorter_than_mail():
    call = evaluate_eligibility(clean_context(channel="CALL"), as_of=NOW)
    mail = evaluate_eligibility(clean_context(channel="MAIL"), as_of=NOW)
    assert datetime.fromisoformat(call.expires_at) < datetime.fromisoformat(mail.expires_at)


# --- Send-time verification -------------------------------------------------

def test_send_time_verification_passes_for_a_fresh_decision():
    decision = evaluate_eligibility(clean_context(), as_of=NOW)
    ok, failures = verify_at_send_time(
        decision, now=NOW + timedelta(minutes=5),
        currently_suppressed=False, market_still_active=True)
    assert ok, failures


def test_expired_decision_is_dropped_at_send_time():
    decision = evaluate_eligibility(clean_context(), as_of=NOW)
    ok, failures = verify_at_send_time(
        decision, now=NOW + timedelta(days=30),
        currently_suppressed=False, market_still_active=True)
    assert not ok
    assert R.ELIGIBILITY_EXPIRED in failures


def test_opt_out_between_approval_and_dispatch_drops_the_message():
    decision = evaluate_eligibility(clean_context(), as_of=NOW)
    ok, failures = verify_at_send_time(
        decision, now=NOW + timedelta(minutes=1),
        currently_suppressed=True, market_still_active=True)
    assert not ok
    assert R.INTERNAL_SUPPRESSION in failures


def test_market_suspension_between_approval_and_dispatch_drops_the_message():
    decision = evaluate_eligibility(clean_context(), as_of=NOW)
    ok, failures = verify_at_send_time(
        decision, now=NOW + timedelta(minutes=1),
        currently_suppressed=False, market_still_active=False)
    assert not ok
    assert R.MARKET_NOT_ACTIVATED in failures


def test_changed_draft_fails_the_approval_hash_check():
    decision = evaluate_eligibility(clean_context(), as_of=NOW)
    ok, failures = verify_at_send_time(
        decision, now=NOW + timedelta(minutes=1),
        currently_suppressed=False, market_still_active=True,
        draft_sha256="a" * 64, approved_draft_sha256="b" * 64)
    assert not ok
    assert R.APPROVAL_HASH_MISMATCH in failures


def test_unknown_suppression_state_drops_the_message():
    """None is not False. An unchecked suppression state blocks."""
    decision = evaluate_eligibility(clean_context(), as_of=NOW)
    ok, failures = verify_at_send_time(
        decision, now=NOW + timedelta(minutes=1),
        currently_suppressed=None, market_still_active=True)
    assert not ok


# --- Idempotency ------------------------------------------------------------

def test_same_message_produces_the_same_key():
    args = dict(organization_id="org", entity_id="ent", channel="EMAIL", draft_sha256="d" * 64)
    assert idempotency_key(**args) == idempotency_key(**args)


def test_changed_draft_produces_a_new_key():
    a = idempotency_key(organization_id="org", entity_id="ent", channel="EMAIL", draft_sha256="a" * 64)
    b = idempotency_key(organization_id="org", entity_id="ent", channel="EMAIL", draft_sha256="b" * 64)
    assert a != b


def test_key_binds_the_entity_not_the_endpoint():
    """Three numbers in one household are one entity, not three channels."""
    a = idempotency_key(organization_id="org", entity_id="ent_1", channel="CALL", draft_sha256="d" * 64)
    b = idempotency_key(organization_id="org", entity_id="ent_2", channel="CALL", draft_sha256="d" * 64)
    assert a != b


def test_deliberate_repeat_requires_an_explicit_attempt_scope():
    a = idempotency_key(organization_id="org", entity_id="ent", channel="EMAIL", draft_sha256="d" * 64)
    b = idempotency_key(organization_id="org", entity_id="ent", channel="EMAIL",
                        draft_sha256="d" * 64, attempt_scope="operator_approved_resend_2")
    assert a != b
