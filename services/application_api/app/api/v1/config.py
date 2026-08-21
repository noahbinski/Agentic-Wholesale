"""Configuration Studio endpoints: catalog, files, schemas, and the draft lifecycle.

Editing never touches ``_config/``. A draft lives in local application storage,
carries its base hash, and has no effect on any decision until an approved
promotion writes it atomically.
"""
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Header, Query, Request
from pydantic import BaseModel, Field

from ...capabilities.models import Capability
from ...capabilities.service import get_capability_service
from ...config_studio import service as studio
from ...config_studio.catalog import entries, get_entry, read_state
from ...config_studio.drafts import get_draft_store
from ...engine_adapter.adapter import get_engine_adapter
from ...settings import get_settings
from ...shared.envelope import Envelope, Resolution
from ...shared.problems import (
    MalformedRequestProblem,
    NotFoundProblem,
    PolicyBlockProblem,
    StateConflictProblem,
    ValidationProblem,
)
from ..deps import current_principal, envelope

router = APIRouter(prefix="/config", tags=["configuration"])


# --- Catalog and canonical reads --------------------------------------------


@router.get("/catalog", response_model=Envelope, summary="Registered configuration files")
def catalog(request: Request) -> Envelope:
    rows = []
    for entry in entries():
        state = read_state(entry.config_key, include_content=False)
        rows.append(state.to_dict(include_content=False))
    return envelope(
        request,
        {
            "entries": rows,
            "note": (
                "Registration is an allowlist. A configuration file that is not registered "
                "here is read-only until it is deliberately classified."
            ),
        },
    )


@router.get("/files/{config_key}", response_model=Envelope, summary="Read one canonical file")
def read_file(request: Request, config_key: str) -> Envelope:
    state = read_state(config_key)
    warnings = []
    if state.parse_error:
        warnings.append(state.parse_error)
    return envelope(request, state.to_dict(), warnings=warnings)


@router.get("/files/{config_key}/schema", response_model=Envelope, summary="The file's JSON Schema")
def read_schema(request: Request, config_key: str) -> Envelope:
    entry = get_entry(config_key)
    settings = get_settings()
    if not entry.schema_path:
        return envelope(
            request,
            {
                "config_key": config_key,
                "schema_path": None,
                "schema": None,
                "note": (
                    "No JSON Schema is registered for this file. Form generation falls back to "
                    "presentation metadata, and validation relies on semantic checks and the "
                    "engine's own loaders."
                ),
            },
        )
    path = settings.workspace_root / entry.schema_path
    if not path.exists():
        raise NotFoundProblem(f"{entry.schema_path} is absent from the workspace")
    return envelope(
        request,
        {
            "config_key": config_key,
            "schema_path": entry.schema_path,
            "schema": json.loads(path.read_text(encoding="utf-8")),
        },
    )


@router.get("/schemas", response_model=Envelope, summary="Canonical artifact schemas")
def schemas(request: Request) -> Envelope:
    return envelope(request, {"schemas": get_engine_adapter().list_schemas()})


# --- Drafts -----------------------------------------------------------------


class CreateDraftBody(BaseModel):
    config_key: str
    start_from: str = Field(
        default="CURRENT",
        description="CURRENT copies the canonical file; BLANK starts from an empty mapping.",
    )
    notes: str = ""


class PatchDraftBody(BaseModel):
    content: dict[str, Any]
    notes: str | None = None


@router.get("/drafts", response_model=Envelope, summary="List drafts")
def list_drafts(request: Request, config_key: str | None = Query(None)) -> Envelope:
    drafts = get_draft_store().list(config_key=config_key)
    return envelope(request, {"drafts": [d.to_dict() for d in drafts]})


