"""Synthetic demo fixtures.

Every record here is fabricated and marked as such. Addresses use the reserved
``example`` naming, contact domains use ``.invalid`` (reserved by RFC 2606 and
guaranteed never to resolve), and every identifier carries a ``SYN-`` prefix.

The dataset is shaped to demonstrate the properties that matter rather than to
look impressive:

* two sources that disagree, with both assertions preserved;
* a hypothesis that must never render like a fact;
* a hard-gate failure that produces **no score at all**, not a zero;
* a blocked lead that stays visible with its reason code;
* an unknown value that receives no favourable default.

Loaded only when ``APP_RUNTIME_MODE=DEMO``. Nothing here is reachable in any
other mode.
"""
from __future__ import annotations

from typing import Any

from ..settings import get_settings
from ..shared.problems import PermissionProblem

WATERMARK = "SYNTHETIC DEMO DATA - NOT OPERATIONAL"
DEMO_MARKET = {
    "market_id": "SYN-MARKET-001",
    "state_code": "ZZ",
    "metro_name": "Example Metro (synthetic)",
    "status": "DRAFT",
}


def _guard() -> None:
    if not get_settings().is_demo:
        raise PermissionProblem(
            "synthetic fixtures are available only in demo mode; this deployment is not in demo mode"
        )


def _fact(value: Any, *, source: str, tier: str = "SOURCE_ASSERTED") -> dict[str, Any]:
    return {"value": value, "fact_kind": "FACT", "evidence_tier": tier, "source_ref": source}


def _estimate(low: Any, base: Any, high: Any, *, confidence: str, basis: str) -> dict[str, Any]:
    return {
        "fact_kind": "ESTIMATE",
        "low": low,
        "base": base,
        "high": high,
        "confidence": confidence,
        "basis": basis,
    }


def _hypothesis(value: Any, *, basis: str) -> dict[str, Any]:
    return {"value": value, "fact_kind": "HYPOTHESIS", "basis": basis, "usable_as_input": False}


def _unknown(reason: str) -> dict[str, Any]:
    return {"fact_kind": "UNKNOWN", "value": None, "reason": reason}


