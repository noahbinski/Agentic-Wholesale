"""Application API entry point.

Assembles middleware, health endpoints, and the problem-detail error contract.

Two behaviours here are deliberate:

* **Health is honest about mode.** ``/health/ready`` reports ready in demo and
  local modes with a reduced capability set and a visible label. In production it
  fails when a required dependency is absent, rather than reporting ready with a
  warning nobody reads.
* **Errors never leak.** Unhandled exceptions become an opaque internal-defect
  problem carrying a request ID. Stack traces, provider bodies, DSNs, and secrets
  do not reach a client.
"""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.deps import new_request_id
from .api.v1.router import api_router
from .capabilities.service import get_capability_service
from .engine_adapter.adapter import get_engine_adapter
from .secrets.store import redact
from .settings import RuntimeMode, get_settings
from .shared.envelope import ProblemDetail, Resolution
from .shared.problems import (
    ProblemError,
    UnsupportedProblem,
    ValidationProblem,
)
from .workflow.port import get_workflow_port

logger = logging.getLogger("wholesale_os.api")

PROBLEM_MEDIA_TYPE = "application/problem+json"

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
}

# Responses whose bodies must never sit in a shared or browser cache.
NO_STORE_PREFIXES = (
    "/api/v1/connections",
    "/api/v1/approvals",
    "/api/v1/audit",
    "/api/v1/trace",
    "/api/v1/outreach-queue",
    "/api/v1/deals",
    "/api/v1/leads",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger.info(
        "application api starting mode=%s env=%s auth=%s secrets=%s root=%s",
        settings.runtime_mode.value,
        settings.app_env.value,
        settings.auth_mode.value,
        settings.secret_backend.value,
        settings.workspace_root,
    )
    for warning in settings.warnings:
        logger.warning("startup: %s", warning)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Agentic Wholesale - Application API",
        version=settings.app_version,
        description=(
            "Adapter boundary between the operator console and the Wholesaling OS "
            "deterministic engine. Computes nothing the engine computes; exposes no "
            "capability that is not actually connected."
        ),
        lifespan=lifespan,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url=None,
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "If-Match", "Idempotency-Key", "Authorization"],
        expose_headers=["ETag", "X-Request-Id"],
        max_age=600,
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("X-Request-Id") or new_request_id()
        request.state.request_id = request_id
        started = time.monotonic()
        try:
            response = await call_next(request)
        except Exception:
            # Logged without the exception body: a provider message or a DSN can
            # carry a credential, and this is the last place to stop it.
            logger.exception("unhandled error request_id=%s path=%s", request_id, request.url.path)
            raise
        duration_ms = int((time.monotonic() - started) * 1000)
        response.headers["X-Request-Id"] = request_id
        response.headers["Server-Timing"] = f"app;dur={duration_ms}"
        for header, value in SECURITY_HEADERS.items():
            response.headers[header] = value
        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if any(request.url.path.startswith(prefix) for prefix in NO_STORE_PREFIXES):
            response.headers["Cache-Control"] = "no-store"
        return response

    _register_error_handlers(app)
    _register_health(app)
    app.include_router(api_router)
    return app


def _problem_response(request: Request, problem: ProblemDetail) -> JSONResponse:
    return JSONResponse(
        status_code=problem.status,
        content=problem.model_dump(),
        media_type=PROBLEM_MEDIA_TYPE,
        headers={"X-Request-Id": problem.request_id or ""},
    )


