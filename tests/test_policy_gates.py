"""Gate behaviour.

The recurring assertion: absence is never permission. A missing value, an
unknown state, and a blank date all block. Anything else and the system
default-allows its way into a compliance failure.
"""
from __future__ import annotations

from datetime import date

import pytest

from engine import config
from engine.errors import R
from engine.policy import market_gate, source_gate, tool_allowlist


# --- Market gate ------------------------------------------------------------

def test_shipped_market_fails_the_gate():
    result = market_gate.check_market()
    assert not result.passed
    assert R.MARKET_NOT_ACTIVATED in result.reason_codes


def test_approved_market_passes(approved_market):
    result = market_gate.check_market(approved_market)
    assert result.passed, result.detail


def test_configuration_hash_mismatch_blocks(approved_market):
    result = market_gate.check_market(approved_market, activation_configuration_hash="0" * 64)
    assert not result.passed
    assert R.CONFIGURATION_HASH_MISMATCH in result.reason_codes


def test_matching_hash_passes(approved_market):
    live = config.sha256_of(approved_market)
    result = market_gate.check_market(approved_market, activation_configuration_hash=live)
    assert result.passed


def test_unresolved_registration_requirement_blocks(approved_market):
    approved_market["operator_posture"]["wholesaler_registration_required"] = None
    result = market_gate.check_market(approved_market)
    assert not result.passed
    assert R.POLICY_PACK_MISSING in result.reason_codes


def test_required_registration_without_active_status_blocks(approved_market):
    approved_market["operator_posture"]["wholesaler_registration_required"] = True
    approved_market["operator_posture"]["wholesaler_registration_status"] = "PENDING"
    result = market_gate.check_market(approved_market)
    assert not result.passed
    assert R.CREDENTIAL_MISSING in result.reason_codes


def test_missing_title_partner_blocks(approved_market):
    approved_market["legal_and_closing"]["title_partner_id"] = ""
    result = market_gate.check_market(approved_market)
    assert not result.passed
    assert R.NO_TITLE_PARTNER in result.reason_codes


def test_unconfirmed_primary_exit_blocks(approved_market):
    approved_market["legal_and_closing"]["assignment_supported"] = None
    result = market_gate.check_market(approved_market)
    assert not result.passed
    assert R.NO_TITLE_PARTNER in result.reason_codes


def test_unresolved_legal_questions_block(approved_market):
    approved_market["legal_and_closing"]["unresolved_questions"] = ["ASSIGNMENT_DISCLOSURE_TIMING"]
    result = market_gate.check_market(approved_market)
    assert not result.passed
    assert R.COUNSEL_CERTIFICATION_MISSING in result.reason_codes


# --- Geography --------------------------------------------------------------

def test_in_footprint_property_passes(approved_market):
    result = market_gate.check_market(
        approved_market,
        property_geography={"state_code": "TX", "city": "Dallas", "postal_code": "75201"},
    )
    assert result.passed, result.detail


def test_out_of_state_property_blocks(approved_market):
    result = market_gate.check_market(
        approved_market,
        property_geography={"state_code": "OK", "city": "Tulsa", "postal_code": "74101"},
    )
    assert not result.passed
    assert R.GEOGRAPHY_OUT_OF_SCOPE in result.reason_codes


def test_excluded_area_blocks_even_when_state_matches(approved_market):
    """Exclusions are evaluated before inclusions."""
    result = market_gate.check_market(
        approved_market,
        property_geography={"state_code": "TX", "city": "Dallas", "postal_code": "75999"},
    )
    assert not result.passed
    assert R.GEOGRAPHY_OUT_OF_SCOPE in result.reason_codes


def test_empty_footprint_includes_nothing(approved_market):
    """An empty footprint is not 'everywhere'."""
    approved_market["market"].update(counties=[], cities=[], zip_codes=[])
    result = market_gate.check_market(
        approved_market,
        property_geography={"state_code": "TX", "city": "Dallas", "postal_code": "75201"},
    )
    assert not result.passed
    assert R.GEOGRAPHY_OUT_OF_SCOPE in result.reason_codes


