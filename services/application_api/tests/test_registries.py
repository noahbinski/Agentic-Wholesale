"""The runtime registries must reflect the canonical taxonomies exactly.

These tests are the tripwire for the failure mode the registries exist to
prevent: a parser that silently returns nothing after a formatting change, or a
family list that drifts from the taxonomy that declares it.
"""
from __future__ import annotations

import re

from app.registries import reason_codes, roles, statuses


def test_reason_code_registry_is_not_empty():
    """A parser that silently returns nothing would look like a working UI."""
    registry = reason_codes.load_registry()
    assert len(registry.codes) > 100
    assert len(registry.families) >= 15


def test_every_reason_code_family_is_declared_in_statuses():
    code_registry = reason_codes.load_registry()
    status_registry = statuses.load_registry()
    declared = set(status_registry.reason_families)
    parsed = set(code_registry.families)
    assert parsed <= declared, f"families not declared in statuses.md: {sorted(parsed - declared)}"


def test_every_code_belongs_to_its_declared_family():
    for code, entry in reason_codes.load_registry().codes.items():
        assert code.startswith(entry.family + ".")
        assert entry.family in reason_codes.load_registry().families


def test_reason_codes_have_meanings_and_valid_shape():
    pattern = re.compile(r"^[A-Z][A-Z0-9_]*\.[A-Z0-9_]+$")
    for code, entry in reason_codes.load_registry().codes.items():
        assert pattern.match(code), code
        assert entry.meaning.strip(), code
        assert entry.severity in {"HARD", "SOFT", "HUMAN"}


def test_known_codes_resolve_and_unknown_ones_do_not():
    registry = reason_codes.load_registry()
    assert registry.get("SOURCE_RIGHTS.ACTOR_UNRESOLVED") is not None
    assert registry.get("ECONOMICS.MARKET_REGIME_UNSET") is not None
    assert registry.get("MADE_UP.CODE") is None
    assert registry.unknown(["MADE_UP.CODE", "COMPS.INSUFFICIENT_COUNT"]) == ["MADE_UP.CODE"]


def test_status_registry_covers_forward_and_terminal_paths():
    registry = statuses.load_registry()
    assert "NEW" in registry.forward_path
    assert "CLOSED" in registry.forward_path
    assert "DO_NOT_CONTACT" in registry.terminal_and_side
    assert "MARKET_SUSPENDED" in registry.terminal_and_side
    # The taxonomy names the database as the control, and so must the payload.
    assert registry.canonical_enum_source.startswith("data_model/schema.sql")
    assert registry.verified_against_database is False


def test_role_registry_uses_repository_role_names_verbatim():
    registry = roles.load_registry()
    ids = {role.role_id for role in registry.roles}
    assert "PRINCIPAL_OPERATOR" in ids
    assert "LEGAL_COMPLIANCE_OWNER" in ids
    assert "READ_ONLY_AUDITOR" in ids
    # No invented bypass role.
    assert "ADMIN" not in ids
    assert "SUPERUSER" not in ids


def test_permission_matrix_parses_into_known_roles():
    registry = roles.load_registry()
    known = {role.role_id for role in registry.roles}
    assert len(registry.matrix) >= 20
    for row in registry.matrix:
        assert row.action
        assert set(row.grants) <= known, f"unmapped column in {row.action}: {set(row.grants) - known}"
        assert set(row.grants.values()) <= {"APPROVE", "EXECUTE", "READ", "NONE"}


def test_market_activation_requires_two_approving_roles():
    """Separation of duties must be visible in the parsed matrix, not just prose."""
    registry = roles.load_registry()
    row = next(r for r in registry.matrix if r.action == "Activate a market")
    approvers = [role for role, grant in row.grants.items() if grant == "APPROVE"]
    assert "PRINCIPAL_OPERATOR" in approvers
    assert "LEGAL_COMPLIANCE_OWNER" in approvers
    assert len(approvers) >= 2


def test_model_never_holds_consequential_authority():
    registry = roles.load_registry()
    for forbidden in ("send", "signature", "wire", "buyer selection", "market activation"):
        assert forbidden in registry.never_held_by_model


def test_separation_of_duties_pairs_are_recorded():
    registry = roles.load_registry()
    assert len(registry.separation_of_duties) >= 5
    joined = " ".join(registry.separation_of_duties).lower()
    assert "offer approval" in joined
    assert "wire" in joined or "settlement" in joined


def test_taxonomy_endpoints_expose_source_and_hash(client):
    for path in ("reason-codes", "statuses", "roles"):
        body = client.get(f"/api/v1/taxonomy/{path}").json()["data"]
        assert body["source_path"].startswith("shared/taxonomies/")
        assert len(body["content_sha256"]) == 64


def test_unknown_reason_code_endpoint_refuses_to_invent_an_explanation(client):
    response = client.get("/api/v1/taxonomy/reason-codes/MADE_UP.CODE")
    assert response.status_code == 404
    assert "taxonomy" in response.json()["detail"]
