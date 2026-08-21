"""Market and Compliance Console endpoints.

There is deliberately no ``PATCH /markets/{id}/status``. Activation is a
two-identity approval bound to an exact configuration hash, routed through the
approval service and a durable workflow runtime. Until that runtime exists, an
activation request is ``NOT_CONFIGURED`` - which is a truthful outcome, unlike a
button that flips a status field.
"""
from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

from ...capabilities.models import Capability
from ...capabilities.service import get_capability_service
from ...config_studio.catalog import read_state
from ...read_models.market import build_readiness
from ...shared.envelope import Envelope
from ..deps import envelope

router = APIRouter(prefix="/markets", tags=["markets"])


@router.get("", response_model=Envelope, summary="Markets known to this workspace")
def list_markets(request: Request) -> Envelope:
    """One workspace, one market configuration.

    The list exists because the surface contract describes one, and because a
    multi-market deployment reads the same shape. It is not padded with
    placeholder rows.
    """
    state = read_state("market.target_market")
    market = state.content or {}
    scope = market.get("market") or {}
    readiness = build_readiness()
    checklist = readiness["checklist"]

    row = {
        "market_id": scope.get("metro_name") or scope.get("state_code") or "UNCONFIGURED",
        "state_code": scope.get("state_code") or None,
        "metro_name": scope.get("metro_name") or None,
        "status": market.get("status"),
        "configuration_version": state.version,
        "configuration_sha256": state.content_sha256,
        "activation_age_days": None,
        "earliest_constituent_expiry": None,
        "title_partner_confirmed": (market.get("legal_and_closing") or {}).get("title_partner_id")
        is not None,
        "verified_buyer_threshold_met": False,
        "source_approval_complete": False,
        "blocker_count": checklist["blocker_count"],
    }
    return envelope(
        request,
        {"markets": [row], "total": 1},
        reason_codes=list(readiness["gate"].get("reason_codes") or []),
    )


@router.get("/active/readiness", response_model=Envelope, summary="Market readiness checklist and gate")
def active_readiness(request: Request) -> Envelope:
    readiness = build_readiness()
    return envelope(
        request,
        readiness,
        reason_codes=list(readiness["gate"].get("reason_codes") or []),
        warnings=[
            "Unresolved is reported as blocked. A null in a canonical file is a question "
            "nobody has answered, not an absence of restriction."
        ],
    )


@router.get("/active/configuration", response_model=Envelope, summary="The active market configuration")
def active_configuration(request: Request) -> Envelope:
    state = read_state("market.target_market")
    return envelope(request, state.to_dict())


class ActivationRequestBody(BaseModel):
    configuration_sha256: str
    justification: str = ""


@router.post(
    "/active/activation-requests",
    response_model=Envelope,
    summary="Request market activation",
)
def create_activation_request(request: Request, body: ActivationRequestBody) -> Envelope:
    """Refuses without a durable runtime, rather than recording a local intent.

    An activation request that exists only in this process would be an approval
    record with no durable home and no audit chain - worse than no request.
    """
    get_capability_service().require(Capability.WORKFLOW_START)
    # Unreachable while WORKFLOW_START is NOT_CONFIGURED. Left explicit so the
    # contract is visible: the request is created by the approval service, and
    # this endpoint never writes a market status itself.
    raise NotImplementedError(
        "activation requests are created through ApprovalService once a durable runtime exists"
    )
