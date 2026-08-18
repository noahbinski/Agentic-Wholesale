"""Idempotency: keys, and the ordering that makes them work.

`orchestration/idempotency.md` promises five properties per action kind. This file
asserts them. The one that matters most is the last: a timed-out request has an
*unknown* outcome, and treating unknown as failed is how a system pays twice.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
INTEGRATIONS = ROOT / "integrations" / "apify"
if str(INTEGRATIONS) not in sys.path:
    sys.path.insert(0, str(INTEGRATIONS))

from engine.errors import PolicyViolation, R  # noqa: E402
from engine.policy import idempotency  # noqa: E402
from engine.policy.idempotency import InMemoryLedger  # noqa: E402

from client import ApifyPolicyError, ApprovedRun, start_approved_run, reconcile_orphaned_key  # noqa: E402

NOW = datetime(2026, 8, 17, 12, 0, tzinfo=timezone.utc)

RUN_INPUT = {"searchUrls": ["https://example.invalid/dallas"], "maxItems": 100}


def spec(**overrides) -> ApprovedRun:
    base = dict(
        actor_id="4jJYDiYfxmj89iQh2",
        market_id="mkt_1",
        purpose="ACTIVE_DISCOVERY",
        actor_input=RUN_INPUT,
        max_items=100,
        max_total_charge_usd=5.0,
        timeout_seconds=600,
        organization_id="org_1",
        window="2026-08-17",
    )
    base.update(overrides)
    return ApprovedRun(**base)


def fake_start(counter: list[str]):
    def _start(_spec: ApprovedRun) -> dict:
        run_id = f"run_{len(counter) + 1}"
        counter.append(run_id)
        return {"id": run_id, "status": "READY", "defaultDatasetId": f"ds_{run_id}"}
    return _start


# --- Key construction -------------------------------------------------------

def test_the_same_input_produces_the_same_key():
    assert spec().idempotency_key() == spec().idempotency_key()


def test_a_changed_actor_input_produces_a_new_key():
    a = spec().idempotency_key()
    b = spec(actor_input={**RUN_INPUT, "maxItems": 250}).idempotency_key()
    assert a != b


def test_key_ordering_does_not_depend_on_dict_insertion_order():
    """A key that changed with dict ordering would silently permit a second run."""
    forward = spec(actor_input={"a": 1, "b": 2}).idempotency_key()
    reversed_ = spec(actor_input={"b": 2, "a": 1}).idempotency_key()
    assert forward == reversed_


def test_each_cadence_window_gets_its_own_key():
    """A daily sweep runs once per day; a retry inside the day reuses the key."""
    assert spec(window="2026-08-17").idempotency_key() != spec(window="2026-08-18").idempotency_key()


def test_a_different_market_is_a_different_key():
    assert spec(market_id="mkt_1").idempotency_key() != spec(market_id="mkt_2").idempotency_key()


def test_an_undeclared_action_kind_is_refused():
    with pytest.raises(PolicyViolation) as exc:
        idempotency.build_key(
            organization_id="org", action_kind="SOMETHING_NEW",
            scope_id="s", content_hash="c",
        )
    assert exc.value.reason_code == R.IDEMPOTENCY_VIOLATION


def test_every_documented_action_kind_has_a_builder():
    documented = (ROOT / "orchestration" / "idempotency.md").read_text(encoding="utf-8")
    for kind in idempotency.ACTION_KINDS:
        assert f"`{kind}`" in documented, f"{kind} is implemented but not documented"


@pytest.mark.parametrize("builder,args", [
    (idempotency.outreach_send_key,
     dict(organization_id="o", entity_id="e", channel="EMAIL", draft_sha256="a" * 64)),
    (idempotency.esign_envelope_key,
     dict(organization_id="o", deal_id="d", document_sha256="b" * 64)),
    (idempotency.title_order_key,
     dict(organization_id="o", deal_id="d", contract_id="c", contract_sha256="c" * 64)),
    (idempotency.enrichment_query_key,
     dict(organization_id="o", property_id="p", provider="v",
          field_set=("a", "b"), as_of_bucket="2026-08")),
])
def test_builders_are_deterministic_and_content_sensitive(builder, args):
    assert builder(**args) == builder(**args)
    assert builder(**args) != builder(**{**args, "attempt_scope": "retry_1"})


def test_enrichment_key_ignores_field_set_ordering():
    a = idempotency.enrichment_query_key(
        organization_id="o", property_id="p", provider="v",
        field_set=("b", "a"), as_of_bucket="2026-08")
    b = idempotency.enrichment_query_key(
        organization_id="o", property_id="p", provider="v",
        field_set=("a", "b"), as_of_bucket="2026-08")
    assert a == b


def test_outreach_key_binds_the_entity_not_the_endpoint():
    """Three numbers in one household are one entity; the cap binds there."""
    a = idempotency.outreach_send_key(
        organization_id="o", entity_id="ent_1", channel="CALL", draft_sha256="d" * 64)
    b = idempotency.outreach_send_key(
        organization_id="o", entity_id="ent_2", channel="CALL", draft_sha256="d" * 64)
    assert a != b


def test_eligibility_send_key_matches_the_policy_module():
    """One construction, so the two cannot drift apart unnoticed."""
    from engine.compliance.eligibility import idempotency_key

    args = dict(organization_id="o", entity_id="e", channel="EMAIL", draft_sha256="f" * 64)
    assert idempotency_key(**args) == idempotency.outreach_send_key(**args)


# --- The ledger protocol ----------------------------------------------------

def test_first_reservation_permits_the_call():
    ledger = InMemoryLedger()
    r = ledger.reserve("k", action_kind="SOURCE_RUN", organization_id="org")
    assert r.outcome == idempotency.RESERVED
    assert r.may_call_provider


def test_a_resolved_key_returns_the_recorded_result():
    ledger = InMemoryLedger()
    ledger.reserve("k", action_kind="SOURCE_RUN", organization_id="org")
    ledger.record_result("k", "run_1")
    again = ledger.reserve("k", action_kind="SOURCE_RUN", organization_id="org")
    assert again.outcome == idempotency.ALREADY_DONE
    assert again.result_ref == "run_1"
    assert not again.may_call_provider


def test_an_unresolved_key_demands_reconciliation():
    """The first attempt claimed the key and died. Its outcome is unknown."""
    ledger = InMemoryLedger()
    ledger.reserve("k", action_kind="SOURCE_RUN", organization_id="org")
    again = ledger.reserve("k", action_kind="SOURCE_RUN", organization_id="org")
    assert again.outcome == idempotency.NEEDS_RECONCILIATION
    assert again.must_reconcile
    assert not again.may_call_provider


def test_recording_before_reserving_is_refused():
    """Calling the provider first and recording after is the bug this prevents."""
    with pytest.raises(PolicyViolation):
        InMemoryLedger().record_result("never_reserved", "run_1")


def test_a_key_cannot_be_rewritten_to_a_different_result():
    ledger = InMemoryLedger()
    ledger.reserve("k", action_kind="SOURCE_RUN", organization_id="org")
    ledger.record_result("k", "run_1")
    with pytest.raises(PolicyViolation):
        ledger.record_result("k", "run_2")


def test_a_key_cannot_be_reused_for_a_different_action_kind():
    ledger = InMemoryLedger()
    ledger.reserve("k", action_kind="SOURCE_RUN", organization_id="org")
    with pytest.raises(PolicyViolation):
        ledger.reserve("k", action_kind="OUTREACH_SEND", organization_id="org")


# --- Deliberate repeats -----------------------------------------------------

def test_a_deliberate_repeat_needs_a_reason_and_an_approver():
    for reason, approver in (("", "ops"), ("because", ""), ("  ", "  ")):
        with pytest.raises(PolicyViolation):
            idempotency.deliberate_repeat(reason, approver)


def test_a_deliberate_repeat_changes_the_key():
    scope = idempotency.deliberate_repeat("source added new listings", "ops_lead")
    assert spec().idempotency_key() != spec(attempt_scope=scope).idempotency_key()


# --- Webhooks ---------------------------------------------------------------

def test_a_duplicate_webhook_resolves_to_one_identity():
    a = idempotency.webhook_identity("apify", "evt_1")
    b = idempotency.webhook_identity("apify", "evt_1")
    assert a == b
    assert a != idempotency.webhook_identity("apify", "evt_2")


def test_a_webhook_without_a_provider_event_id_is_refused():
    with pytest.raises(PolicyViolation):
        idempotency.webhook_identity("apify", "")


def test_a_webhook_inside_the_replay_window_is_accepted():
    assert idempotency.webhook_within_replay_window(NOW - timedelta(seconds=60), now=NOW)


def test_a_stale_webhook_is_rejected():
    assert not idempotency.webhook_within_replay_window(NOW - timedelta(hours=2), now=NOW)


def test_no_configured_window_means_nothing_replays():
    """Absence is never permission."""
    assert not idempotency.webhook_within_replay_window(NOW, now=NOW, policy={})


# --- The Apify start protocol -----------------------------------------------

def test_an_approved_run_starts_once():
    ledger, started = InMemoryLedger(), []
    handle = start_approved_run(spec(), ledger=ledger, gate_approved=True,
                                start=fake_start(started))
    assert handle.created_a_new_run
    assert started == ["run_1"]


def test_a_retry_after_success_does_not_start_a_second_run():
    """The core property: same input twice, one paid run."""
    ledger, started = InMemoryLedger(), []
    first = start_approved_run(spec(), ledger=ledger, gate_approved=True,
                               start=fake_start(started))
    second = start_approved_run(
        spec(), ledger=ledger, gate_approved=True, start=fake_start(started),
        fetch_run=lambda rid: {"id": rid, "status": "SUCCEEDED", "defaultDatasetId": "ds_1"},
    )
    assert started == ["run_1"], "the provider was called a second time"
    assert second.run_id == first.run_id
    assert second.disposition == "REUSED_COMPLETED"


def test_a_timeout_before_recording_refuses_to_create_a_duplicate():
    """A crash between reserve and record leaves the outcome unknown, not failed."""
    ledger = InMemoryLedger()
    ledger.reserve(spec().idempotency_key(), action_kind="SOURCE_RUN", organization_id="org_1")

    started: list[str] = []
    with pytest.raises(ApifyPolicyError) as exc:
        start_approved_run(spec(), ledger=ledger, gate_approved=True, start=fake_start(started))
    assert "reconcile" in str(exc.value).lower()
    assert started == [], "a duplicate run was created after an unresolved attempt"


def test_reconciling_an_orphaned_key_adopts_the_run_it_finds():
    ledger = InMemoryLedger()
    key = spec().idempotency_key()
    ledger.reserve(key, action_kind="SOURCE_RUN", organization_id="org_1")

    reconcile_orphaned_key(key, ledger=ledger, observed_run_id="run_9", resolved_by="ops_lead")

    started: list[str] = []
    handle = start_approved_run(
        spec(), ledger=ledger, gate_approved=True, start=fake_start(started),
        fetch_run=lambda rid: {"id": rid, "status": "SUCCEEDED", "defaultDatasetId": "ds_9"},
    )
    assert handle.run_id == "run_9"
    assert started == []


def test_reconciliation_records_who_resolved_it():
    ledger = InMemoryLedger()
    ledger.reserve("k", action_kind="SOURCE_RUN", organization_id="org")
    with pytest.raises(ApifyPolicyError):
        reconcile_orphaned_key("k", ledger=ledger, observed_run_id="run_1", resolved_by="  ")


def test_a_run_the_gate_did_not_approve_never_reaches_the_provider():
    started: list[str] = []
    with pytest.raises(ApifyPolicyError) as exc:
        start_approved_run(spec(), ledger=InMemoryLedger(), gate_approved=False,
                           start=fake_start(started))
    assert "source gate" in str(exc.value)
    assert started == []


@pytest.mark.parametrize("override", [
    {"max_items": 0},
    {"max_total_charge_usd": 0.0},
    {"timeout_seconds": 0},
    {"organization_id": ""},
    {"window": ""},
])
def test_an_uncapped_or_unkeyable_run_is_refused(override):
    started: list[str] = []
    with pytest.raises(ApifyPolicyError):
        start_approved_run(spec(**override), ledger=InMemoryLedger(),
                           gate_approved=True, start=fake_start(started))
    assert started == []


def test_a_deliberate_repeat_permits_a_genuine_second_sweep():
    ledger, started = InMemoryLedger(), []
    start_approved_run(spec(), ledger=ledger, gate_approved=True, start=fake_start(started))
    scope = idempotency.deliberate_repeat("source published late listings", "ops_lead")
    second = start_approved_run(spec(attempt_scope=scope), ledger=ledger,
                                gate_approved=True, start=fake_start(started))
    assert second.created_a_new_run
    assert started == ["run_1", "run_2"]