# --- Asset scope ------------------------------------------------------------

def test_allowed_property_type_passes(approved_market):
    assert market_gate.check_asset_scope("SFR_DETACHED", market=approved_market).passed


def test_excluded_property_type_blocks(approved_market):
    result = market_gate.check_asset_scope("COOP", market=approved_market)
    assert not result.passed
    assert R.PROPERTY_TYPE_EXCLUDED in result.reason_codes


def test_unknown_property_type_is_never_in_scope(approved_market):
    """Unknown is not a permissive default."""
    for value in (None, "UNKNOWN"):
        result = market_gate.check_asset_scope(value, market=approved_market)
        assert not result.passed


def test_price_outside_the_band_blocks(approved_market):
    assert not market_gate.check_asset_scope("SFR_DETACHED", market=approved_market, price=500_000).passed
    assert not market_gate.check_asset_scope("SFR_DETACHED", market=approved_market, price=10_000).passed
    assert market_gate.check_asset_scope("SFR_DETACHED", market=approved_market, price=180_000).passed


# --- Source gate ------------------------------------------------------------

def test_unknown_source_blocks():
    result = source_gate.check_source_run("does_not_exist", purpose="ACTIVE_DISCOVERY")
    assert not result.passed
    assert result.reason_codes == (R.NO_REGISTRY_ENTRY,)
    assert result.permitted_use_decision == "DENY"


def test_shipped_sources_are_disabled():
    result = source_gate.check_source_run("apify_redfin_4jJYDiYfxmj89iQh2", purpose="ACTIVE_DISCOVERY")
    assert not result.passed
    assert R.SOURCE_DISABLED in result.reason_codes


def test_unresolved_actor_source_blocks():
    result = source_gate.check_source_run("apify_unknown_oK6j2USS803j7db5K", purpose="ACTIVE_DISCOVERY")
    assert not result.passed
    assert R.TIER_D_BLOCKED in result.reason_codes
    assert R.ACTOR_UNRESOLVED in result.reason_codes


def _enabled_registry(**overrides):
    """A registry entry that passes, so individual failures can be isolated."""
    entry = {
        "source_id": "test_source",
        "enabled": True,
        "actor_id": None,
        "risk_tier": "C",
        "intended_purposes": ["ACTIVE_DISCOVERY", "SOLD_COMP_CANDIDATES"],
        "prohibited_uses": ["PUBLIC_REDISPLAY"],
        "allowed_fields": ["address", "price", "status"],
        "dropped_fields_default": ["photos", "description"],
        "contact_outreach_use_allowed": False,
        "display_rights": "none_by_default",
        "raw_retention_days": 30,
        "review_by": "2099-01-01",
        "approved_by": "compliance_owner",
        "fallback_source_id": "other_source",
    }
    entry.update(overrides)
    return {"version": "test", "sources": [entry]}


def test_fully_approved_source_passes():
    result = source_gate.check_source_run(
        "test_source", purpose="ACTIVE_DISCOVERY", registry=_enabled_registry())
    assert result.passed, result.detail
    assert result.permitted_use_decision == "ALLOW"


def test_purpose_outside_the_approval_blocks():
    result = source_gate.check_source_run(
        "test_source", purpose="CONTACT_ENRICHMENT", registry=_enabled_registry())
    assert not result.passed
    assert R.PURPOSE_NOT_APPROVED in result.reason_codes


def test_expired_terms_review_blocks():
    result = source_gate.check_source_run(
        "test_source", purpose="ACTIVE_DISCOVERY",
        registry=_enabled_registry(review_by="2020-01-01"))
    assert not result.passed
    assert R.TERMS_REVIEW_EXPIRED in result.reason_codes


