"""Source Operations Console endpoints.

The shape of this router is the safety property. There is no endpoint that takes
an Actor ID and an input body, because no such control may exist. A run intent
names an approved source, an approved task, and an approved purpose; the backend
materialises the Actor input from the approved template and the target market.

Run history, spend, quality metrics, and quarantine read canonical operational
state. With no database connected they report unavailable, never empty.
"""
from __future__ import annotations

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field

from ...capabilities.models import Capability
from ...capabilities.service import get_capability_service
from ...read_models.sources import get_source, list_actors, list_sources
from ...shared.envelope import Envelope, Resolution
from ...shared.problems import PolicyBlockProblem
from ..deps import envelope

router = APIRouter(tags=["sources"])


@router.get("/sources", response_model=Envelope, summary="Registered sources and their gate decisions")
def sources(request: Request) -> Envelope:
    payload = list_sources()
    codes = sorted({code for row in payload["sources"] for code in row["blocking_reason_codes"]})
    return envelope(
        request,
        payload,
        reason_codes=codes,
        warnings=[
            "Run history, spend, and quarantine require canonical operational state, which is "
            "not connected. Those fields are null meaning unknown, not zero."
        ],
    )


@router.get("/sources/{source_id}", response_model=Envelope, summary="One source, in full")
def source_detail(request: Request, source_id: str) -> Envelope:
    payload = get_source(source_id)
    codes = sorted(
        {code for d in payload["gate"]["by_purpose"] for code in d["reason_codes"]}
    )
    return envelope(request, payload, reason_codes=codes)


@router.get("/sources/{source_id}/actors", response_model=Envelope, summary="Actor registry entries")
def source_actors(request: Request, source_id: str) -> Envelope:
    detail = get_source(source_id)
    return envelope(request, {"source_id": source_id, "actor": detail["actor"], "tasks": detail["tasks"]})


@router.get("/actors", response_model=Envelope, summary="The Actor registry")
def actors(request: Request) -> Envelope:
    return envelope(request, list_actors())


class SourceRunIntentBody(BaseModel):
    """Approved identifiers only.

    Note what is absent and cannot be added: an Actor ID chosen by the caller, an
    arbitrary input document, a URL, a field list, a geography, or a cap above
    policy. Those are not omissions to be filled in later.
    """

    source_id: str
    task_template_id: str
    purpose: str
    max_items: int = Field(gt=0)
    operator_note: str = ""


@router.post("/source-run-intents", response_model=Envelope, summary="Prepare an approved source run")
def create_run_intent(request: Request, body: SourceRunIntentBody) -> Envelope:
    """Evaluate the gate, then require a durable runtime to actually reserve anything.

    The gate runs first so the operator sees the real policy answer even when the
    runtime is missing - a source that is disabled should say so rather than
    hiding behind an infrastructure message.
    """
    detail = get_source(body.source_id)
    decision = next(
        (d for d in detail["gate"]["by_purpose"] if d["purpose"] == body.purpose),
        None,
    )
    if decision is None or not decision["passed"]:
        codes = decision["reason_codes"] if decision else ["SOURCE_RIGHTS.PURPOSE_NOT_APPROVED"]
        raise PolicyBlockProblem(
            f"{body.source_id} may not run for purpose {body.purpose!r}.",
            reason_codes=list(codes),
            resolution=[
                Resolution(
                    kind="HUMAN_REVIEW",
                    owner_role="SOURCE_OWNER",
                    required_evidence=list(detail["promotion_requirements"]),
                    runbook="shared/runbooks/source_terms_change.md",
                    detail=(
                        "Complete the promotion checklist and record an approver and a review "
                        "date before this source can run."
                    ),
                )
            ],
        )
    get_capability_service().require(Capability.APIFY_PRODUCTION_RUN)
    raise NotImplementedError(
        "run reservation happens through the workflow adapter once a durable runtime exists"
    )


@router.get("/source-runs", response_model=Envelope, summary="Source run history")
def source_runs(request: Request, limit: int = Query(50, ge=1, le=200)) -> Envelope:
    get_capability_service().require(Capability.DATABASE_READ)
    raise NotImplementedError("source run history reads canonical operational state")


@router.get("/quarantine", response_model=Envelope, summary="Quarantined batches")
def quarantine(request: Request) -> Envelope:
    get_capability_service().require(Capability.DATABASE_READ)
    raise NotImplementedError("quarantine reads canonical operational state")
