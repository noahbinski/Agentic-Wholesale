"""The keys the browser reads must actually be present.

The transport contract - paths, envelope, problem document - is generated from
OpenAPI. The read models return composed dictionaries, which OpenAPI can only
type as ``unknown``, so the web app declares view projections in
``packages/api-client/src/views.ts``.

These tests are what keeps those projections honest. Renaming a key in a read
model without updating the projection fails here rather than producing a blank
cell in production.
"""
from __future__ import annotations

import pytest


def _data(client, path: str) -> dict:
    response = client.get(path)
    assert response.status_code == 200, f"{path} -> {response.status_code}"
    return response.json()["data"]


def _require(payload: dict, keys: set[str], label: str) -> None:
    missing = keys - set(payload)
    assert not missing, f"{label} is missing keys the UI reads: {sorted(missing)}"


def test_envelope_meta_shape(client):
    body = client.get("/api/v1/system/versions").json()
    _require(body, {"data", "meta", "warnings", "reason_codes"}, "envelope")
    _require(
        body["meta"],
        {"request_id", "served_at", "runtime_mode", "capabilities", "versions", "synthetic"},
        "envelope meta",
    )
    _require(body["meta"]["versions"], {"app", "api", "engine"}, "versions")


def test_problem_document_shape(client):
    body = client.get("/api/v1/approvals").json()
    _require(
        body,
        {
            "type",
            "title",
            "status",
            "detail",
            "reason_codes",
            "resolution",
            "retryable",
            "required_capability",
            "capability_state",
        },
        "problem document",
    )


def test_system_status_shape(client):
    payload = _data(client, "/api/v1/system/status")
    _require(
        payload,
        {
            "runtime_mode",
            "app_env",
            "auth_mode",
            "secret_backend",
            "deployment_name",
            "organization_display_name",
            "workspace_root",
            "principal",
            "workflow_runtime",
            "capability_summary",
            "unavailable",
            "resolved_at",
        },
        "system status",
    )
    _require(
        payload["principal"],
        {
            "subject",
            "display_name",
            "roles",
            "organization_id",
            "actor_kind",
            "authenticated",
            "assurance",
            "warning",
        },
        "principal",
    )
    _require(
        payload["workflow_runtime"],
        {
            "runtime_id",
            "runtime_version",
            "connected",
            "supports_durable_operations",
            "supports_signals",
            "supports_event_stream",
            "supports_external_actions",
            "detail",
        },
        "workflow runtime",
    )
    _require(payload["capability_summary"], {"usable", "unavailable_count", "total"}, "capability summary")


def test_capability_status_shape(client):
    payload = _data(client, "/api/v1/system/capabilities")
    for capability in payload["capabilities"]:
        _require(
            capability,
            {
                "capability",
                "state",
                "reason",
                "required_adapter",
                "configured_connection",
                "permitted_roles",
                "available_in_runtime_modes",
                "last_tested_at",
                "remediation",
                "reason_codes",
                "depends_on",
                "operational_consequence",
            },
            f"capability {capability.get('capability')}",
        )
        if capability["remediation"]:
            _require(
                capability["remediation"],
                {"summary", "steps", "setup_route", "documentation"},
                "remediation",
            )


def test_doctor_shape(client):
    payload = client.post("/api/v1/system/doctor").json()["data"]
    _require(
        payload,
        {
            "ok",
            "engine_version",
            "workspace_root",
            "schema_count",
            "findings",
            "error_count",
            "warning_count",
            "exit_code",
            "ran_at",
            "duration_ms",
        },
        "doctor result",
    )
    for finding in payload["findings"]:
        _require(finding, {"severity", "check", "detail"}, "doctor finding")


def test_setup_checklist_shape(client):
    payload = _data(client, "/api/v1/setup/checklist")
    _require(
        payload,
        {
            "runtime_mode",
            "app_env",
            "milestone",
            "milestones",
            "steps",
            "complete_count",
            "total_count",
            "note",
            "warnings",
            "evaluated_at",
        },
        "setup checklist",
    )
    for step in payload["steps"]:
        _require(
            step,
            {"step_id", "title", "summary", "state", "route", "detail", "blocking_capabilities"},
            "setup step",
        )


