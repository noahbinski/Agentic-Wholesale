"""Vocabulary endpoints.

These exist so the browser never carries a second copy of the reason-code list,
the deal-state list, or the role matrix. Each response names its source path and
content hash, so a client can cache by taxonomy version and a reviewer can see
which revision produced a rendering.
"""
from __future__ import annotations

from fastapi import APIRouter, Query, Request

from ...registries.reason_codes import load_registry as load_reason_codes
from ...registries.roles import load_registry as load_roles
from ...registries.statuses import load_registry as load_statuses
from ...shared.envelope import Envelope
from ...shared.problems import NotFoundProblem
from ..deps import envelope

router = APIRouter(prefix="/taxonomy", tags=["taxonomy"])


@router.get("/reason-codes", response_model=Envelope, summary="The enumerated reason-code set")
def reason_codes(
    request: Request,
    family: str | None = Query(None, description="Filter to one family, e.g. SOURCE_RIGHTS"),
) -> Envelope:
    registry = load_reason_codes()
    payload = registry.to_dict()
    if family:
        if family not in registry.families:
            raise NotFoundProblem(f"{family!r} is not a reason-code family")
        payload["codes"] = [c.to_dict() for c in registry.by_family(family)]
        payload["count"] = len(payload["codes"])
    return envelope(request, payload)


@router.get("/reason-codes/{code}", response_model=Envelope, summary="Resolve one reason code")
def reason_code(request: Request, code: str) -> Envelope:
    registry = load_reason_codes()
    entry = registry.get(code)
    if entry is None:
        # An unknown code is reported as unknown rather than explained. Inventing
        # an explanation for a code the taxonomy does not define is how a UI ends
        # up describing behaviour the engine does not have.
        raise NotFoundProblem(
            f"{code!r} is not defined in the reason-code taxonomy. A stage emitting it "
            "would fail validation."
        )
    return envelope(request, entry.to_dict())


@router.get("/statuses", response_model=Envelope, summary="Deal statuses and reason-code families")
def statuses(request: Request) -> Envelope:
    registry = load_statuses()
    payload = registry.to_dict()
    payload["note"] = (
        "The canonical enumeration is core.deal_status in data_model/schema.sql. This "
        "response mirrors the taxonomy; it is verified against the database only when one "
        "is connected."
    )
    return envelope(request, payload)


@router.get("/roles", response_model=Envelope, summary="Roles, permissions, separation of duties")
def roles(request: Request) -> Envelope:
    return envelope(request, load_roles().to_dict())
