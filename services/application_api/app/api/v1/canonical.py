"""Surfaces that read canonical operational state.

None of these fabricates a result. In demo mode they return watermarked synthetic
fixtures with ``synthetic: true`` on the envelope; in every other mode they
require the capability and therefore return 503 with the exact missing adapter
and its remediation.

The routes exist rather than 404ing so that the surface is navigable and its
unavailability is explained in place - which is what an operator needs in order
to know what to install next.
"""
from __future__ import annotations

from fastapi import APIRouter, Query, Request

from ...capabilities.models import Capability
from ...capabilities.service import get_capability_service
from ...demo import fixtures
from ...settings import get_settings
from ...shared.envelope import Envelope
from ...shared.problems import NotFoundProblem
from ..deps import envelope

router = APIRouter(tags=["canonical"])


def _require_db() -> None:
    get_capability_service().require(Capability.DATABASE_READ)


# --- Leads ------------------------------------------------------------------


@router.get("/leads", response_model=Envelope, summary="Lead inbox")
def leads(request: Request, limit: int = Query(50, ge=1, le=200)) -> Envelope:
    if get_settings().is_demo:
        payload = fixtures.leads()
        return envelope(request, payload, synthetic=True)
    _require_db()
    raise NotImplementedError("lead inbox reads canonical operational state")


@router.get("/leads/{property_id}", response_model=Envelope, summary="One lead")
def lead(request: Request, property_id: str) -> Envelope:
    if get_settings().is_demo:
        payload = fixtures.lead(property_id)
        if payload is None:
            raise NotFoundProblem(f"{property_id} is not in the synthetic fixture set")
        return envelope(request, payload, synthetic=True)
    _require_db()
    raise NotImplementedError("lead detail reads canonical operational state")


# --- Deals ------------------------------------------------------------------


@router.get("/deals", response_model=Envelope, summary="Deals")
def deals(request: Request) -> Envelope:
    if get_settings().is_demo:
        return envelope(request, fixtures.leads(), synthetic=True)
    _require_db()
    raise NotImplementedError("deal list reads canonical operational state")


@router.get("/deals/{deal_id}", response_model=Envelope, summary="Deal dossier")
def deal(request: Request, deal_id: str) -> Envelope:
    if get_settings().is_demo:
        payload = fixtures.deal(deal_id)
        if payload is None:
            raise NotFoundProblem(f"{deal_id} is not in the synthetic fixture set")
        return envelope(request, payload, synthetic=True)
    _require_db()
    raise NotImplementedError("deal dossier reads canonical operational state")


@router.get("/deals/{deal_id}/comps", response_model=Envelope, summary="Comp workbench data")
def comps(request: Request, deal_id: str) -> Envelope:
    _require_db()
    raise NotImplementedError("comp candidates are canonical artifacts produced by the engine")


@router.get("/deals/{deal_id}/underwriting", response_model=Envelope, summary="Underwriting scenarios")
def underwriting(request: Request, deal_id: str) -> Envelope:
    _require_db()
    raise NotImplementedError("underwriting artifacts are canonical operational state")


# --- Approvals --------------------------------------------------------------


@router.get("/approvals", response_model=Envelope, summary="Approval centre")
def approvals(request: Request) -> Envelope:
    get_capability_service().require(Capability.DATABASE_READ)
    raise NotImplementedError("approvals are canonical records bound to artifact hashes")


# --- Outreach ---------------------------------------------------------------


@router.get("/outreach-queue", response_model=Envelope, summary="Outreach queue")
def outreach(request: Request) -> Envelope:
    """Requires the send adapter even to enumerate.

    The queue is meaningful only against live eligibility decisions with real
    expiry. Rendering it from stale or absent eligibility would train an operator
    to trust a list that cannot be acted on.
    """
    get_capability_service().require(Capability.HUMAN_SEND_ADAPTER)
    raise NotImplementedError("outreach requires a verified human-send adapter")


# --- Buyers -----------------------------------------------------------------


@router.get("/buyers", response_model=Envelope, summary="Buyer graph")
def buyers(request: Request) -> Envelope:
    _require_db()
    raise NotImplementedError("buyer records are canonical operational state")


@router.get("/buyer-liquidity", response_model=Envelope, summary="Buyer liquidity heat map")
def buyer_liquidity(request: Request) -> Envelope:
    _require_db()
    raise NotImplementedError("liquidity is computed from verified buyer records")


# --- Transactions -----------------------------------------------------------


@router.get("/deals/{deal_id}/transaction", response_model=Envelope, summary="Transaction timeline")
def transaction(request: Request, deal_id: str) -> Envelope:
    _require_db()
    raise NotImplementedError("transaction state is canonical operational state")


# --- Audit and trace --------------------------------------------------------


@router.get("/audit/events", response_model=Envelope, summary="Audit explorer")
def audit_events(request: Request) -> Envelope:
    get_capability_service().require(Capability.AUDIT_READ)
    raise NotImplementedError("the audit ledger is append-only canonical state")


@router.get("/audit/chain/status", response_model=Envelope, summary="Audit chain verification")
def audit_chain(request: Request) -> Envelope:
    get_capability_service().require(Capability.AUDIT_READ)
    raise NotImplementedError("chain verification requires the audit ledger")


@router.get("/trace/{entity_type}/{entity_id}", response_model=Envelope, summary="Semantic trace")
def trace(request: Request, entity_type: str, entity_id: str) -> Envelope:
    get_capability_service().require(Capability.AUDIT_READ)
    raise NotImplementedError("semantic trace composes artifacts, stage runs, and audit events")