def test_market_readiness_shape(client):
    payload = _data(client, "/api/v1/markets/active/readiness")
    _require(payload, {"market", "gate", "checklist", "activation", "evaluated_at"}, "readiness")
    _require(
        payload["market"],
        {
            "market_id",
            "state_code",
            "metro_name",
            "status",
            "configuration_version",
            "configuration_sha256",
            "canonical_path",
            "timezone",
            "primary_exit",
            "acquisition_lane",
        },
        "readiness market",
    )
    _require(
        payload["gate"],
        {
            "passed",
            "reason_codes",
            "detail",
            "configuration_hash",
            "checked_at",
            "reason_code_details",
            "unknown_reason_codes",
        },
        "readiness gate",
    )
    _require(
        payload["checklist"],
        {"groups", "items", "satisfied_count", "total_count", "blocker_count"},
        "readiness checklist",
    )
    for item in payload["checklist"]["items"]:
        _require(
            item,
            {
                "item_id",
                "group",
                "label",
                "state",
                "owner_role",
                "detail",
                "evidence_path",
                "evidence_pointer",
                "reason_codes",
            },
            "checklist item",
        )
        assert item["group"] in payload["checklist"]["groups"]
    _require(
        payload["activation"], {"state", "capability", "note", "required_approvals"}, "activation"
    )


def test_source_list_shape(client):
    payload = _data(client, "/api/v1/sources")
    _require(payload, {"sources", "counts", "runtime_policy", "evaluated_at"}, "source list")
    _require(
        payload["counts"], {"total", "enabled", "blocked", "unresolved", "prohibited"}, "source counts"
    )
    for source in payload["sources"]:
        _require(
            source,
            {
                "source_id",
                "source_site",
                "method",
                "risk_tier",
                "operational_status",
                "enabled",
                "approved_purposes",
                "prohibited_uses",
                "terms_review",
                "approved_by",
                "connector_owner",
                "actor",
                "fallback_source_id",
                "contact_outreach_use_allowed",
                "display_rights",
                "raw_retention_days",
                "gate",
                "blocking_reason_codes",
                "last_run_at",
                "last_verified_snapshot_at",
                "current_spend_usd",
                "quarantine_count",
                "operational_data_available",
            },
            f"source {source.get('source_id')}",
        )
        _require(
            source["terms_review"],
            {"fresh", "missing", "blocked", "review_by", "days_remaining"},
            "terms review",
        )
        assert source["operational_status"] in {
            "APPROVED",
            "BLOCKED",
            "DISABLED",
            "UNRESOLVED",
            "PROHIBITED",
        }


def test_unknown_operational_values_are_null_not_zero(client):
    """The distinction the UI depends on to render "unknown" instead of "0"."""
    payload = _data(client, "/api/v1/sources")
    for source in payload["sources"]:
        assert source["current_spend_usd"] is None
        assert source["quarantine_count"] is None
        assert source["last_run_at"] is None
        assert source["operational_data_available"] is False


def test_source_detail_shape(client):
    payload = _data(client, "/api/v1/sources/apify_redfin_4jJYDiYfxmj89iQh2")
    _require(
        payload,
        {
            "source",
            "operational_status",
            "actor",
            "tasks",
            "gate",
            "terms_review",
            "runtime_policy",
            "promotion_requirements",
            "operational_data_available",
            "operational_data_note",
            "evaluated_at",
        },
        "source detail",
    )
    _require(
        payload["gate"],
        {"by_purpose", "contact_use", "public_display", "reason_code_details"},
        "source gate",
    )


def test_config_catalog_shape(client):
    payload = _data(client, "/api/v1/config/catalog")
    _require(payload, {"entries", "note"}, "config catalog")
    for entry in payload["entries"]:
        _require(
            entry,
            {
                "config_key",
                "canonical_path",
                "title",
                "summary",
                "owner_role",
                "approval_class",
                "sensitivity",
                "activation_dependency",
                "schema_path",
                "help_source_path",
                "studio_section",
                "editable",
                "exists",
                "version",
                "status",
                "content_sha256",
                "parse_error",
            },
            f"catalog entry {entry.get('config_key')}",
        )


