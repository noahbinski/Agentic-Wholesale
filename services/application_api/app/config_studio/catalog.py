"""The configuration catalog - an allowlist, not a directory walk.

Recursively exposing every YAML file under ``_config/`` would make the editor's
reach an accident of the filesystem. Instead each file is registered with its
owner role, approval class, schema, and activation dependency. A newly added
configuration file is read-only until somebody classifies it here.

Nothing in this module contains a business default, a numeric constraint, an
enum, or a formula. Those live in the canonical schema or the canonical file, and
are read from there.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from ..engine_adapter.adapter import get_engine_adapter
from ..settings import get_settings
from ..shared.problems import NotFoundProblem


class ApprovalClass(StrEnum):
    """Which approval path a change to this file must take."""

    MARKET_ACTIVATION = "MARKET_ACTIVATION"
    """Change invalidates the market activation hash and forces reactivation."""
    POLICY_CHANGE = "POLICY_CHANGE"
    """Requires policy-change approval by a second identity."""
    SOURCE_GOVERNANCE = "SOURCE_GOVERNANCE"
    """Requires the source owner, plus separate risk acceptance."""
    SCORE_MODEL = "SCORE_MODEL"
    """Requires calibration evidence before it can take effect."""


class Sensitivity(StrEnum):
    OPERATIONAL = "OPERATIONAL"
    LEGAL = "LEGAL"
    ECONOMIC = "ECONOMIC"


@dataclass(frozen=True)
class ConfigEntry:
    config_key: str
    canonical_path: str
    title: str
    summary: str
    owner_role: str
    approval_class: ApprovalClass
    sensitivity: Sensitivity
    activation_dependency: bool
    """True when a change invalidates the market activation hash."""
    schema_path: str | None = None
    help_source_path: str | None = None
    studio_section: str | None = None
    """Which Strategy Studio section renders it; None means system-only."""
    editable: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "config_key": self.config_key,
            "canonical_path": self.canonical_path,
            "title": self.title,
            "summary": self.summary,
            "owner_role": self.owner_role,
            "approval_class": self.approval_class.value,
            "sensitivity": self.sensitivity.value,
            "activation_dependency": self.activation_dependency,
            "schema_path": self.schema_path,
            "help_source_path": self.help_source_path,
            "studio_section": self.studio_section,
            "editable": self.editable,
        }


# The registry. Order is the order the Studio lists them in.
CATALOG: tuple[ConfigEntry, ...] = (
    ConfigEntry(
        config_key="market.target_market",
        canonical_path="_config/market/target_market.yaml",
        title="Target market",
        summary="Geography, asset scope, strategy, underwriting regime, sources, legal posture, and pilot.",
        owner_role="PRINCIPAL_OPERATOR",
        approval_class=ApprovalClass.MARKET_ACTIVATION,
        sensitivity=Sensitivity.LEGAL,
        activation_dependency=True,
        schema_path="_config/market/target_market.schema.json",
        help_source_path="_config/market/README.md",
        studio_section="market",
    ),
    ConfigEntry(
        config_key="market.selection_criteria",
        canonical_path="_config/market/selection_criteria.yaml",
        title="Market selection criteria",
        summary="The criteria a candidate market must satisfy before it can be proposed.",
        owner_role="PRINCIPAL_OPERATOR",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.OPERATIONAL,
        activation_dependency=False,
        help_source_path="_config/market/README.md",
        studio_section="market",
    ),
    ConfigEntry(
        config_key="sources.registry",
        canonical_path="_config/data_sources/registry.yaml",
        title="Data source registry",
        summary="Per-source purpose, rights, fields, retention, fallback, and approval record.",
        owner_role="SOURCE_OWNER",
        approval_class=ApprovalClass.SOURCE_GOVERNANCE,
        sensitivity=Sensitivity.LEGAL,
        activation_dependency=True,
        help_source_path="_config/README.md",
        studio_section="sources",
    ),
    ConfigEntry(
        config_key="apify.actors",
        canonical_path="_config/apify/actors.yaml",
        title="Actor registry",
        summary="Actor identity, promotion status, risk tier, adapter, and fallback.",
        owner_role="SOURCE_OWNER",
        approval_class=ApprovalClass.SOURCE_GOVERNANCE,
        sensitivity=Sensitivity.LEGAL,
        activation_dependency=True,
        help_source_path="_config/apify/README.md",
        studio_section="sources",
    ),
    ConfigEntry(
        config_key="apify.runtime_policy",
        canonical_path="_config/apify/runtime_policy.yaml",
        title="Apify runtime policy",
        summary="Run, daily, monthly, item, time, and charge ceilings.",
        owner_role="SOURCE_OWNER",
        approval_class=ApprovalClass.SOURCE_GOVERNANCE,
        sensitivity=Sensitivity.ECONOMIC,
        activation_dependency=False,
        help_source_path="_config/apify/README.md",
        studio_section="sources",
    ),
    ConfigEntry(
        config_key="apify.source_risk_profiles",
        canonical_path="_config/apify/source_risk_profiles.yaml",
        title="Source risk profiles",
        summary="Risk tiers and what each tier permits.",
        owner_role="SOURCE_OWNER",
        approval_class=ApprovalClass.SOURCE_GOVERNANCE,
        sensitivity=Sensitivity.LEGAL,
        activation_dependency=False,
        help_source_path="_config/apify/README.md",
        studio_section="sources",
    ),
    ConfigEntry(
        config_key="underwriting.comp_policy",
        canonical_path="_config/underwriting/comp_policy.yaml",
        title="Comp policy",
        summary="Strict bands, tolerances, adjustment ceilings, corroboration, and base method.",
        owner_role="ACQUISITIONS_LEAD",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.ECONOMIC,
        activation_dependency=False,
        help_source_path="_config/underwriting/comp_policy.md",
        studio_section="underwriting",
    ),
    ConfigEntry(
        config_key="underwriting.repair_model",
        canonical_path="_config/underwriting/repair_model.yaml",
        title="Repair model",
        summary="Component catalogue, evidence ladder, multipliers, and contingency.",
        owner_role="ACQUISITIONS_LEAD",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.ECONOMIC,
        activation_dependency=False,
        help_source_path="_config/underwriting/repair_model.md",
        studio_section="underwriting",
    ),
    ConfigEntry(
        config_key="underwriting.offer_model",
        canonical_path="_config/underwriting/offer_model.yaml",
        title="Offer model",
        summary="Discount-factor regimes, the offer rule sequence, and pressure-test values.",
        owner_role="ACQUISITIONS_LEAD",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.ECONOMIC,
        activation_dependency=False,
        help_source_path="_config/underwriting/offer_model.md",
        studio_section="underwriting",
    ),
    ConfigEntry(
        config_key="underwriting.exit_models",
        canonical_path="_config/underwriting/exit_models.yaml",
        title="Exit models",
        summary="Enabled exits and the economics of each.",
        owner_role="ACQUISITIONS_LEAD",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.ECONOMIC,
        activation_dependency=False,
        help_source_path="_config/underwriting/exit_models.md",
        studio_section="underwriting",
    ),
    ConfigEntry(
        config_key="underwriting.transaction_costs",
        canonical_path="_config/underwriting/transaction_costs.yaml",
        title="Transaction costs",
        summary="The itemized cost book. Binding offers stay blocked until a title partner confirms it.",
        owner_role="FINANCE_OWNER",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.ECONOMIC,
        activation_dependency=False,
        help_source_path="_config/underwriting/README.md",
        studio_section="underwriting",
    ),
    ConfigEntry(
        config_key="scoring.deal_score_model",
        canonical_path="_config/scoring/deal_score_model.yaml",
        title="Deal score model",
        summary="Hard gates, feature weights, normalization, missing-feature behaviour, and bands.",
        owner_role="ACQUISITIONS_LEAD",
        approval_class=ApprovalClass.SCORE_MODEL,
        sensitivity=Sensitivity.ECONOMIC,
        activation_dependency=False,
        help_source_path="_config/scoring/README.md",
        studio_section="scoring",
    ),
    ConfigEntry(
        config_key="scoring.buyer_liquidity_model",
        canonical_path="_config/scoring/buyer_liquidity_model.yaml",
        title="Buyer liquidity model",
        summary="Cell dimensions, depth thresholds, freshness, and concentration limits.",
        owner_role="DISPOSITION_LEAD",
        approval_class=ApprovalClass.SCORE_MODEL,
        sensitivity=Sensitivity.ECONOMIC,
        activation_dependency=False,
        help_source_path="_config/scoring/README.md",
        studio_section="buyers",
    ),
    ConfigEntry(
        config_key="signals.taxonomy",
        canonical_path="_config/signals/signal_taxonomy.yaml",
        title="Signal taxonomy",
        summary="Permitted signals and their evidence requirements.",
        owner_role="ACQUISITIONS_LEAD",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.LEGAL,
        activation_dependency=False,
        help_source_path="_config/signals/prohibited_features.md",
        studio_section="scoring",
    ),
    ConfigEntry(
        config_key="buyers.buy_box_spec",
        canonical_path="_config/buyers/buy_box_spec.yaml",
        title="Buy box specification",
        summary="The structured shape a buyer buy box must take.",
        owner_role="DISPOSITION_LEAD",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.OPERATIONAL,
        activation_dependency=False,
        help_source_path="_config/buyers/qualification.md",
        studio_section="buyers",
    ),
    ConfigEntry(
        config_key="buyers.performance_scoring",
        canonical_path="_config/buyers/performance_scoring.yaml",
        title="Buyer performance scoring",
        summary="Performance events, denominators, and thresholds.",
        owner_role="DISPOSITION_LEAD",
        approval_class=ApprovalClass.SCORE_MODEL,
        sensitivity=Sensitivity.OPERATIONAL,
        activation_dependency=False,
        help_source_path="_config/buyers/README.md",
        studio_section="buyers",
    ),
    ConfigEntry(
        config_key="contracts.deal_terms",
        canonical_path="_config/contracts/deal_terms.yaml",
        title="Deal terms",
        summary="Inspection, earnest money, deposit, proof of funds, and assignment posture.",
        owner_role="PRINCIPAL_OPERATOR",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.LEGAL,
        activation_dependency=False,
        help_source_path="_config/contracts/README.md",
        studio_section="contracts",
    ),
    ConfigEntry(
        config_key="contracts.disclosure_matrix",
        canonical_path="_config/contracts/disclosure_matrix.yaml",
        title="Disclosure matrix",
        summary="Which disclosures apply, when, and their delivery anchors.",
        owner_role="LEGAL_COMPLIANCE_OWNER",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.LEGAL,
        activation_dependency=True,
        help_source_path="_config/contracts/README.md",
        studio_section="contracts",
        editable=False,
    ),
    ConfigEntry(
        config_key="contracts.field_map",
        canonical_path="_config/contracts/field_map.yaml",
        title="Contract field map",
        summary="Which canonical value fills which template field.",
        owner_role="LEGAL_COMPLIANCE_OWNER",
        approval_class=ApprovalClass.POLICY_CHANGE,
        sensitivity=Sensitivity.LEGAL,
        activation_dependency=False,
        help_source_path="_config/contracts/clause_protection_policy.md",
        studio_section="contracts",
        editable=False,
    ),
)

_BY_KEY = {entry.config_key: entry for entry in CATALOG}


def entries() -> tuple[ConfigEntry, ...]:
    return CATALOG


def get_entry(config_key: str) -> ConfigEntry:
    entry = _BY_KEY.get(config_key)
    if entry is None:
        raise NotFoundProblem(
            f"{config_key!r} is not a registered configuration key. Registration is an "
            "allowlist: an unregistered file is read-only until it is classified."
        )
    return entry


@dataclass(frozen=True)
class ConfigFileState:
    entry: ConfigEntry
    exists: bool
    version: str | None
    status: str | None
    content_sha256: str | None
    content: dict[str, Any] | None
    parse_error: str | None = None

    def to_dict(self, *, include_content: bool = True) -> dict[str, Any]:
        payload = {
            **self.entry.to_dict(),
            "exists": self.exists,
            "version": self.version,
            "status": self.status,
            "content_sha256": self.content_sha256,
            "parse_error": self.parse_error,
        }
        if include_content:
            payload["content"] = self.content
        return payload


def read_state(config_key: str, *, include_content: bool = True) -> ConfigFileState:
    """Read a registered file through the engine, so the app and a stage agree."""
    entry = get_entry(config_key)
    settings = get_settings()
    adapter = get_engine_adapter()
    path = settings.workspace_root / entry.canonical_path
    if not path.exists():
        return ConfigFileState(
            entry=entry,
            exists=False,
            version=None,
            status=None,
            content_sha256=None,
            content=None,
            parse_error=f"{entry.canonical_path} is absent from the workspace",
        )
    try:
        content = adapter.config_load(entry.canonical_path)
    except Exception as exc:  # noqa: BLE001 - surfaced, never swallowed
        return ConfigFileState(
            entry=entry,
            exists=True,
            version=None,
            status=None,
            content_sha256=None,
            content=None,
            parse_error=str(exc),
        )
    return ConfigFileState(
        entry=entry,
        exists=True,
        version=str(content.get("version")) if content.get("version") is not None else None,
        status=str(content.get("status")) if content.get("status") is not None else None,
        content_sha256=adapter.sha256_of(content),
        content=content if include_content else None,
    )
