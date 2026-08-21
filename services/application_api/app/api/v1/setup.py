"""Setup checklist endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Request

from ...read_models.setup import build_checklist
from ...shared.envelope import Envelope
from ..deps import envelope

router = APIRouter(prefix="/setup", tags=["setup"])


@router.get("/checklist", response_model=Envelope, summary="Setup milestones derived from live state")
def checklist(request: Request) -> Envelope:
    payload = build_checklist()
    return envelope(
        request,
        payload,
        warnings=[payload["note"]],
    )
