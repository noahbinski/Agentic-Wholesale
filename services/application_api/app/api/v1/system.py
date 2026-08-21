"""System status, capabilities, versions, doctor, and tool checks."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request

from ...capabilities.service import get_capability_service
from ...engine_adapter.adapter import get_engine_adapter
from ...registries.roles import load_registry as load_roles
from ...settings import get_settings
from ...shared.envelope import Envelope, utc_now_iso
from ...workflow.port import get_workflow_port
from ..deps import current_principal, envelope

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/status", response_model=Envelope, summary="Overall installation status")
def system_status(request: Request) -> Envelope:
    settings = get_settings()
    snapshot = get_capability_service().snapshot()
    principal = current_principal(settings)
    workflow = get_workflow_port().capabilities()

    degraded = [
        s.to_dict()
        for s in snapshot.statuses.values()
        if not s.state.is_usable
    ]
    return envelope(
        request,
        {
            "runtime_mode": settings.runtime_mode.value,
            "app_env": settings.app_env.value,
            "auth_mode": settings.auth_mode.value,
            "secret_backend": settings.secret_backend.value,
            "deployment_name": settings.deployment_name,
            "organization_display_name": settings.organization_display_name or None,
            "workspace_root": str(settings.workspace_root),
            "principal": principal.to_dict(),
            "workflow_runtime": workflow.to_dict(),
            "capability_summary": {
                "usable": snapshot.usable(),
                "unavailable_count": len(degraded),
                "total": len(snapshot.statuses),
            },
            "unavailable": degraded,
            "resolved_at": snapshot.resolved_at,
        },
    )


@router.get("/capabilities", response_model=Envelope, summary="Every capability and its exact state")
def capabilities(request: Request) -> Envelope:
    snapshot = get_capability_service().snapshot()
    return envelope(
        request,
        {"capabilities": snapshot.to_list(), "resolved_at": snapshot.resolved_at},
    )


@router.get("/versions", response_model=Envelope, summary="Build, engine, and workspace versions")
def versions(request: Request) -> Envelope:
    settings = get_settings()
    adapter = get_engine_adapter()
    return envelope(
        request,
        {
            "app": settings.app_version,
            "api": settings.api_version,
            "engine": adapter.engine_version(),
            "calculation_version": adapter.calculation_version(),
            "git_commit": adapter.git_commit(),
            "git_working_tree_dirty": adapter.git_dirty(),
            "workspace_root": str(settings.workspace_root),
            "schema_count": len(adapter.list_schemas()),
        },
    )


@router.post("/doctor", response_model=Envelope, summary="Run the deterministic engine doctor")
def run_doctor(request: Request) -> Envelope:
    """Runs the real CLI. Findings are passed through verbatim.

    A passing doctor means the workspace is internally consistent. It does not
    mean a market is legally or economically ready, and the warning travels with
    the result so the two are never confused.
    """
    result = get_engine_adapter().doctor()
    warnings = [
        "A passing doctor confirms configuration consistency only. It is not evidence "
        "that a market is legally, contractually, or economically ready to operate."
    ]
    return envelope(request, result.to_dict(), warnings=warnings)


@router.get("/tool-check", response_model=Envelope, summary="Evaluate the stage tool allowlist")
def tool_check(
    request: Request,
    stage: str = Query(..., description="Stage directory name, e.g. 01_source_ingestion"),
    tool: str = Query(..., description="Tool identifier, e.g. apify_get_run"),
) -> Envelope:
    decision = get_engine_adapter().check_tool(tool, stage)
    return envelope(request, decision, reason_codes=list(decision.get("reason_codes") or []))


@router.get("/access", response_model=Envelope, summary="Roles, permission matrix, separation of duties")
def access(request: Request) -> Envelope:
    registry = load_roles()
    settings = get_settings()
    principal = current_principal(settings)
    payload: dict[str, Any] = registry.to_dict()
    payload["principal"] = principal.to_dict()
    payload["separation_note"] = (
        "A solo operator holding several roles still needs a second identity, or a "
        "documented and logged compensating control, for each pair. The system does not "
        "silently permit self-approval because there is only one person."
    )
    payload["evaluated_at"] = utc_now_iso()
    return envelope(request, payload)
