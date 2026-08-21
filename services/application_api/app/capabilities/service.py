"""Capability resolution.

Every capability is resolved from what is actually connected, never from the
presence of a URL or a token. A token in the environment makes ``APIFY_DISCOVERY``
possible; it does not make ``APIFY_PRODUCTION_RUN`` possible, because a production
run additionally needs a durable workflow runtime, an approved source, and an
approved Actor - and this file says so explicitly rather than letting the UI
guess.

Dependencies are declared, so a missing database degrades everything downstream
of it in one place instead of in twenty route handlers.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..secrets.store import APIFY_TOKEN, SecretState, get_secret_store
from ..settings import RuntimeMode, Settings, get_settings
from ..shared.envelope import utc_now_iso
from ..shared.problems import CapabilityUnavailableProblem, UnsupportedProblem
from .models import Capability, CapabilityState, CapabilityStatus, Remediation

ALL_MODES = ("DEMO", "LOCAL_CONNECTED", "PRODUCTION")
CONNECTED_MODES = ("LOCAL_CONNECTED", "PRODUCTION")


@dataclass
class CapabilitySnapshot:
    statuses: dict[Capability, CapabilityStatus]
    resolved_at: str

    def get(self, capability: Capability) -> CapabilityStatus:
        return self.statuses[capability]

    def usable(self) -> list[str]:
        return [c.value for c, s in self.statuses.items() if s.state.is_usable]

    def to_list(self) -> list[dict[str, Any]]:
        return [s.to_dict() for s in self.statuses.values()]


class CapabilityService:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings

    @property
    def settings(self) -> Settings:
        """Resolved per call, not captured at construction.

        Capturing settings in a long-lived service is how a process ends up
        reporting a capability state that no longer reflects its configuration.
        """
        return self._settings or get_settings()

    # --- Resolution ---------------------------------------------------------

    def snapshot(self) -> CapabilitySnapshot:
        s = self.settings
        out: dict[Capability, CapabilityStatus] = {}

        def put(status: CapabilityStatus) -> None:
            out[status.capability] = status

        # --- Always available: the deterministic core is in the repository. ---
        put(
            CapabilityStatus(
                capability=Capability.CONFIG_READ,
                state=CapabilityState.AVAILABLE,
                reason="Canonical configuration is read from the mounted workspace.",
                configured_connection=str(s.workspace_root),
                available_in_runtime_modes=ALL_MODES,
                permitted_roles=("READ_ONLY_AUDITOR", "PRINCIPAL_OPERATOR", "LEGAL_COMPLIANCE_OWNER"),
                operational_consequence="Policy, strategy, and source governance are readable.",
            )
        )
        put(
            CapabilityStatus(
                capability=Capability.ENGINE_DOCTOR,
                state=CapabilityState.AVAILABLE,
                reason="The deterministic engine CLI is importable from the workspace root.",
                required_adapter="engine.cli",
                available_in_runtime_modes=ALL_MODES,
                operational_consequence="Workspace consistency can be verified on demand.",
            )
        )
        put(
            CapabilityStatus(
                capability=Capability.ENGINE_VALIDATE,
                state=CapabilityState.AVAILABLE,
                reason="Canonical JSON Schemas are present and validate.",
                required_adapter="engine.validation.schema_validator",
                available_in_runtime_modes=ALL_MODES,
                operational_consequence="Artifacts and configuration drafts can be validated.",
            )
        )

        # --- Configuration authoring ---
        if s.is_demo:
            put(
                CapabilityStatus(
                    capability=Capability.CONFIG_DRAFT_WRITE,
                    state=CapabilityState.AVAILABLE,
                    reason="Drafts are written to local application storage and are non-canonical.",
                    configured_connection=str(s.local_data_root / "config_drafts"),
                    available_in_runtime_modes=ALL_MODES,
                    operational_consequence="A strategy draft can be authored and validated.",
                )
            )
            put(
                CapabilityStatus(
                    capability=Capability.CONFIG_PROMOTE_LOCAL,
                    state=CapabilityState.BLOCKED_BY_POLICY,
                    reason="Demo mode never writes to canonical configuration.",
                    available_in_runtime_modes=CONNECTED_MODES,
                    operational_consequence=(
                        "Drafts can be validated and exported, but nothing reaches _config/."
                    ),
                    remediation=Remediation(
                        summary="Restart in local connected mode to promote a validated draft.",
                        steps=("Set APP_RUNTIME_MODE=LOCAL_CONNECTED", "Restart the API"),
                        setup_route="/setup",
                    ),
                )
            )
        else:
            put(
                CapabilityStatus(
                    capability=Capability.CONFIG_DRAFT_WRITE,
                    state=CapabilityState.AVAILABLE,
                    reason="Drafts are written to local application storage and are non-canonical.",
                    configured_connection=str(s.local_data_root / "config_drafts"),
                    available_in_runtime_modes=ALL_MODES,
                    permitted_roles=("PRINCIPAL_OPERATOR", "LEGAL_COMPLIANCE_OWNER", "ACQUISITIONS_LEAD"),
                    operational_consequence="A strategy draft can be authored and validated.",
                )
            )
            put(
                CapabilityStatus(
                    capability=Capability.CONFIG_PROMOTE_LOCAL,
                    state=CapabilityState.AVAILABLE,
                    reason=(
                        "A validated, reviewed draft can be promoted atomically into the "
                        "canonical path. Promotion never pushes to a remote."
                    ),
                    configured_connection=str(s.workspace_root / "_config"),
                    available_in_runtime_modes=CONNECTED_MODES,
                    permitted_roles=("PRINCIPAL_OPERATOR", "LEGAL_COMPLIANCE_OWNER"),
                    operational_consequence="An approved configuration change can take effect locally.",
                )
            )

        # --- Canonical state ---
        db = self._database(s)
        put(db)
        put(
            self._dependent(
                Capability.DATABASE_WRITE,
                db,
                reason_when_ok=(
                    "A write pool is configured, but every mutation additionally requires "
                    "authorization, policy, and approval preflight."
                ),
                consequence="Operational records can be created or transitioned.",
                roles=("PRINCIPAL_OPERATOR", "ACQUISITIONS_LEAD", "SOURCE_OWNER"),
            )
        )
        put(
            self._scoped_pool(
                Capability.PII_READ,
                url=s.pii_database_url,
                adapter="PostgreSQL (wos_pii role)",
                consequence="Owner and contact detail can be read by an authorized role, and audited.",
                env_var="PII_DATABASE_URL",
                roles=("PRINCIPAL_OPERATOR", "ACQUISITIONS_OPERATOR", "LEGAL_COMPLIANCE_OWNER"),
            )
        )
        put(
            self._scoped_pool(
                Capability.AUDIT_READ,
                url=s.audit_database_url or s.database_url,
                adapter="PostgreSQL (audit schema)",
                consequence="The audit explorer, chain verification, and semantic trace can load.",
                env_var="AUDIT_DATABASE_URL",
                roles=("READ_ONLY_AUDITOR", "SECURITY_OWNER", "PRINCIPAL_OPERATOR"),
            )
        )
        put(
            self._scoped_pool(
                Capability.AUDIT_WRITE,
                url=s.audit_database_url or s.database_url,
                adapter="PostgreSQL (wos_audit_writer role, append-only)",
                consequence="Application events can be appended to the audit ledger.",
                env_var="AUDIT_DATABASE_URL",
                roles=(),
            )
        )

        # --- Object storage ---
        object_ready = bool(s.object_store_endpoint and s.object_store_bucket)
        for capability, consequence in (
            (Capability.OBJECT_READ, "Evidence, snapshots, and documents can be opened."),
            (Capability.OBJECT_WRITE, "Completed provider datasets and rendered drafts can be stored."),
        ):
            put(
                CapabilityStatus(
                    capability=capability,
                    state=CapabilityState.AVAILABLE if object_ready else CapabilityState.NOT_CONFIGURED,
                    reason=(
                        "Private object storage is configured."
                        if object_ready
                        else "No S3-compatible private object storage is configured."
                    ),
                    required_adapter="ObjectStore (S3-compatible, private, versioned)",
                    configured_connection=s.object_store_endpoint,
                    available_in_runtime_modes=CONNECTED_MODES,
                    operational_consequence=consequence,
                    remediation=None
                    if object_ready
                    else Remediation(
                        summary="Configure a private bucket and its endpoint.",
                        steps=(
                            "Set OBJECT_STORE_ENDPOINT and OBJECT_STORE_BUCKET",
                            "Provide OBJECT_STORE_ACCESS_KEY and OBJECT_STORE_SECRET_KEY",
                            "Enable versioning and encryption on the bucket",
                        ),
                        setup_route="/setup/integrations",
                        documentation="docs/ui/DEPLOYMENT.md",
                    ),
                )
            )

        # --- Workflow ---
        workflow = self._workflow(s)
        put(workflow)
        put(
            self._dependent(
                Capability.WORKFLOW_SIGNAL,
                workflow,
                reason_when_ok="Approval, hold, release, and opt-out signals can reach the runtime.",
                consequence="Human decisions can be delivered to a running operation.",
                roles=("PRINCIPAL_OPERATOR", "LEGAL_COMPLIANCE_OWNER", "SOURCE_OWNER"),
            )
        )

        # --- Apify ---
        for status in self._apify(s, workflow):
            put(status)

        # --- Model gateway ---
        put(self._model(s))

        # --- External human-action adapters ---
        put(
            CapabilityStatus(
                capability=Capability.HUMAN_SEND_ADAPTER,
                state=CapabilityState.NOT_CONFIGURED,
                reason="No human-send adapter is connected.",
                required_adapter="HumanSendPort",
                available_in_runtime_modes=("PRODUCTION",),
                operational_consequence=(
                    "The outreach queue is a review and preview surface. Nothing can be sent."
                ),
                depends_on=(Capability.WORKFLOW_START.value,),
                remediation=Remediation(
                    summary=(
                        "Outreach dispatch additionally requires the Phase 1 release gate, a "
                        "certified market and channel policy, and a reviewed send adapter."
                    ),
                    steps=(
                        "Complete Market, Source, Lead, Dossier, Comp, Approval, and Audit surfaces",
                        "Connect a durable workflow runtime",
                        "Implement and review a channel-specific send adapter",
                    ),
                    documentation="docs/ui/ARCHITECTURE.md",
                ),
            )
        )
        put(
            CapabilityStatus(
                capability=Capability.ESIGN_ADAPTER,
                state=CapabilityState.NOT_CONFIGURED,
                reason="No delivery or e-signature adapter is connected.",
                required_adapter="ESignPort",
                available_in_runtime_modes=("PRODUCTION",),
                operational_consequence=(
                    "Offers and contracts can be prepared and reviewed. Delivery and signature "
                    "remain human-only actions outside this application."
                ),
                depends_on=(Capability.OBJECT_WRITE.value, Capability.WORKFLOW_START.value),
                remediation=Remediation(
                    summary="Requires a certified state pack, object storage, and a reviewed adapter.",
                    documentation="docs/ui/ARCHITECTURE.md",
                ),
            )
        )

        return CapabilitySnapshot(statuses=out, resolved_at=utc_now_iso())

    # --- Individual resolvers ----------------------------------------------

    def _database(self, s: Settings) -> CapabilityStatus:
        if s.is_demo:
            return CapabilityStatus(
                capability=Capability.DATABASE_READ,
                state=CapabilityState.NOT_CONFIGURED,
                reason="Demo mode reads synthetic fixtures and connects to no database.",
                required_adapter="PostgreSQL 15+ with PostGIS",
                available_in_runtime_modes=CONNECTED_MODES,
                operational_consequence=(
                    "Lead, deal, buyer, approval, and audit surfaces show watermarked "
                    "synthetic data that has no operational meaning."
                ),
                remediation=Remediation(
                    summary="Restart in local connected mode against a bootstrapped database.",
                    steps=("Run make local-bootstrap", "Set APP_RUNTIME_MODE=LOCAL_CONNECTED"),
                    setup_route="/setup/integrations",
                ),
            )
        if not s.database_url:
            return CapabilityStatus(
                capability=Capability.DATABASE_READ,
                state=CapabilityState.NOT_CONFIGURED,
                reason="DATABASE_URL is not set, so no canonical operational state is reachable.",
                required_adapter="PostgreSQL 15+ with PostGIS applying data_model/schema.sql",
                available_in_runtime_modes=CONNECTED_MODES,
                operational_consequence=(
                    "Lead, deal, buyer, approval, transaction, and audit surfaces cannot load. "
                    "Configuration, market readiness, and source governance still work."
                ),
                remediation=Remediation(
                    summary="Bootstrap PostgreSQL and point the API at it.",
                    steps=(
                        "docker compose up db",
                        "Apply data_model/schema.sql, rls_policies.sql, retention.sql unchanged",
                        "Set DATABASE_URL, PII_DATABASE_URL, and AUDIT_DATABASE_URL",
                    ),
                    setup_route="/setup/integrations",
                    documentation="docs/ui/DEVELOPMENT.md",
                ),
            )
        # A URL is not a connection. Until a pool actually verifies schema, RLS,
        # and roles at startup, the honest state is DEGRADED, not AVAILABLE.
        return CapabilityStatus(
            capability=Capability.DATABASE_READ,
            state=CapabilityState.DEGRADED,
            reason=(
                "A database URL is configured but this build has not verified the schema "
                "checksum, required roles, and row-level security policies."
            ),
            required_adapter="PostgreSQL 15+ with PostGIS",
            configured_connection=_redact_dsn(s.database_url),
            available_in_runtime_modes=CONNECTED_MODES,
            operational_consequence=(
                "Canonical reads stay unavailable until startup readiness verifies RLS and roles."
            ),
            remediation=Remediation(
                summary="Complete the database readiness verification.",
                steps=(
                    "Verify data_model/schema.sql checksum",
                    "Verify rls_policies.sql is applied",
                    "Verify wos_app, wos_pii, wos_audit_writer roles exist",
                ),
                setup_route="/setup/diagnostics",
            ),
        )

    def _scoped_pool(
        self,
        capability: Capability,
        *,
        url: str | None,
        adapter: str,
        consequence: str,
        env_var: str,
        roles: tuple[str, ...],
    ) -> CapabilityStatus:
        if url:
            return CapabilityStatus(
                capability=capability,
                state=CapabilityState.DEGRADED,
                reason=f"{env_var} is set but the pool has not been verified at startup.",
                required_adapter=adapter,
                configured_connection=_redact_dsn(url),
                available_in_runtime_modes=CONNECTED_MODES,
                permitted_roles=roles,
                operational_consequence=consequence,
            )
        return CapabilityStatus(
            capability=capability,
            state=CapabilityState.NOT_CONFIGURED,
            reason=f"{env_var} is not set.",
            required_adapter=adapter,
            available_in_runtime_modes=CONNECTED_MODES,
            permitted_roles=roles,
            operational_consequence=consequence,
            remediation=Remediation(
                summary=f"Configure a separate least-privilege pool via {env_var}.",
                setup_route="/setup/integrations",
            ),
        )

    def _dependent(
        self,
        capability: Capability,
        parent: CapabilityStatus,
        *,
        reason_when_ok: str,
        consequence: str,
        roles: tuple[str, ...],
    ) -> CapabilityStatus:
        if parent.state.is_usable:
            return CapabilityStatus(
                capability=capability,
                state=parent.state,
                reason=reason_when_ok,
                required_adapter=parent.required_adapter,
                configured_connection=parent.configured_connection,
                available_in_runtime_modes=parent.available_in_runtime_modes,
                permitted_roles=roles,
                depends_on=(parent.capability.value,),
                operational_consequence=consequence,
            )
        return CapabilityStatus(
            capability=capability,
            state=CapabilityState.NOT_CONFIGURED,
            reason=f"Depends on {parent.capability.value}, which is {parent.state.value}.",
            required_adapter=parent.required_adapter,
            available_in_runtime_modes=parent.available_in_runtime_modes,
            permitted_roles=roles,
            depends_on=(parent.capability.value,),
            operational_consequence=consequence,
            remediation=parent.remediation,
        )

    def _workflow(self, s: Settings) -> CapabilityStatus:
        if not s.workflow_endpoint:
            return CapabilityStatus(
                capability=Capability.WORKFLOW_START,
                state=CapabilityState.NOT_CONFIGURED,
                reason=(
                    "No durable workflow runtime is connected. The repository specifies "
                    "workflow semantics; it does not implement an executor."
                ),
                required_adapter="WorkflowPort (durable executor)",
                available_in_runtime_modes=CONNECTED_MODES,
                operational_consequence=(
                    "Production source runs, stage advancement, outreach dispatch, and every "
                    "other externally consequential operation are unavailable."
                ),
                remediation=Remediation(
                    summary="Deploy a durable workflow runtime and implement the adapter against it.",
                    steps=(
                        "Deploy the runtime described in orchestration/architecture.md",
                        "Set WORKFLOW_ENDPOINT and WORKFLOW_NAMESPACE",
                        "Implement WorkflowPort by mapping requests, signals, and events",
                    ),
                    documentation="docs/ui/ARCHITECTURE.md",
                ),
            )
        return CapabilityStatus(
            capability=Capability.WORKFLOW_START,
            state=CapabilityState.DEGRADED,
            reason="A workflow endpoint is configured but the adapter has not been verified.",
            required_adapter="WorkflowPort",
            configured_connection=s.workflow_endpoint,
            available_in_runtime_modes=CONNECTED_MODES,
            operational_consequence="Durable operations remain unavailable until the adapter verifies.",
        )

    def _apify(self, s: Settings, workflow: CapabilityStatus) -> list[CapabilityStatus]:
        token = get_secret_store(s).status(APIFY_TOKEN)
        configured = token.state is SecretState.CONFIGURED

        if s.is_demo:
            discovery = CapabilityStatus(
                capability=Capability.APIFY_DISCOVERY,
                state=CapabilityState.NOT_CONFIGURED,
                reason="Demo mode makes no external network calls.",
                required_adapter="ApifyPort",
                available_in_runtime_modes=CONNECTED_MODES,
                operational_consequence="Actor identity and pricing cannot be looked up.",
            )
        elif configured:
            discovery = CapabilityStatus(
                capability=Capability.APIFY_DISCOVERY,
                state=CapabilityState.AVAILABLE,
                reason="An Apify token is present and discovery reads are permitted.",
                required_adapter="ApifyPort (integrations/apify/client.py)",
                configured_connection="apify.token",
                available_in_runtime_modes=CONNECTED_MODES,
                permitted_roles=("SOURCE_OWNER", "DATA_ENGINEER"),
                last_tested_at=token.last_validated_at,
                operational_consequence="Actor identity, build, and input schema can be inspected.",
            )
        else:
            discovery = CapabilityStatus(
                capability=Capability.APIFY_DISCOVERY,
                state=CapabilityState.NOT_CONFIGURED,
                reason=token.note or "No Apify token is configured.",
                required_adapter="ApifyPort (integrations/apify/client.py)",
                available_in_runtime_modes=CONNECTED_MODES,
                operational_consequence="Actor identity and schema cannot be resolved.",
                remediation=Remediation(
                    summary="Provide an Apify token to the deployment.",
                    steps=(f"Set {APIFY_TOKEN.env_var}", "Restart the API", "Run the connection test"),
                    setup_route="/setup/integrations",
                ),
            )

        sample = CapabilityStatus(
            capability=Capability.APIFY_BOUNDED_SAMPLE,
            state=CapabilityState.NOT_CONFIGURED
            if not discovery.state.is_usable
            else CapabilityState.BLOCKED_BY_POLICY,
            reason=(
                "Discovery is unavailable, so a bounded sample cannot run."
                if not discovery.state.is_usable
                else (
                    "Every registered source is disabled and every Actor is unpromoted. A bounded "
                    "sample requires an approved source, an approved Actor, and an approved purpose."
                )
            ),
            required_adapter="ApifyPort",
            available_in_runtime_modes=CONNECTED_MODES,
            permitted_roles=("SOURCE_OWNER",),
            depends_on=(Capability.APIFY_DISCOVERY.value,),
            reason_codes=() if not discovery.state.is_usable else ("SOURCE_RIGHTS.SOURCE_DISABLED",),
            operational_consequence="No sample data can be pulled for contract testing.",
            remediation=Remediation(
                summary="Complete the source promotion checklist for at least one source.",
                steps=(
                    "Resolve Actor identity, owner, and build",
                    "Record the input and output schema snapshot",
                    "Complete the terms and source-rights review",
                    "Record a source owner approval and a review date",
                ),
                setup_route="/sources",
            ),
        )

        production = CapabilityStatus(
            capability=Capability.APIFY_PRODUCTION_RUN,
            state=CapabilityState.NOT_CONFIGURED,
            reason=(
                "A production source run requires a durable workflow runtime for idempotency "
                "and unknown-outcome reconciliation. None is connected."
            ),
            required_adapter="WorkflowPort + ApifyPort",
            available_in_runtime_modes=CONNECTED_MODES,
            permitted_roles=("SOURCE_OWNER", "ACQUISITIONS_LEAD"),
            depends_on=(Capability.WORKFLOW_START.value, Capability.APIFY_DISCOVERY.value),
            operational_consequence=(
                "Recurring production ingestion is unavailable. Source governance, run history, "
                "and quarantine review remain readable."
            ),
            remediation=workflow.remediation,
        )
        return [discovery, sample, production]

    def _model(self, s: Settings) -> CapabilityStatus:
        if s.is_demo:
            return CapabilityStatus(
                capability=Capability.MODEL_CALL,
                state=CapabilityState.NOT_CONFIGURED,
                reason="Demo mode calls no model provider.",
                required_adapter="ModelGatewayPort",
                available_in_runtime_modes=CONNECTED_MODES,
                operational_consequence="Cognitive stages report MODEL_NOT_CONFIGURED.",
            )
        if s.model_gateway_url:
            return CapabilityStatus(
                capability=Capability.MODEL_CALL,
                state=CapabilityState.DEGRADED,
                reason=(
                    "A model gateway URL is configured. Connection success is not production "
                    "approval: a model profile additionally requires regression evidence."
                ),
                required_adapter="ModelGatewayPort",
                configured_connection=s.model_gateway_url,
                available_in_runtime_modes=CONNECTED_MODES,
                operational_consequence=(
                    "Cognitive stages remain disabled until a profile is evaluated and enabled."
                ),
                remediation=Remediation(
                    summary="Evaluate a model profile before enabling it for a stage.",
                    steps=("Run the structured-output probe", "Record regression evidence"),
                    setup_route="/system/integrations",
                    documentation="shared/runbooks/model_regression.md",
                ),
            )
        return CapabilityStatus(
            capability=Capability.MODEL_CALL,
            state=CapabilityState.NOT_CONFIGURED,
            reason="No model gateway or provider adapter is configured.",
            required_adapter="ModelGatewayPort",
            available_in_runtime_modes=CONNECTED_MODES,
            operational_consequence=(
                "Deterministic calculations, gates, and validation are unaffected. Stages that "
                "require a model report MODEL_NOT_CONFIGURED rather than failing the application."
            ),
            remediation=Remediation(
                summary="Connect a model gateway or a provider adapter.",
                steps=(
                    "Choose external gateway, OpenAI, Anthropic, or a reviewed OpenAI-compatible endpoint",
                    "Provide the credential to the deployment",
                    "Configure and evaluate a model profile",
                ),
                setup_route="/system/integrations",
            ),
        )

    # --- Enforcement --------------------------------------------------------

    def require(self, capability: Capability) -> CapabilityStatus:
        """Assert a capability before doing work that depends on it.

        Raises rather than returning a fabricated empty result, so a route can
        never accidentally render "no records" when the truth is "not connected".
        """
        status = self.snapshot().get(capability)
        if status.state.is_usable:
            return status
        if status.state is CapabilityState.UNSUPPORTED:
            raise UnsupportedProblem(
                status.reason,
                reason_codes=list(status.reason_codes),
                required_capability=capability.value,
                capability_state=status.state.value,
            )
        raise CapabilityUnavailableProblem(
            status.reason,
            reason_codes=list(status.reason_codes),
            resolution=_as_resolution(status),
            required_capability=capability.value,
            capability_state=status.state.value,
        )


def _as_resolution(status: CapabilityStatus):
    from ..shared.envelope import Resolution  # noqa: PLC0415

    if not status.remediation:
        return []
    return [
        Resolution(
            kind="INSTALLATION",
            required_evidence=list(status.remediation.steps),
            runbook=status.remediation.documentation,
            detail=status.remediation.summary,
        )
    ]


def _redact_dsn(dsn: str | None) -> str | None:
    """Show host and database, never credentials."""
    if not dsn:
        return None
    import re  # noqa: PLC0415

    return re.sub(r"//[^@/]*@", "//[redacted]@", dsn)


_service: CapabilityService | None = None


def get_capability_service(settings: Settings | None = None) -> CapabilityService:
    global _service
    if _service is None or settings is not None:
        _service = CapabilityService(settings)
    return _service


def reset_capability_service() -> None:
    """Test-only."""
    global _service
    _service = None


def runtime_mode_name(settings: Settings | None = None) -> str:
    return (settings or get_settings()).runtime_mode.value


__all__ = [
    "ALL_MODES",
    "CONNECTED_MODES",
    "Capability",
    "CapabilityService",
    "CapabilitySnapshot",
    "CapabilityState",
    "RuntimeMode",
    "get_capability_service",
    "reset_capability_service",
    "runtime_mode_name",
]
