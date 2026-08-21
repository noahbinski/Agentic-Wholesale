"""Market readiness read model.

A read model is a query composition, not a cached truth and not a second opinion.
The verdict here is entirely the engine's: ``market_gate.check_market()`` decides
whether the market is usable, and this module arranges its reason codes into the
checklist groups the console renders.

The checklist deliberately reports *unresolved* as blocked. A null in a canonical
file is not "no restriction" - it is a question nobody has answered, and treating
it as permission is the specific failure the operating system is built to avoid.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..config_studio.catalog import read_state
from ..engine_adapter.adapter import get_engine_adapter
from ..registries.reason_codes import load_registry as load_reason_codes
from ..shared.envelope import utc_now_iso

TARGET_MARKET_KEY = "market.target_market"


@dataclass
class ChecklistItem:
    item_id: str
    group: str
    label: str
    state: str
    """SATISFIED | UNRESOLVED | BLOCKED | NOT_APPLICABLE"""
    owner_role: str
    detail: str
    evidence_path: str | None = None
    evidence_pointer: str | None = None
    reason_codes: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "item_id": self.item_id,
            "group": self.group,
            "label": self.label,
            "state": self.state,
            "owner_role": self.owner_role,
            "detail": self.detail,
            "evidence_path": self.evidence_path,
            "evidence_pointer": self.evidence_pointer,
            "reason_codes": list(self.reason_codes),
        }


GROUPS = (
    "Configuration",
    "Legal and compliance",
    "Credentials",
    "Title and closing",
    "Buyers",
    "Sources",
    "Templates and disclosures",
    "Tests",
)


def _present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict)):
        return bool(value)
    return True


def _state(satisfied: bool, *, unresolved: bool = False) -> str:
    if satisfied:
        return "SATISFIED"
    return "UNRESOLVED" if unresolved else "BLOCKED"


def build_readiness() -> dict[str, Any]:
    adapter = get_engine_adapter()
    state = read_state(TARGET_MARKET_KEY)
    market = state.content or {}

    gate = adapter.check_market()
    registry = load_reason_codes()

    scope = market.get("market") or {}
    posture = market.get("operator_posture") or {}
    strategy = market.get("strategy") or {}
    underwriting = market.get("underwriting") or {}
    legal = market.get("legal_and_closing") or {}
    liquidity = market.get("buyer_liquidity") or {}
    sources_cfg = market.get("sources") or {}
    outreach = market.get("outreach") or {}
    operations = market.get("operations") or {}
    pilot = market.get("pilot") or {}

    items: list[ChecklistItem] = []

    def add(
        item_id: str,
        group: str,
        label: str,
        satisfied: bool,
        owner_role: str,
        detail: str,
        pointer: str | None = None,
        *,
        unresolved: bool = False,
        codes: tuple[str, ...] = (),
    ) -> None:
        items.append(
            ChecklistItem(
                item_id=item_id,
                group=group,
                label=label,
                state=_state(satisfied, unresolved=unresolved),
                owner_role=owner_role,
                detail=detail,
                evidence_path=state.entry.canonical_path,
                evidence_pointer=pointer,
                reason_codes=codes,
            )
        )

    # --- Configuration ------------------------------------------------------
    add(
        "market.status",
        "Configuration",
        "Market status is APPROVED",
        market.get("status") == "APPROVED",
        "PRINCIPAL_OPERATOR",
        f"Current status is {market.get('status') or 'unset'}.",
        "/status",
        codes=("LICENSE_REGISTRATION.MARKET_NOT_ACTIVATED",)
        if market.get("status") != "APPROVED"
        else (),
    )
    add(
        "market.geography",
        "Configuration",
        "Approved footprint names a state and at least one county, city, or ZIP",
        bool((scope.get("state_code") or "").strip())
        and any(_present(scope.get(k)) for k in ("counties", "cities", "zip_codes")),
        "PRINCIPAL_OPERATOR",
        "A footprint that names nothing includes nothing.",
        "/market",
        codes=("SOURCE_RIGHTS.GEOGRAPHY_OUT_OF_SCOPE",),
    )
    add(
        "market.asset_scope",
        "Configuration",
        "Asset scope names allowed property types",
        _present((market.get("asset_scope") or {}).get("allowed_property_types")),
        "ACQUISITIONS_LEAD",
        "An empty allow-list excludes every property type.",
        "/asset_scope/allowed_property_types",
        codes=("DATA_QUALITY.PROPERTY_TYPE_EXCLUDED",),
    )
    add(
        "market.research",
        "Configuration",
        "Market research has a recorded as-of date",
        _present(market.get("research_as_of")),
        "PRINCIPAL_OPERATOR",
        "Source-terms freshness is measured from this date.",
        "/research_as_of",
        unresolved=not _present(market.get("research_as_of")),
    )

    # --- Legal and compliance ----------------------------------------------
    unresolved_questions = legal.get("unresolved_questions") or []
    add(
        "legal.unresolved",
        "Legal and compliance",
        "No unresolved legal questions",
        not unresolved_questions,
        "LEGAL_COMPLIANCE_OWNER",
        (
            f"{len(unresolved_questions)} open: {', '.join(map(str, unresolved_questions[:3]))}"
            if unresolved_questions
            else "All recorded legal questions are resolved."
        ),
        "/legal_and_closing/unresolved_questions",
        codes=("LICENSE_REGISTRATION.COUNSEL_CERTIFICATION_MISSING",) if unresolved_questions else (),
    )
    add(
        "legal.counsel",
        "Legal and compliance",
        "Counsel certification recorded",
        not legal.get("counsel_required_before_activation")
        or _present(legal.get("counsel_certification_id")),
        "EXTERNAL_COUNSEL",
        "Counsel certification is required before activation and is absent.",
        "/legal_and_closing/counsel_certification_id",
        codes=("LICENSE_REGISTRATION.COUNSEL_CERTIFICATION_MISSING",),
    )
    add(
        "legal.disclosures",
        "Legal and compliance",
        "Required disclosures enumerated",
        _present(legal.get("required_disclosures")),
        "LEGAL_COMPLIANCE_OWNER",
        "Applicability must be determined by counsel, not assumed inapplicable.",
        "/legal_and_closing/required_disclosures",
        unresolved=not _present(legal.get("required_disclosures")),
        codes=("DISCLOSURE.APPLICABILITY_UNRESOLVED",),
    )
    add(
        "legal.cancellation",
        "Legal and compliance",
        "Seller cancellation or rescission rules recorded",
        _present(legal.get("seller_cancellation_or_rescission_rules")),
        "EXTERNAL_COUNSEL",
        "Statutory cancellation windows govern contract timing.",
        "/legal_and_closing/seller_cancellation_or_rescission_rules",
        unresolved=True,
    )

    # --- Credentials --------------------------------------------------------
    registration_required = posture.get("wholesaler_registration_required")
    add(
        "credentials.registration_requirement",
        "Credentials",
        "Registration requirement determined",
        registration_required is not None,
        "LEGAL_COMPLIANCE_OWNER",
        "Unresolved is a block. Absence of an answer is not an answer.",
        "/operator_posture/wholesaler_registration_required",
        unresolved=registration_required is None,
        codes=("LICENSE_REGISTRATION.POLICY_PACK_MISSING",),
    )
    add(
        "credentials.registration_status",
        "Credentials",
        "Registration active where required",
        registration_required is not True or posture.get("wholesaler_registration_status") == "ACTIVE",
        "PRINCIPAL_OPERATOR",
        f"Status is {posture.get('wholesaler_registration_status') or 'unset'}.",
        "/operator_posture/wholesaler_registration_status",
        codes=("LICENSE_REGISTRATION.CREDENTIAL_MISSING",),
    )

    # --- Title and closing --------------------------------------------------
    primary_exit = strategy.get("primary_exit")
    add(
        "title.partner",
        "Title and closing",
        "Title or closing partner recorded",
        not legal.get("title_or_closing_partner_required") or _present(legal.get("title_partner_id")),
        "PRINCIPAL_OPERATOR",
        "A partner is required before activation and none is recorded.",
        "/legal_and_closing/title_partner_id",
        codes=("LICENSE_REGISTRATION.NO_TITLE_PARTNER",),
    )
    add(
        "title.exit_support",
        "Title and closing",
        f"Closing partner confirms the primary exit ({primary_exit or 'unset'})",
        (primary_exit == "ASSIGNMENT" and legal.get("assignment_supported") is True)
        or (primary_exit == "DOUBLE_CLOSE" and legal.get("double_close_supported") is True),
        "EXTERNAL_TITLE_PARTNER",
        "A market cannot run on an exit its closing partner has not confirmed in writing.",
        "/legal_and_closing/assignment_supported",
        codes=("LICENSE_REGISTRATION.NO_TITLE_PARTNER",),
    )
    add(
        "title.cost_book",
        "Title and closing",
        "Transaction cost book confirmed by a title partner",
        _cost_book_confirmed(),
        "FINANCE_OWNER",
        "Binding offers stay blocked until a title partner confirms the cost book.",
        None,
        codes=("ECONOMICS.COSTS_NOT_CONFIRMED_BY_TITLE_PARTNER",),
    )

    # --- Buyers -------------------------------------------------------------
    required_buyers = liquidity.get("verified_buyers_required_before_activation")
    add(
        "buyers.threshold",
        "Buyers",
        "Verified buyer threshold defined",
        required_buyers is not None,
        "DISPOSITION_LEAD",
        "No threshold means no depth requirement, which is not a passing state.",
        "/buyer_liquidity/verified_buyers_required_before_activation",
        unresolved=required_buyers is None,
        codes=("BUYER_LIQUIDITY.BELOW_SOURCING_THRESHOLD",),
    )
    add(
        "buyers.verified_count",
        "Buyers",
        "Verified buyers meet the threshold",
        False,
        "DISPOSITION_LEAD",
        (
            "Buyer records live in canonical operational state, which is not connected. "
            "Depth cannot be evidenced from configuration alone."
        ),
        None,
        unresolved=True,
        codes=("BUYER_LIQUIDITY.DRY_CELL",),
    )
    add(
        "buyers.pof_policy",
        "Buyers",
        "Proof-of-funds maximum age defined",
        liquidity.get("proof_of_funds_max_age_days") is not None,
        "DISPOSITION_LEAD",
        "Undated funding evidence is not current funding evidence.",
        "/buyer_liquidity/proof_of_funds_max_age_days",
        unresolved=liquidity.get("proof_of_funds_max_age_days") is None,
        codes=("BUYER_LIQUIDITY.PROOF_OF_FUNDS_STALE",),
    )

    # --- Sources ------------------------------------------------------------
    source_state = read_state("sources.registry")
    sources = (source_state.content or {}).get("sources") or []
    enabled = [s for s in sources if s.get("enabled")]
    add(
        "sources.enabled",
        "Sources",
        "At least one source is approved and enabled",
        bool(enabled),
        "SOURCE_OWNER",
        f"{len(enabled)} of {len(sources)} registered sources are enabled.",
        None,
        codes=("SOURCE_RIGHTS.SOURCE_DISABLED",),
    )
    add(
        "sources.terms_review",
        "Sources",
        "Every enabled source has a current terms review",
        all(
            not adapter.check_review_date(s.get("review_by"))["blocked"] for s in enabled
        )
        if enabled
        else False,
        "SOURCE_OWNER",
        "A blank or past review date blocks the source.",
        None,
        codes=("SOURCE_RIGHTS.TERMS_REVIEW_EXPIRED",),
    )
    unresolved_actors = [
        a
        for a in (sources_cfg.get("actors") or [])
        if a.get("canonical_name") == "UNRESOLVED"
    ]
    add(
        "sources.unresolved_actor",
        "Sources",
        "No unresolved Actor is enabled",
        not any(a.get("enabled") for a in unresolved_actors),
        "SOURCE_OWNER",
        (
            f"{len(unresolved_actors)} Actor(s) have unresolved identity and remain blocked."
            if unresolved_actors
            else "All referenced Actors have resolved identity."
        ),
        "/sources/actors",
        codes=("SOURCE_RIGHTS.ACTOR_UNRESOLVED",) if unresolved_actors else (),
    )

    # --- Templates and disclosures -----------------------------------------
    add(
        "templates.contract",
        "Templates and disclosures",
        "Contract template approved for this jurisdiction",
        operations.get("contract_template_status") == "APPROVED",
        "EXTERNAL_COUNSEL",
        f"Template status is {operations.get('contract_template_status') or 'unset'}.",
        "/operations/contract_template_status",
        codes=("DISCLOSURE.TEMPLATE_NOT_APPROVED",),
    )
    add(
        "templates.outreach",
        "Templates and disclosures",
        "Pilot outreach channels certified",
        _present(outreach.get("pilot_channels")),
        "LEGAL_COMPLIANCE_OWNER",
        "No channel is available until the market's channel policy is certified.",
        "/outreach/pilot_channels",
        unresolved=not _present(outreach.get("pilot_channels")),
        codes=("DNC_CONSENT.CHANNEL_BLOCKED_BY_POLICY",),
    )

    # --- Tests --------------------------------------------------------------
    doctor = adapter.doctor()
    add(
        "tests.doctor",
        "Tests",
        "Workspace configuration is internally consistent",
        doctor.ok,
        "DATA_ENGINEER",
        f"{doctor.error_count} error(s), {doctor.warning_count} warning(s) "
        f"across {doctor.schema_count} schemas.",
        None,
    )
    add(
        "tests.market_regime",
        "Tests",
        "Approved market regime selected",
        _present(underwriting.get("market_regime")),
        "ACQUISITIONS_LEAD",
        "Null blocks the offer rule rather than defaulting to the baseline.",
        "/underwriting/market_regime",
        unresolved=not _present(underwriting.get("market_regime")),
        codes=("ECONOMICS.MARKET_REGIME_UNSET",),
    )
    add(
        "tests.pilot_budget",
        "Tests",
        "Pilot budget ceilings set",
        pilot.get("maximum_total_pilot_cost") is not None,
        "PRINCIPAL_OPERATOR",
        "An uncapped pilot is an unbounded charge.",
        "/pilot/maximum_total_pilot_cost",
        unresolved=pilot.get("maximum_total_pilot_cost") is None,
        codes=("ECONOMICS.COST_CAP_REACHED",),
    )

    blockers = [i for i in items if i.state in {"BLOCKED", "UNRESOLVED"}]
    gate_codes = tuple(gate.get("reason_codes") or ())

    return {
        "market": {
            "market_id": scope.get("metro_name") or scope.get("state_code") or None,
            "state_code": scope.get("state_code") or None,
            "metro_name": scope.get("metro_name") or None,
            "status": market.get("status"),
            "configuration_version": state.version,
            "configuration_sha256": state.content_sha256,
            "canonical_path": state.entry.canonical_path,
            "timezone": scope.get("timezone") or None,
            "primary_exit": primary_exit,
            "acquisition_lane": strategy.get("acquisition_lane"),
        },
        "gate": {
            **gate,
            "reason_code_details": [
                registry.get(code).to_dict()
                for code in gate_codes
                if registry.get(code) is not None
            ],
            "unknown_reason_codes": registry.unknown(list(gate_codes)),
        },
        "checklist": {
            "groups": list(GROUPS),
            "items": [i.to_dict() for i in items],
            "satisfied_count": sum(1 for i in items if i.state == "SATISFIED"),
            "total_count": len(items),
            "blocker_count": len(blockers),
        },
        "activation": {
            "state": "NOT_REQUESTED",
            "capability": "WORKFLOW_START",
            "note": (
                "An activation request is created through the approval service and a durable "
                "workflow runtime, and requires two distinct approving identities. Neither this "
                "application nor any single user writes the market status directly."
            ),
            "required_approvals": [
                {"role": "PRINCIPAL_OPERATOR", "state": "NOT_REQUESTED"},
                {"role": "LEGAL_COMPLIANCE_OWNER", "state": "NOT_REQUESTED"},
            ],
        },
        "evaluated_at": utc_now_iso(),
    }


def _cost_book_confirmed() -> bool:
    """Read the cost-book confirmation flag through the engine's own cost model."""
    adapter = get_engine_adapter()
    doctor = adapter.doctor()
    return not any(
        f.get("check") == "cost_model_confirmation" for f in doctor.findings
    )