@router.post("/drafts", response_model=Envelope, status_code=201, summary="Create a draft")
def create_draft(request: Request, body: CreateDraftBody) -> Envelope:
    get_capability_service().require(Capability.CONFIG_DRAFT_WRITE)
    entry = get_entry(body.config_key)
    if not entry.editable:
        raise PolicyBlockProblem(
            f"{entry.canonical_path} is protected and is not editable through the Studio.",
            resolution=[
                Resolution(
                    kind="HUMAN_REVIEW",
                    owner_role=entry.owner_role,
                    detail="Legal text and field maps change through counsel review, not a form.",
                )
            ],
        )
    state = read_state(body.config_key)
    if body.start_from not in {"CURRENT", "BLANK"}:
        raise MalformedRequestProblem("start_from must be CURRENT or BLANK")
    content = dict(state.content or {}) if body.start_from == "CURRENT" else {}
    principal = current_principal()

    draft = get_draft_store().create(
        config_key=entry.config_key,
        canonical_path=entry.canonical_path,
        base_content=state.content,
        base_version=state.version,
        base_sha256=state.content_sha256,
        content=content,
        owner=principal.subject,
        notes=body.notes,
    )
    return envelope(
        request,
        draft.to_dict(),
        warnings=[
            "A draft is a working artifact. Gates continue to read the canonical file until "
            "an approved draft is promoted."
        ],
    )


@router.get("/drafts/{draft_id}", response_model=Envelope, summary="Read a draft")
def get_draft(request: Request, draft_id: str) -> Envelope:
    store = get_draft_store()
    draft = store.get(draft_id)
    payload = draft.to_dict()
    payload["content"] = store.content(draft_id)
    payload["revisions"] = store.revisions(draft_id)
    return envelope(request, payload)


@router.patch("/drafts/{draft_id}", response_model=Envelope, summary="Edit a draft")
def patch_draft(
    request: Request,
    draft_id: str,
    body: PatchDraftBody,
    if_match: str | None = Header(None, alias="If-Match"),
) -> Envelope:
    get_capability_service().require(Capability.CONFIG_DRAFT_WRITE)
    if not if_match:
        raise MalformedRequestProblem(
            "If-Match is required. Editing without a revision token would silently overwrite "
            "another operator's work."
        )
    principal = current_principal()
    draft = get_draft_store().update(
        draft_id,
        content=body.content,
        actor=principal.subject,
        if_match=if_match.strip('"'),
        notes=body.notes,
    )
    return envelope(
        request,
        draft.to_dict(),
        warnings=["Editing invalidated any review already gathered; approval binds to a hash."],
    )


@router.post("/drafts/{draft_id}/validate", response_model=Envelope, summary="Validate a draft")
def validate_draft(
    request: Request,
    draft_id: str,
    run_doctor: bool = Query(False, description="Also run the engine doctor against the workspace."),
) -> Envelope:
    store = get_draft_store()
    draft = store.get(draft_id)
    entry = get_entry(draft.config_key)
    content = store.content(draft_id)

    evidence = studio.validate_content(entry, content, run_doctor=run_doctor)
    diff = studio.compute_diff(entry, read_state(draft.config_key).content, content)
    store.record_validation(
        draft_id,
        validation=evidence.to_dict(),
        doctor=evidence.doctor,
        diff=diff,
    )
    reason_codes = [
        e["reason_code"] for e in evidence.semantic_errors if e.get("reason_code")
    ]
    return envelope(
        request,
        {"validation": evidence.to_dict(), "diff": diff, "draft": store.get(draft_id).to_dict()},
        reason_codes=reason_codes,
    )


@router.get("/drafts/{draft_id}/diff", response_model=Envelope, summary="Diff a draft against canonical")
def diff_draft(request: Request, draft_id: str) -> Envelope:
    store = get_draft_store()
    draft = store.get(draft_id)
    entry = get_entry(draft.config_key)
    diff = studio.compute_diff(entry, read_state(draft.config_key).content, store.content(draft_id))
    return envelope(request, diff)


@router.post("/drafts/{draft_id}/bump-version", response_model=Envelope, summary="Propose the next version")
def bump_version(request: Request, draft_id: str) -> Envelope:
    store = get_draft_store()
    draft = store.get(draft_id)
    content = dict(store.content(draft_id))
    content["version"] = studio.next_version(draft.base_version)
    updated = store.update(
        draft_id,
        content=content,
        actor=current_principal().subject,
        if_match=draft.etag,
    )
    return envelope(request, updated.to_dict())