def _register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemError)
    async def handle_problem(request: Request, exc: ProblemError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        logger.info(
            "problem type=%s status=%s request_id=%s codes=%s",
            exc.problem_type,
            exc.status,
            request_id,
            ",".join(exc.reason_codes),
        )
        return _problem_response(
            request,
            ProblemDetail(
                type=exc.type_uri,
                title=exc.title,
                status=exc.status,
                detail=redact(exc.detail),
                instance=str(request.url.path),
                request_id=request_id,
                reason_codes=exc.reason_codes,
                resolution=exc.resolution,
                versions=exc.versions,
                retryable=exc.retryable,
                required_capability=exc.required_capability,
                capability_state=exc.capability_state,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        problem = ValidationProblem("the request body or query failed validation")
        detail = "; ".join(
            f"{'/'.join(str(p) for p in err.get('loc', []))}: {err.get('msg')}"
            for err in exc.errors()[:8]
        )
        return _problem_response(
            request,
            ProblemDetail(
                type=problem.type_uri,
                title=problem.title,
                status=problem.status,
                detail=redact(detail) or problem.detail,
                instance=str(request.url.path),
                request_id=getattr(request.state, "request_id", None),
            ),
        )

    @app.exception_handler(NotImplementedError)
    async def handle_not_implemented(request: Request, exc: NotImplementedError) -> JSONResponse:
        # Reached only if a capability check passed for something this build does
        # not implement. Reported as unsupported rather than as a server fault, so
        # the client never treats it as retryable.
        problem = UnsupportedProblem(str(exc) or "this operation is not implemented in this build")
        return _problem_response(
            request,
            ProblemDetail(
                type=problem.type_uri,
                title=problem.title,
                status=problem.status,
                detail=redact(problem.detail),
                instance=str(request.url.path),
                request_id=getattr(request.state, "request_id", None),
                resolution=[
                    Resolution(
                        kind="INSTALLATION",
                        detail=(
                            "The adapter for this operation is declared but not implemented. "
                            "See docs/ui/IMPLEMENTATION_STATUS.md for the exact contract needed."
                        ),
                        runbook="docs/ui/IMPLEMENTATION_STATUS.md",
                    )
                ],
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        logger.exception("internal defect request_id=%s", request_id)
        return _problem_response(
            request,
            ProblemDetail(
                type="urn:agentic-wholesale:problem:internal-defect",
                title="Internal defect",
                status=500,
                detail=(
                    "An internal defect occurred. Quote the request ID when reporting it. "
                    "No further detail is exposed."
                ),
                instance=str(request.url.path),
                request_id=request_id,
            ),
        )


def _register_health(app: FastAPI) -> None:
    settings = get_settings()

    @app.get("/health/live", tags=["health"], summary="Process liveness")
    async def live() -> dict[str, Any]:
        return {"status": "live"}

    @app.get("/health/ready", tags=["health"], summary="Dependency readiness for this runtime mode")
    async def ready(request: Request) -> JSONResponse:
        snapshot = get_capability_service().snapshot()
        required = _required_for_mode()
        missing = [
            c.value for c in required if not snapshot.get(c).state.is_usable
        ]
        ready_now = not missing
        payload = {
            "status": "ready" if ready_now else "not_ready",
            "runtime_mode": settings.runtime_mode.value,
            "reduced_capability_set": settings.runtime_mode is not RuntimeMode.PRODUCTION,
            "required": [c.value for c in required],
            "missing": missing,
            "usable": snapshot.usable(),
            "label": _readiness_label(),
        }
        return JSONResponse(status_code=200 if ready_now else 503, content=payload)

    @app.get("/health/dependencies", tags=["health"], summary="Detailed dependency states")
    async def dependencies(request: Request) -> dict[str, Any]:
        snapshot = get_capability_service().snapshot()
        return {
            "capabilities": snapshot.to_list(),
            "workflow_runtime": get_workflow_port().capabilities().to_dict(),
            "resolved_at": snapshot.resolved_at,
        }

    @app.get("/health/version", tags=["health"], summary="Build and workspace metadata")
    async def version() -> dict[str, Any]:
        adapter = get_engine_adapter()
        return {
            "app": settings.app_version,
            "api": settings.api_version,
            "engine": adapter.engine_version(),
            "git_commit": adapter.git_commit(),
            "runtime_mode": settings.runtime_mode.value,
        }


def _required_for_mode() -> list[Any]:
    from .capabilities.models import Capability  # noqa: PLC0415

    settings = get_settings()
    base = [Capability.CONFIG_READ, Capability.ENGINE_DOCTOR, Capability.ENGINE_VALIDATE]
    if settings.is_production:
        # Production fails readiness rather than serving in a degraded state.
        base.extend(
            [
                Capability.DATABASE_READ,
                Capability.AUDIT_WRITE,
                Capability.OBJECT_READ,
                Capability.WORKFLOW_START,
            ]
        )
    return base


def _readiness_label() -> str:
    settings = get_settings()
    if settings.is_demo:
        return "Demo mode: synthetic fixtures, no credentials, no external calls."
    if settings.runtime_mode is RuntimeMode.LOCAL_CONNECTED:
        return "Local connected mode: reduced capability set. Not a production deployment."
    return "Production mode."


app = create_app()
