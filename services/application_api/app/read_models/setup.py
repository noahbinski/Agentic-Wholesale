"""Setup checklist, derived from live state rather than from a stored flag.

Every milestone is recomputed from capabilities, configuration, and drafts on each
request. A browser-side "setup complete" checkbox would survive a database going
away; this cannot.

There is deliberately no generic "Setup complete" milestone. A user can finish
every technical step while the operating system correctly remains blocked, and
conflating the two teaches operators that a green tick means they may proceed.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..capabilities.models import Capability, CapabilityState
from ..capabilities.service import get_capability_service
from ..config_studio.catalog import read_state
from ..config_studio.drafts import get_draft_store
from ..settings import get_settings
from ..shared.envelope import utc_now_iso

MILESTONES = (
    "APPLICATION_BOOTSTRAPPED",
    "INFRASTRUCTURE_CONNECTED",
    "CREDENTIALS_CONFIGURED",
    "STRATEGY_DRAFTED",
    "STRATEGY_VALIDATED",
    "READINESS_BLOCKED",
    "APPROVALS_PENDING",
    "MARKET_ACTIVATED",
)


@dataclass
class Step:
    step_id: str
    title: str
    summary: str
    state: str
    """COMPLETE | IN_PROGRESS | NOT_STARTED | BLOCKED | NOT_APPLICABLE"""
    route: str
    detail: str
    blocking_capabilities: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_id": self.step_id,
            "title": self.title,
            "summary": self.summary,
            "state": self.state,
            "route": self.route,
            "detail": self.detail,
            "blocking_capabilities": list(self.blocking_capabilities),
        }


def build_checklist() -> dict[str, Any]:
    settings = get_settings()
    snapshot = get_capability_service().snapshot()

    def cap(capability: Capability) -> CapabilityState:
        return snapshot.get(capability).state

    market_state = read_state("market.target_market")
    market = market_state.content or {}
    drafts = get_draft_store().list(config_key="market.target_market")
    validated_drafts = [
        d for d in drafts if d.validation and d.validation.get("valid") and d.state != "WITHDRAWN"
    ]

    infra_ready = cap(Capability.DATABASE_READ).is_usable and cap(Capability.OBJECT_READ).is_usable
    any_credential = cap(Capability.APIFY_DISCOVERY).is_usable or cap(Capability.MODEL_CALL).is_usable
    market_approved = market.get("status") == "APPROVED"

    steps = [
        Step(
            step_id="mode",
            title="Choose a runtime mode",
            summary="Demo, local connected, or production.",
            state="COMPLETE",
            route="/setup",
            detail=(
                f"Running in {settings.runtime_mode.value} with APP_ENV={settings.app_env.value}. "
                "Demo accepts no credentials and reaches nothing external."
            ),
        ),
        Step(
            step_id="diagnostics",
            title="Verify the workspace and engine",
            summary="Configuration parses, schemas validate, gates are consistent.",
            state="COMPLETE" if cap(Capability.ENGINE_DOCTOR).is_usable else "BLOCKED",
            route="/setup/diagnostics",
            detail=(
                "A passing doctor means the workspace is internally consistent. It does not "
                "mean a market is legally or economically ready."
            ),
        ),
        Step(
            step_id="identity",
            title="Configure authentication and access",
            summary="OIDC and MFA in production; a marked local identity in development only.",
            state=(
                "COMPLETE"
                if settings.oidc_issuer
                else ("IN_PROGRESS" if settings.allows_local_dev_identity else "NOT_STARTED")
            ),
            route="/setup/integrations",
            detail=(
                "Local development identity is active and clearly marked. Production refuses it."
                if settings.allows_local_dev_identity
                else "An OIDC issuer is configured."
                if settings.oidc_issuer
                else "No identity provider is configured."
            ),
        ),
        Step(
            step_id="infrastructure",
            title="Connect canonical state infrastructure",
            summary="PostgreSQL with RLS, and private object storage.",
            state="COMPLETE" if infra_ready else "NOT_STARTED",
            route="/setup/integrations",
            detail=(
                "Canonical operational state is reachable."
                if infra_ready
                else "Lead, deal, buyer, approval, transaction, and audit surfaces stay unavailable "
                "until a verified database and private object storage are connected."
            ),
            blocking_capabilities=()
            if infra_ready
            else (Capability.DATABASE_READ.value, Capability.OBJECT_READ.value),
        ),
        Step(
            step_id="credentials",
            title="Connect Apify and a model provider",
            summary="Write-only credentials, tested without running anything.",
            state="COMPLETE" if any_credential else "NOT_STARTED",
            route="/setup/integrations",
            detail=(
                "A credential authenticating is not an approval. Sources remain disabled and "
                "models remain unevaluated until their own records say otherwise."
            ),
            blocking_capabilities=()
            if any_credential
            else (Capability.APIFY_DISCOVERY.value, Capability.MODEL_CALL.value),
        ),
        Step(
            step_id="strategy",
            title="Draft your market and strategy",
            summary="A blank, schema-valid draft. No preconfigured strategy ships.",
            state=(
                "COMPLETE"
                if validated_drafts
                else ("IN_PROGRESS" if drafts else "NOT_STARTED")
            ),
            route="/strategy",
            detail=(
                f"{len(drafts)} draft(s), {len(validated_drafts)} validated."
                if drafts
                else "The shipped configuration is blank and DRAFT. It is a starting point, "
                "not a recommendation."
            ),
        ),
        Step(
            step_id="sources",
            title="Promote at least one source",
            summary="Identity, schema, terms, rights, adapter, contract tests, and an approver.",
            state="NOT_STARTED",
            route="/sources",
            detail=(
                "Every registered source is disabled and every Actor is unpromoted. "
                "A source stays disabled until all required evidence and approvals exist."
            ),
        ),
        Step(
            step_id="readiness",
            title="Establish legal, title, and buyer readiness",
            summary="Counsel certification, a title partner, verified buyer depth.",
            state="NOT_STARTED",
            route="/market/readiness",
            detail=(
                "Evidence, issuer, dates, and reviewer are required. Nothing here can be "
                "marked complete by assertion."
            ),
        ),
        Step(
            step_id="activation",
            title="Request market activation",
            summary="Two distinct identities, bound to an exact configuration hash.",
            state="COMPLETE" if market_approved else "BLOCKED",
            route="/market/readiness",
            detail=(
                "Market status is APPROVED."
                if market_approved
                else "Activation requires an approval service and a durable workflow runtime. "
                "No single user, and no part of this application, writes the market status."
            ),
            blocking_capabilities=() if market_approved else (Capability.WORKFLOW_START.value,),
        ),
    ]

    milestone = _milestone(
        infra_ready=infra_ready,
        any_credential=any_credential,
        drafts=bool(drafts),
        validated=bool(validated_drafts),
        market_approved=market_approved,
    )

    return {
        "runtime_mode": settings.runtime_mode.value,
        "app_env": settings.app_env.value,
        "milestone": milestone,
        "milestones": list(MILESTONES),
        "steps": [s.to_dict() for s in steps],
        "complete_count": sum(1 for s in steps if s.state == "COMPLETE"),
        "total_count": len(steps),
        "note": (
            "There is no generic setup-complete state. Technical setup can finish while the "
            "operating system correctly remains blocked."
        ),
        "warnings": list(settings.warnings),
        "evaluated_at": utc_now_iso(),
    }


def _milestone(
    *,
    infra_ready: bool,
    any_credential: bool,
    drafts: bool,
    validated: bool,
    market_approved: bool,
) -> str:
    if market_approved:
        return "MARKET_ACTIVATED"
    if validated:
        # A validated strategy that cannot be activated is blocked on readiness,
        # not waiting on the operator to click something.
        return "READINESS_BLOCKED"
    if drafts:
        return "STRATEGY_DRAFTED"
    if any_credential:
        return "CREDENTIALS_CONFIGURED"
    if infra_ready:
        return "INFRASTRUCTURE_CONNECTED"
    return "APPLICATION_BOOTSTRAPPED"