_LEADS: list[dict[str, Any]] = [
    {
        "property_id": "SYN-PROP-0001",
        "address": "101 Example Way, Example City, ZZ 00001",
        "deal_id": "SYN-DEAL-0001",
        "deal_status": "UNDERWRITTEN_PRELIM",
        "stage": "05_preliminary_underwriting",
        "property_type": "SINGLE_FAMILY",
        "sources": [
            {
                "source_id": "SYN-SOURCE-A",
                "label": "Portal A",
                "observed_at": "2026-08-18T14:02:00Z",
                "listing_status": "ACTIVE",
                "price": "289000.00",
                "currency": "USD",
                "url_ref": "syn://portal-a/0001",
            },
            {
                "source_id": "SYN-SOURCE-B",
                "label": "Portal B",
                "observed_at": "2026-08-19T09:41:00Z",
                "listing_status": "PENDING",
                "price": "284900.00",
                "currency": "USD",
                "url_ref": "syn://portal-b/0001",
            },
        ],
        # Both assertions are preserved. Nothing here picks a convenient winner.
        "conflict": {
            "present": True,
            "fields": ["listing_status", "price"],
            "reason_code": "DATA_QUALITY.SOURCE_CONFLICT_UNRESOLVED",
            "detail": "Portal A reports ACTIVE at 289,000; Portal B reports PENDING at 284,900.",
        },
        "signals": {
            "facts": [
                _fact("Listed 96 days", source="SYN-SOURCE-A"),
                _fact("Two prior price reductions", source="SYN-SOURCE-A"),
            ],
            "hypotheses": [
                _hypothesis(
                    "Seller may be motivated by carrying cost",
                    basis="Days on market and reduction pattern only. Not evidence of motivation.",
                )
            ],
        },
        "arv": _estimate(
            "305000.00", "318000.00", "331000.00", confidence="MEDIUM", basis="6 comps, 4 strict-band"
        ),
        "repairs": _estimate("38000.00", "47500.00", "61000.00", confidence="LOW", basis="SCREENING_BAND"),
        "offer": {
            "state": "PRELIMINARY_ONLY",
            "reason_code": "REHAB.SCREENING_BAND_NOT_VALID_FOR_OFFER",
            "detail": "A screening band cannot support a binding offer. A scoped estimate is required.",
        },
        "buyer_liquidity": {"cell": "SYN-CELL-A2", "level": "THIN", "verified_buyers": 2},
        "contact_eligibility": {"state": "NOT_EVALUATED", "expires_at": None},
        "gates": {"passed": False, "reason_codes": ["REHAB.SCREENING_BAND_NOT_VALID_FOR_OFFER"]},
        "score": None,
        "score_absent_reason": "A hard gate did not pass, so no score is computed. Absent is not zero.",
        "estimated_human_minutes": 25,
    },
    {
        "property_id": "SYN-PROP-0002",
        "address": "202 Example Lane, Example City, ZZ 00001",
        "deal_id": "SYN-DEAL-0002",
        "deal_status": "SCREENED",
        "stage": "04_signal_extraction",
        "property_type": "SINGLE_FAMILY",
        "sources": [
            {
                "source_id": "SYN-SOURCE-A",
                "label": "Portal A",
                "observed_at": "2026-08-19T11:15:00Z",
                "listing_status": "ACTIVE",
                "price": "175000.00",
                "currency": "USD",
                "url_ref": "syn://portal-a/0002",
            }
        ],
        "conflict": {"present": False, "fields": [], "reason_code": None, "detail": None},
        "signals": {
            "facts": [_fact("Vacant per listing remarks", source="SYN-SOURCE-A", tier="UNVERIFIED_TEXT")],
            "hypotheses": [],
        },
        "arv": _unknown("Comp set below the minimum count for this stage."),
        "repairs": _unknown("No condition profile recorded."),
        "offer": {
            "state": "BLOCKED",
            "reason_code": "COMPS.INSUFFICIENT_COUNT",
            "detail": "Below the stage minimum comp count. An unknown ARV is not an optimistic one.",
        },
        "buyer_liquidity": {"cell": "SYN-CELL-B1", "level": "DRY", "verified_buyers": 0},
        "contact_eligibility": {"state": "NOT_EVALUATED", "expires_at": None},
        "gates": {
            "passed": False,
            "reason_codes": ["COMPS.INSUFFICIENT_COUNT", "BUYER_LIQUIDITY.DRY_CELL"],
        },
        "score": None,
        "score_absent_reason": "Two hard gates did not pass, so no score is computed.",
        "estimated_human_minutes": 40,
    },
    {
        "property_id": "SYN-PROP-0003",
        "address": "303 Example Court, Example City, ZZ 00002",
        "deal_id": "SYN-DEAL-0003",
        "deal_status": "BLOCKED",
        "stage": "02_normalize_and_resolve",
        "property_type": "UNKNOWN",
        "sources": [
            {
                "source_id": "SYN-SOURCE-B",
                "label": "Portal B",
                "observed_at": "2026-08-12T08:00:00Z",
                "listing_status": "ACTIVE",
                "price": None,
                "currency": "USD",
                "url_ref": "syn://portal-b/0003",
            }
        ],
        "conflict": {"present": False, "fields": [], "reason_code": None, "detail": None},
        "signals": {"facts": [], "hypotheses": []},
        "arv": _unknown("Property identity is unresolved."),
        "repairs": _unknown("Property identity is unresolved."),
        "offer": {
            "state": "BLOCKED",
            "reason_code": "IDENTITY_AUTHORITY.PROPERTY_IDENTITY_UNRESOLVED",
            "detail": "Canonical property identity is below the confidence threshold.",
        },
        "buyer_liquidity": {"cell": None, "level": "UNKNOWN", "verified_buyers": None},
        "contact_eligibility": {"state": "BLOCKED", "expires_at": None},
        "gates": {
            "passed": False,
            "reason_codes": [
                "IDENTITY_AUTHORITY.PROPERTY_IDENTITY_UNRESOLVED",
                "DATA_QUALITY.PROPERTY_TYPE_EXCLUDED",
            ],
        },
        "score": None,
        "score_absent_reason": "Identity is unresolved, so nothing downstream can be computed.",
        "estimated_human_minutes": 15,
        # Stays in the list rather than disappearing. An operator who cannot see
        # why something was filtered cannot correct a filter that is wrong.
        "visible_while_blocked": True,
    },
    {
        "property_id": "SYN-PROP-0004",
        "address": "404 Example Terrace, Example City, ZZ 00002",
        "deal_id": "SYN-DEAL-0004",
        "deal_status": "DO_NOT_CONTACT",
        "stage": "07_contact_eligibility_compliance",
        "property_type": "SINGLE_FAMILY",
        "sources": [
            {
                "source_id": "SYN-SOURCE-A",
                "label": "Portal A",
                "observed_at": "2026-08-01T10:30:00Z",
                "listing_status": "ACTIVE",
                "price": "242000.00",
                "currency": "USD",
                "url_ref": "syn://portal-a/0004",
            }
        ],
        "conflict": {"present": False, "fields": [], "reason_code": None, "detail": None},
        "signals": {"facts": [_fact("Listed 21 days", source="SYN-SOURCE-A")], "hypotheses": []},
        "arv": _estimate("268000.00", "277000.00", "286000.00", confidence="MEDIUM", basis="5 comps"),
        "repairs": _estimate(
            "21000.00", "26000.00", "34000.00", confidence="MEDIUM", basis="COMPONENT_SCOPE"
        ),
        "offer": {
            "state": "BLOCKED",
            "reason_code": "DNC_CONSENT.PRIOR_OPT_OUT",
            "detail": "The entity opted out. DO_NOT_CONTACT is absorbing.",
        },
        "buyer_liquidity": {"cell": "SYN-CELL-A2", "level": "ADEQUATE", "verified_buyers": 6},
        "contact_eligibility": {
            "state": "DO_NOT_CONTACT",
            "expires_at": None,
            "absorbing": True,
            "detail": "Exits only on verified affirmative re-consent, never through a deal action.",
        },
        "gates": {"passed": False, "reason_codes": ["DNC_CONSENT.PRIOR_OPT_OUT"]},
        "score": None,
        "score_absent_reason": "Contact is suppressed; the deal does not proceed to scoring.",
        "estimated_human_minutes": 0,
        "visible_while_blocked": True,
    },
    {
        "property_id": "SYN-PROP-0005",
        "address": "505 Example Drive, Example City, ZZ 00003",
        "deal_id": "SYN-DEAL-0005",
        "deal_status": "UNDERWRITTEN_PRELIM",
        "stage": "06_deal_liquidity_scoring",
        "property_type": "SINGLE_FAMILY",
        "sources": [
            {
                "source_id": "SYN-SOURCE-A",
                "label": "Portal A",
                "observed_at": "2026-08-19T16:20:00Z",
                "listing_status": "ACTIVE",
                "price": "198500.00",
                "currency": "USD",
                "url_ref": "syn://portal-a/0005",
            },
            {
                "source_id": "SYN-SOURCE-B",
                "label": "Portal B",
                "observed_at": "2026-08-19T16:55:00Z",
                "listing_status": "ACTIVE",
                "price": "198500.00",
                "currency": "USD",
                "url_ref": "syn://portal-b/0005",
            },
        ],
        "conflict": {"present": False, "fields": [], "reason_code": None, "detail": None},
        "signals": {
            "facts": [
                _fact("Listed 54 days", source="SYN-SOURCE-A"),
                _fact("Corroborated by two sources", source="SYN-SOURCE-B", tier="CROSS_SOURCE"),
            ],
            "hypotheses": [],
        },
        "arv": _estimate(
            "246000.00", "255000.00", "264000.00", confidence="HIGH", basis="8 comps, 6 strict-band"
        ),
        "repairs": _estimate(
            "29000.00", "35500.00", "44000.00", confidence="MEDIUM", basis="COMPONENT_SCOPE"
        ),
        "offer": {
            "state": "PRELIMINARY_ONLY",
            "reason_code": None,
            "detail": "Preliminary only. A final offer requires verification and final underwriting.",
        },
        "buyer_liquidity": {"cell": "SYN-CELL-A1", "level": "ADEQUATE", "verified_buyers": 7},
        "contact_eligibility": {"state": "NOT_EVALUATED", "expires_at": None},
        "gates": {"passed": True, "reason_codes": []},
        # A score exists only because every gate passed.
        "score": {"value": 68, "band": "REVIEW", "model_version": "SYN-MODEL@1.0"},
        "score_absent_reason": None,
        "estimated_human_minutes": 20,
    },
]