def test_blank_terms_review_blocks():
    """A blank date is expired, not exempt."""
    result = source_gate.check_source_run(
        "test_source", purpose="ACTIVE_DISCOVERY", registry=_enabled_registry(review_by=""))
    assert not result.passed
    assert R.TERMS_REVIEW_EXPIRED in result.reason_codes


def test_missing_approver_blocks():
    result = source_gate.check_source_run(
        "test_source", purpose="ACTIVE_DISCOVERY", registry=_enabled_registry(approved_by=""))
    assert not result.passed
    assert R.SOURCE_DISABLED in result.reason_codes


def test_field_outside_the_allowlist_blocks():
    result = source_gate.check_source_run(
        "test_source", purpose="ACTIVE_DISCOVERY",
        requested_fields=["address", "owner_phone"], registry=_enabled_registry())
    assert not result.passed
    assert R.FIELD_NOT_ALLOWED in result.reason_codes


def test_dropped_field_request_blocks():
    result = source_gate.check_source_run(
        "test_source", purpose="ACTIVE_DISCOVERY",
        requested_fields=["photos"], registry=_enabled_registry())
    assert not result.passed
    assert R.FIELD_NOT_ALLOWED in result.reason_codes


def test_contact_use_requires_explicit_permission():
    result = source_gate.check_source_run(
        "test_source", purpose="ACTIVE_DISCOVERY",
        intends_contact_use=True, registry=_enabled_registry())
    assert not result.passed
    assert R.CONTACT_USE_NOT_PERMITTED in result.reason_codes


def test_public_display_requires_rights():
    result = source_gate.check_source_run(
        "test_source", purpose="ACTIVE_DISCOVERY",
        intends_public_display=True, registry=_enabled_registry())
    assert not result.passed
    assert R.FIELD_NOT_ALLOWED in result.reason_codes


# --- Field minimization -----------------------------------------------------

def test_restricted_fields_are_dropped_at_the_adapter():
    gate = source_gate.check_source_run(
        "test_source", purpose="ACTIVE_DISCOVERY", registry=_enabled_registry())
    kept, dropped = source_gate.filter_fields(
        {"address": "1 Main", "price": 100, "photos": ["a.jpg"], "description": "lovely", "extra": 1},
        gate,
    )
    assert set(kept) == {"address", "price"}
    assert set(dropped) == {"photos", "description", "extra"}


# --- Budget -----------------------------------------------------------------

def test_budget_within_caps_returns_none():
    assert source_gate.check_budget(
        spent_today_usd=5, spent_month_usd=50, requested_usd=5,
        daily_cap_usd=20, monthly_cap_usd=200) is None


def test_daily_cap_breach_blocks():
    result = source_gate.check_budget(
        spent_today_usd=18, spent_month_usd=50, requested_usd=5,
        daily_cap_usd=20, monthly_cap_usd=200)
    assert result is not None and R.COST_CAP_REACHED in result.reason_codes


def test_monthly_cap_breach_blocks():
    result = source_gate.check_budget(
        spent_today_usd=1, spent_month_usd=199, requested_usd=5,
        daily_cap_usd=20, monthly_cap_usd=200)
    assert result is not None and R.COST_CAP_REACHED in result.reason_codes


def test_run_caps_are_mandatory():
    caps = source_gate.run_caps()
    assert caps["max_items"] and caps["max_total_charge_usd"] and caps["timeout_seconds"]
    assert caps["input_hash_required"] and caps["idempotency_key_required"]


# --- Tool allowlist ---------------------------------------------------------

def test_granted_tool_is_allowed():
    assert tool_allowlist.check_tool("apify_get_run", "01_source_ingestion").allowed


def test_ungranted_tool_is_refused():
    decision = tool_allowlist.check_tool("apify_start_approved_run", "04_signal_extraction")
    assert not decision.allowed
    assert decision.reason_code == R.TOOL_CALL_OUTSIDE_ALLOWLIST