@router.post("/drafts/{draft_id}/submit-review", response_model=Envelope, summary="Submit for review")
def submit_review(request: Request, draft_id: str) -> Envelope:
    store = get_draft_store()
    draft = store.get(draft_id)
    if not draft.validation or not draft.validation.get("valid"):
        raise StateConflictProblem(
            "the draft has not been validated, or validation did not pass; review is refused"
        )
    entry = get_entry(draft.config_key)
    updated = store.set_state(draft_id, "IN_REVIEW", actor=current_principal().subject)

    principal = current_principal()
    self_approval = entry.owner_role in principal.roles
    return envelope(
        request,
        {
            "draft": updated.to_dict(),
            "approval": {
                "required_role": entry.owner_role,
                "approval_class": entry.approval_class.value,
                "bound_to_sha256": draft.proposed_sha256,
                "separation_of_duties": {
                    "satisfied": False,
                    "detail": (
                        "The requester holds the approving role. A second identity, or a "
                        "documented compensating control, is required before promotion."
                        if self_approval
                        else "A holder of the approving role must approve this exact hash."
                    ),
                },
            },
        },
        warnings=[
            "Approval binds to the exact proposed hash. Any further edit invalidates it."
        ],
    )


@router.post("/drafts/{draft_id}/withdraw", response_model=Envelope, summary="Withdraw a draft")
def withdraw(request: Request, draft_id: str) -> Envelope:
    updated = get_draft_store().set_state(draft_id, "WITHDRAWN", actor=current_principal().subject)
    return envelope(request, updated.to_dict())


@router.post("/drafts/{draft_id}/promote-local", response_model=Envelope, summary="Promote a draft")
def promote_local(request: Request, draft_id: str) -> Envelope:
    """Write a reviewed draft into its canonical path, atomically and locally.

    Never pushes to a remote. Publishing a configuration change beyond this
    machine is a deliberate human act outside the application.
    """
    store = get_draft_store()
    draft = store.get(draft_id)
    entry = get_entry(draft.config_key)
    principal = current_principal()

    # Separation of duties is enforced here, not merely displayed. A single
    # identity that authored the draft cannot also be its approver.
    if draft.owner == principal.subject and entry.approval_class.value in {
        "MARKET_ACTIVATION",
        "POLICY_CHANGE",
        "SOURCE_GOVERNANCE",
        "SCORE_MODEL",
    }:
        raise PolicyBlockProblem(
            "the draft author cannot also approve its promotion; a second identity or a "
            "documented compensating control is required",
            reason_codes=["HUMAN_REVIEW.GATE_PENDING"],
            resolution=[
                Resolution(
                    kind="HUMAN_REVIEW",
                    owner_role=entry.owner_role,
                    required_evidence=[
                        "A second authenticated identity holding the approving role",
                        f"An approval bound to {draft.proposed_sha256}",
                    ],
                    detail=(
                        "Policy change and policy-change approval are a separation-of-duties "
                        "pair. A solo installation records a compensating control rather than "
                        "self-approving."
                    ),
                )
            ],
        )

    result = studio.promote(draft, actor=principal.subject)
    return envelope(
        request,
        result.to_dict(),
        warnings=(
            [
                "This file is an activation dependency. The recorded activation hash is now "
                "stale and the market must be reactivated through its approval path."
            ]
            if result.requires_reactivation
            else []
        ),
    )


@router.post("/validate-artifact", response_model=Envelope, summary="Validate an artifact against a schema")
def validate_artifact(
    request: Request,
    schema: str = Query(..., description="Schema file name, e.g. comp_set.schema.json"),
    artifact: dict[str, Any] | None = None,
) -> Envelope:
    if artifact is None:
        raise MalformedRequestProblem("an artifact body is required")
    result = get_engine_adapter().validate_artifact(artifact, schema)
    codes = list(result.get("invalid_reason_codes") or [])
    if codes:
        raise ValidationProblem(
            "the artifact carries reason codes the taxonomy does not define",
            reason_codes=codes,
        )
    return envelope(request, result)