def test_taxonomy_shapes(client):
    codes = _data(client, "/api/v1/taxonomy/reason-codes")
    _require(codes, {"source_path", "content_sha256", "families", "count", "codes"}, "reason codes")
    for code in codes["codes"][:5]:
        _require(
            code,
            {"code", "family", "specific", "meaning", "severity", "references", "source_path"},
            "reason code",
        )

    statuses = _data(client, "/api/v1/taxonomy/statuses")
    _require(
        statuses,
        {
            "forward_path",
            "terminal_and_side",
            "reason_families",
            "canonical_enum_source",
            "source_path",
            "content_sha256",
            "verified_against_database",
            "state_machine_path",
            "note",
        },
        "statuses",
    )

    roles = _data(client, "/api/v1/taxonomy/roles")
    _require(
        roles,
        {
            "source_path",
            "content_sha256",
            "roles",
            "matrix",
            "separation_of_duties",
            "never_held_by_model",
        },
        "roles",
    )


def test_connections_shape(client):
    payload = _data(client, "/api/v1/connections")
    _require(payload, {"connectors", "note"}, "connections")
    for connector in payload["connectors"]:
        _require(
            connector,
            {
                "connector_id",
                "display_name",
                "purpose",
                "state",
                "capabilities",
                "documentation",
                "testable",
                "non_secret_settings",
                "notes",
                "secrets",
                "last_test",
            },
            f"connector {connector.get('connector_id')}",
        )
        for secret in connector["secrets"]:
            _require(
                secret,
                {
                    "ref_id",
                    "connector",
                    "key",
                    "state",
                    "backend",
                    "env_var",
                    "last_validated_at",
                    "last_rotated_at",
                    "created_by",
                    "writable_from_ui",
                    "restart_required_after_change",
                    "note",
                },
                "secret metadata",
            )
            assert "value" not in secret


def test_lead_inbox_fixture_shape(client):
    payload = _data(client, "/api/v1/leads")
    _require(
        payload,
        {"synthetic", "watermark", "market", "rows", "total", "as_of", "denominators", "note"},
        "lead inbox",
    )
    for row in payload["rows"]:
        _require(
            row,
            {
                "property_id",
                "address",
                "deal_id",
                "deal_status",
                "stage",
                "property_type",
                "sources",
                "conflict",
                "signals",
                "arv",
                "repairs",
                "offer",
                "buyer_liquidity",
                "contact_eligibility",
                "gates",
                "score",
                "score_absent_reason",
                "estimated_human_minutes",
            },
            f"lead {row.get('property_id')}",
        )
        _require(row["signals"], {"facts", "hypotheses"}, "signals")
        assert row["arv"]["fact_kind"] in {"ESTIMATE", "UNKNOWN"}


@pytest.mark.parametrize("field", ["arv", "repairs"])
def test_fixture_ranges_never_collapse_to_a_single_number(client, field):
    payload = _data(client, "/api/v1/leads")
    for row in payload["rows"]:
        value = row[field]
        if value["fact_kind"] == "ESTIMATE":
            assert {"low", "base", "high"} <= set(value)
            assert value["low"] != value["high"], "a range with equal bounds is not a range"
        else:
            assert value["reason"], "an unknown value must say why it is unknown"


def test_a_failed_gate_produces_no_score(client):
    """The single most important fixture property: absent is not zero."""
    payload = _data(client, "/api/v1/leads")
    for row in payload["rows"]:
        if not row["gates"]["passed"]:
            assert row["score"] is None, f"{row['property_id']} scored despite a failed gate"
            assert row["score_absent_reason"], "an absent score must explain itself"
        else:
            assert row["score"] is not None


def test_blocked_leads_remain_in_the_list_and_the_denominators(client):
    payload = _data(client, "/api/v1/leads")
    blocked = [row for row in payload["rows"] if not row["gates"]["passed"]]
    assert blocked, "the fixture must include blocked leads"
    assert payload["denominators"]["blocked"] == len(blocked)
    assert payload["denominators"]["properties_observed"] == len(payload["rows"])


def test_hypotheses_declare_they_are_not_inputs(client):
    payload = _data(client, "/api/v1/leads")
    hypotheses = [h for row in payload["rows"] for h in row["signals"]["hypotheses"]]
    assert hypotheses, "the fixture must include a hypothesis"
    for hypothesis in hypotheses:
        assert hypothesis["fact_kind"] == "HYPOTHESIS"
        assert hypothesis["usable_as_input"] is False


def test_source_conflict_preserves_every_assertion(client):
    payload = _data(client, "/api/v1/leads")
    conflicted = [row for row in payload["rows"] if row["conflict"]["present"]]
    assert conflicted, "the fixture must include a source disagreement"
    for row in conflicted:
        assert len(row["sources"]) >= 2
        # No reconciled or winning value is produced.
        assert "resolved_price" not in row
        assert "resolved_status" not in row