def test_never_granted_tool_is_refused_even_where_it_would_make_sense():
    for stage in ("08_outreach_planning", "12_offer_approval_delivery", "17_closing_transaction_coordination"):
        assert not tool_allowlist.check_tool("send_message", stage).allowed
        assert not tool_allowlist.check_tool("generate_wire_instructions", stage).allowed


def test_unknown_stage_is_refused():
    assert not tool_allowlist.check_tool("read_stage_context", "99_not_a_stage").allowed


def test_subtask_cannot_widen_parent_rights():
    parent = ["read_stage_context"]
    decision = tool_allowlist.check_tool("apify_get_run", "01_source_ingestion", parent_tools=parent)
    assert not decision.allowed
    assert "parent" in decision.detail


def test_tool_constraints_are_enforced():
    decision = tool_allowlist.check_tool("apify_start_approved_run", "01_source_ingestion")
    assert decision.allowed and decision.constraints

    unmet = tool_allowlist.check_constraints(decision, satisfied=["ACTIVE_MARKET"])
    assert not unmet.allowed and "unmet preconditions" in unmet.detail

    met = tool_allowlist.check_constraints(decision, satisfied=[
        "ACTIVE_MARKET", "MATCHING_CONFIG_HASH", "APPROVED_SOURCE_AND_PURPOSE",
        "CAPS_PRESENT", "IDEMPOTENCY_KEY",
    ])
    assert met.allowed

    violated = tool_allowlist.check_constraints(decision, satisfied=[
        "ACTIVE_MARKET", "MATCHING_CONFIG_HASH", "APPROVED_SOURCE_AND_PURPOSE",
        "CAPS_PRESENT", "IDEMPOTENCY_KEY", "UNRESOLVED_ACTOR",
    ])
    assert not violated.allowed and "prohibited conditions" in violated.detail


def test_external_effect_tools_are_identified():
    external = tool_allowlist.external_effect_tools()
    assert "apify_start_approved_run" in external
    assert "read_canonical_records" not in external


def test_refusal_produces_an_audit_record():
    decision = tool_allowlist.check_tool("send_email", "08_outreach_planning")
    record = tool_allowlist.audit_record(decision, arguments_sha256="a" * 64)
    assert record["outcome"] == "DENIED"
    assert record["tool_call"]["allowlisted"] is False
    assert record["reason_codes"] == [R.TOOL_CALL_OUTSIDE_ALLOWLIST]


# --- Footprint containment with partial geography ---------------------------

def test_a_property_with_no_state_cannot_be_confirmed_in_the_footprint():
    """City and county names are not unique across states.

    Skipping the state comparison when the property omits it let an out-of-market
    Springfield match a Texas footprint on the city name alone.
    """
    market = {"market": {"state_code": "TX", "counties": ["Dallas"],
                         "cities": ["Springfield"], "zip_codes": ["75201"],
                         "excluded_areas": []}}
    failures = market_gate._check_geography(market, {"city": "Springfield"})
    assert failures
    assert failures[0][0] == R.GEOGRAPHY_OUT_OF_SCOPE


def test_an_out_of_state_property_is_still_rejected():
    market = {"market": {"state_code": "TX", "cities": ["Springfield"],
                         "counties": [], "zip_codes": [], "excluded_areas": []}}
    assert market_gate._check_geography(market, {"state_code": "IL", "city": "Springfield"})


def test_an_in_footprint_property_still_passes():
    market = {"market": {"state_code": "TX", "counties": ["Dallas"],
                         "cities": ["Springfield"], "zip_codes": ["75201"],
                         "excluded_areas": []}}
    assert not market_gate._check_geography(
        market, {"state_code": "TX", "city": "Springfield", "county": "Dallas",
                 "postal_code": "75201"})
    assert not market_gate._check_geography(
        market, {"state_code": "TX", "postal_code": "75201"})