def leads() -> dict[str, Any]:
    _guard()
    return {
        "synthetic": True,
        "watermark": WATERMARK,
        "market": DEMO_MARKET,
        "rows": _LEADS,
        "total": len(_LEADS),
        "as_of": "2026-08-20T00:00:00Z",
        "denominators": {
            "properties_observed": len(_LEADS),
            "gates_passed": sum(1 for row in _LEADS if row["gates"]["passed"]),
            "blocked": sum(1 for row in _LEADS if not row["gates"]["passed"]),
        },
        "note": (
            "Fabricated records for interface demonstration. Addresses are reserved examples "
            "and no contact endpoint resolves. Nothing here has operational meaning."
        ),
    }


def lead(property_id: str) -> dict[str, Any] | None:
    _guard()
    row = next((r for r in _LEADS if r["property_id"] == property_id), None)
    if row is None:
        return None
    return {"synthetic": True, "watermark": WATERMARK, "row": row}


def deal(deal_id: str) -> dict[str, Any] | None:
    _guard()
    row = next((r for r in _LEADS if r["deal_id"] == deal_id), None)
    if row is None:
        return None
    return {
        "synthetic": True,
        "watermark": WATERMARK,
        "header": {
            "deal_id": row["deal_id"],
            "property_id": row["property_id"],
            "address": row["address"],
            "market": DEMO_MARKET,
            "status": row["deal_status"],
            "stage": row["stage"],
            "blockers": row["gates"]["reason_codes"],
            "next_permitted_action": _next_action(row),
        },
        "row": row,
        "tabs_available": ["property", "comps", "repairs", "underwriting", "compliance"],
        "tabs_unavailable": [
            "ownership",
            "conversations",
            "offers-contracts",
            "title",
            "buyers",
            "closing",
            "trace",
        ],
        "tabs_unavailable_reason": (
            "These tabs read canonical operational state, PII, documents, or the audit ledger. "
            "None of those is connected, and the demo fixture does not fabricate them."
        ),
    }


def _next_action(row: dict[str, Any]) -> str:
    if row["deal_status"] == "DO_NOT_CONTACT":
        return "None. Contact is suppressed and this state is absorbing."
    if not row["gates"]["passed"]:
        return f"Resolve {row['gates']['reason_codes'][0]} before this deal advances."
    return "Human review of preliminary underwriting."
