"""The event registry and the contracts it claims to honour.

An event catalog is easy to write and easy to let rot. These tests hold it to the
rest of the workspace: emitters that exist, states the database accepts, audit
classes that match what an event actually does, and an envelope every event can
legally fill.
"""
from __future__ import annotations

from pathlib import Path
import re

import pytest

from engine import config
from engine.errors import ConfigError
from engine.policy import events
from engine.validation import schema_validator

ROOT = Path(__file__).resolve().parents[1]


# --- Registry integrity -----------------------------------------------------

def test_registry_is_internally_consistent():
    violations = events.assert_registry_consistent()
    assert not violations, violations


def test_registry_is_not_empty():
    assert len(events.events()) > 50


def test_event_names_are_unique():
    names = [e.name for e in events.events()]
    assert len(names) == len(set(names))


def test_unknown_event_type_is_a_defect_not_a_shrug():
    with pytest.raises(ConfigError):
        events.event("NoSuchEventHappened")


def test_every_declared_event_is_retrievable():
    for name in events.event_names():
        assert events.event(name).name == name


# --- Bindings to the rest of the workspace ----------------------------------

def test_every_emitter_is_a_real_stage_or_a_reserved_emitter():
    stages = events.stage_names()
    for e in events.events():
        assert e.emitted_by in stages or e.emitted_by in events.RESERVED_EMITTERS, e.name


def test_every_consumer_is_a_real_stage_or_a_reserved_consumer():
    stages = events.stage_names()
    for e in events.events():
        for consumer in e.consumers:
            assert consumer in stages or consumer in events.RESERVED_CONSUMERS, f"{e.name}: {consumer}"


def test_transition_states_come_from_the_database_enum():
    """A state the database would reject is a promise the system cannot keep."""
    states = events.deal_states()
    for e in events.events():
        if not e.moves_a_deal:
            continue
        target = e.deal_transition["to"]
        assert target in states or target in events.RESERVED_TRANSITION_TOKENS, e.name


def test_deal_state_enum_covers_the_documented_state_machine():
    """statuses.md and deal_state_machine.md must not drift from the enum."""
    enum_states = events.deal_states()
    machine = (ROOT / "shared" / "taxonomies" / "deal_state_machine.md").read_text(encoding="utf-8")
    documented = set(re.findall(r"`([A-Z][A-Z_]{3,})`", machine))
    unknown = documented - enum_states - {"ANY"}
    assert not unknown, f"deal_state_machine.md names states the enum rejects: {sorted(unknown)}"


def test_statuses_doc_lists_every_enum_state():
    text = (ROOT / "shared" / "taxonomies" / "statuses.md").read_text(encoding="utf-8")
    missing = [s for s in sorted(events.deal_states()) if s not in text]
    assert not missing, f"statuses.md omits {missing}"


def test_pii_classes_match_the_envelope_schema():
    schema = config.load_json("shared/schemas/event_envelope.schema.json")
    allowed = set(schema["properties"]["pii_classes_present"]["items"]["enum"])
    assert events.PII_CLASSES == allowed


def test_producer_kinds_match_the_envelope_schema():
    schema = config.load_json("shared/schemas/event_envelope.schema.json")
    allowed = set(schema["properties"]["producer"]["properties"]["kind"]["enum"])
    assert events.PRODUCER_KINDS == allowed


# --- The rules the registry exists to enforce -------------------------------

def test_external_actions_all_require_an_idempotency_key():
    """Anything with a real-world effect must be safe to retry."""
    for e in events.events():
        if e.external_action:
            assert "idempotency_key" in e.payload_required, e.name


def test_external_actions_are_all_audit_mandatory():
    for e in events.events():
        if e.external_action:
            assert e.audit == "MANDATORY", e.name


def test_deal_movements_are_all_audit_mandatory():
    """Deal state must be reconstructable from the ledger alone."""
    for e in events.events():
        if e.moves_a_deal:
            assert e.audit == "MANDATORY", e.name


def test_approval_bearing_events_can_be_produced_by_a_human():
    """A service may raise a gate. It may never satisfy one."""
    for e in events.events():
        if e.approval_required:
            assert "HUMAN" in e.producer_kinds, e.name


def test_the_send_and_deliver_events_are_human_produced():
    """The system has no send capability; these record acts a person performed."""
    for name in ("OutreachSent", "OfferDelivered"):
        assert events.event(name).producer_kinds == ("HUMAN",)


def test_opt_out_is_reachable_from_any_state():
    """DO_NOT_CONTACT is entered immediately, from anywhere, before other work."""
    opt_out = events.event("OptOutRecorded")
    assert opt_out.deal_transition["to"] == "DO_NOT_CONTACT"
    assert "ANY" in opt_out.deal_transition["from"]
    assert opt_out.audit == "MANDATORY"


def test_stops_are_recorded_as_completely_as_successes():
    blocked = events.event("StageBlocked")
    completed = events.event("StageCompleted")
    assert blocked.audit == completed.audit == "MANDATORY"
    assert "primary_reason_code" in blocked.payload_required
    assert "missing_evidence" in blocked.payload_required


def test_denied_source_runs_are_audit_mandatory():
    denied = events.event("SourceRunDenied")
    assert denied.audit == "MANDATORY"
    assert "reason_codes" in denied.payload_required


def test_a_provider_success_does_not_promote_a_run():
    """Snapshot, hash, contract test, and promotion are separate events on purpose."""
    order = ["ApifyRunSucceededPendingSnapshot", "ApifyDatasetSnapshotted",
             "ApifyDatasetHashVerified", "SourceRunPromoted"]
    for name in order:
        assert events.event(name).audit == "MANDATORY"
    assert events.event("SourceRunPromoted").deal_transition["to"] == "SOURCED"


def test_wire_change_detection_carries_no_account_details():
    wire = events.event("WireInstructionChangeDetected")
    assert wire.deal_transition["to"] == "COMPLIANCE_HOLD"
    forbidden = {"account_number", "routing_number", "wire_instructions", "iban"}
    assert not forbidden & set(wire.payload_required)


def test_every_event_declares_a_trigger_and_a_payload():
    for e in events.events():
        assert e.trigger.strip(), e.name
        assert e.payload_required, e.name


# --- Envelope conformance ---------------------------------------------------

def envelope_for(event_name: str, **overrides) -> dict:
    e = events.event(event_name)
    envelope = {
        "event_id": "evt_0001",
        "event_type": e.name,
        "event_version": "1.0",
        "occurred_at": "2026-08-17T12:00:00Z",
        "recorded_at": "2026-08-17T12:00:01Z",
        "organization_id": "org_1",
        "producer": {"kind": e.producer_kinds[0], "identity": "test"},
        "correlation_id": "corr_1",
        "external_action": e.external_action,
        "payload": {},
        "payload_sha256": "0" * 64,
        "pii_classes_present": list(e.pii_classes),
    }
    if e.external_action:
        envelope["idempotency_key"] = "idem_1"
    envelope.update(overrides)
    return envelope


@pytest.mark.parametrize("name", sorted(events.event_names()))
def test_every_registered_event_can_fill_the_envelope(name):
    result = schema_validator.validate_artifact(
        envelope_for(name), "event_envelope.schema.json"
    )
    assert result.valid, f"{name}: {result.errors}"


def test_an_external_action_without_an_idempotency_key_is_rejected():
    envelope = envelope_for("ApifyRunStarted")
    del envelope["idempotency_key"]
    result = schema_validator.validate_artifact(envelope, "event_envelope.schema.json")
    assert not result.valid


# --- Catalog documentation --------------------------------------------------

def test_catalog_points_at_the_registry_rather_than_restating_it():
    """One fact, one home: the prose explains, the YAML enumerates."""
    catalog = (ROOT / "orchestration" / "event_catalog.md").read_text(encoding="utf-8")
    assert "orchestration/events.yaml" in catalog
    listed = sum(1 for name in events.event_names() if f"`{name}`" in catalog)
    assert listed < 20, "the catalog is drifting back into a duplicate event list"
