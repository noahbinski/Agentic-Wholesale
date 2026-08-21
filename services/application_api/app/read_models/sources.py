"""Source governance read model.

What this surface can honestly show today is *governance*: identity, rights,
purposes, retention, promotion state, caps, fallback, and the gate decision for
each declared purpose. What it cannot show is run history, spend, or quarantine,
because those live in canonical operational state and no database is connected.

The distinction is kept explicit in the payload rather than papered over with
zeroes. A spend of "0" and a spend of "unknown because nothing is connected" lead
an operator to different actions.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from ..config_studio.catalog import read_state
from ..engine_adapter.adapter import get_engine_adapter
from ..registries.reason_codes import load_registry as load_reason_codes
from ..settings import get_settings
from ..shared.envelope import utc_now_iso
from ..shared.problems import NotFoundProblem

TASK_TEMPLATE_DIR = "_config/apify/task_templates"


@dataclass(frozen=True)
class PurposeDecision:
    purpose: str
    passed: bool
    reason_codes: tuple[str, ...]
    detail: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "purpose": self.purpose,
            "passed": self.passed,
            "reason_codes": list(self.reason_codes),
            "detail": list(self.detail),
        }


def _registry() -> list[dict[str, Any]]:
    return list((read_state("sources.registry").content or {}).get("sources") or [])


def _actors() -> list[dict[str, Any]]:
    return list((read_state("apify.actors").content or {}).get("actors") or [])


def _runtime_policy() -> dict[str, Any]:
    return read_state("apify.runtime_policy").content or {}


def _operational_status(entry: dict[str, Any], gate_results: list[PurposeDecision]) -> str:
    """One word for the list column, derived from the gate rather than a flag.

    ``enabled: true`` in the registry is necessary but not sufficient - the gate
    also weighs terms freshness, risk tier, and purpose scope.
    """
    if str(entry.get("canonical_actor_name")) == "UNRESOLVED":
        return "UNRESOLVED"
    if str(entry.get("risk_tier")) == "D":
        return "PROHIBITED"
    if not entry.get("enabled"):
        return "DISABLED"
    if any(d.passed for d in gate_results):
        return "APPROVED"
    return "BLOCKED"


def _gate_for(source_id: str, purposes: list[str]) -> list[PurposeDecision]:
    adapter = get_engine_adapter()
    decisions: list[PurposeDecision] = []
    for purpose in purposes or []:
        result = adapter.check_source_run(source_id, purpose=str(purpose))
        decisions.append(
            PurposeDecision(
                purpose=str(purpose),
                passed=bool(result.get("passed")),
                reason_codes=tuple(result.get("reason_codes") or ()),
                detail=tuple(result.get("detail") or ()),
            )
        )
    if not purposes:
        # A source declaring no purpose still gets a decision, so the UI never
        # renders a silent blank where a block belongs.
        result = adapter.check_source_run(source_id, purpose="ACTIVE_DISCOVERY")
        decisions.append(
            PurposeDecision(
                purpose="ACTIVE_DISCOVERY",
                passed=bool(result.get("passed")),
                reason_codes=tuple(result.get("reason_codes") or ()),
                detail=tuple(result.get("detail") or ()),
            )
        )
    return decisions


def list_sources() -> dict[str, Any]:
    adapter = get_engine_adapter()
    actors_by_id = {a.get("actor_id"): a for a in _actors()}
    rows: list[dict[str, Any]] = []

    for entry in _registry():
        source_id = str(entry.get("source_id"))
        purposes = [str(p) for p in (entry.get("intended_purposes") or [])]
        decisions = _gate_for(source_id, purposes)
        review = adapter.check_review_date(entry.get("review_by"))
        actor = actors_by_id.get(entry.get("actor_id")) or {}

        rows.append(
            {
                "source_id": source_id,
                "source_site": entry.get("source_site"),
                "method": entry.get("method"),
                "risk_tier": entry.get("risk_tier"),
                "operational_status": _operational_status(entry, decisions),
                "enabled": bool(entry.get("enabled")),
                "approved_purposes": purposes,
                "prohibited_uses": list(entry.get("prohibited_uses") or []),
                "terms_review": review,
                "approved_by": entry.get("approved_by") or None,
                "connector_owner": entry.get("connector_owner") or None,
                "actor": {
                    "actor_id": entry.get("actor_id"),
                    "canonical_name": entry.get("canonical_actor_name"),
                    "promotion_status": actor.get("promotion_status"),
                    "production_enabled": bool(actor.get("production_enabled")),
                    "adapter": entry.get("adapter"),
                },
                "fallback_source_id": entry.get("fallback_source_id") or None,
                "contact_outreach_use_allowed": bool(entry.get("contact_outreach_use_allowed")),
                "display_rights": entry.get("display_rights"),
                "raw_retention_days": entry.get("raw_retention_days"),
                "gate": [d.to_dict() for d in decisions],
                "blocking_reason_codes": sorted(
                    {code for d in decisions for code in d.reason_codes}
                ),
                # Operational counters live in canonical state. Null means unknown,
                # never zero.
                "last_run_at": None,
                "last_verified_snapshot_at": None,
                "current_spend_usd": None,
                "quarantine_count": None,
                "operational_data_available": False,
            }
        )

    rows.sort(key=lambda r: (r["operational_status"] != "BLOCKED", r["source_id"]))
    return {
        "sources": rows,
        "counts": {
            "total": len(rows),
            "enabled": sum(1 for r in rows if r["enabled"]),
            "blocked": sum(1 for r in rows if r["operational_status"] in {"BLOCKED", "DISABLED"}),
            "unresolved": sum(1 for r in rows if r["operational_status"] == "UNRESOLVED"),
            "prohibited": sum(1 for r in rows if r["operational_status"] == "PROHIBITED"),
        },
        "runtime_policy": _runtime_policy(),
        "evaluated_at": utc_now_iso(),
    }


def get_source(source_id: str) -> dict[str, Any]:
    adapter = get_engine_adapter()
    entry = next((s for s in _registry() if str(s.get("source_id")) == source_id), None)
    if entry is None:
        raise NotFoundProblem(f"{source_id} has no entry in the source registry")

    purposes = [str(p) for p in (entry.get("intended_purposes") or [])]
    decisions = _gate_for(source_id, purposes)
    registry = load_reason_codes()
    codes = sorted({code for d in decisions for code in d.reason_codes})
    actor = next((a for a in _actors() if a.get("actor_id") == entry.get("actor_id")), {})

    # Contact and display are separate rights and are checked separately, because
    # a source that may be read is not thereby a source you may contact from.
    contact_gate = adapter.check_source_run(
        source_id,
        purpose=purposes[0] if purposes else "ACTIVE_DISCOVERY",
        intends_contact_use=True,
    )
    display_gate = adapter.check_source_run(
        source_id,
        purpose=purposes[0] if purposes else "ACTIVE_DISCOVERY",
        intends_public_display=True,
    )

    return {
        "source": entry,
        "operational_status": _operational_status(entry, decisions),
        "actor": actor,
        "tasks": _task_templates(entry.get("actor_id")),
        "gate": {
            "by_purpose": [d.to_dict() for d in decisions],
            "contact_use": contact_gate,
            "public_display": display_gate,
            "reason_code_details": [
                registry.get(code).to_dict() for code in codes if registry.get(code) is not None
            ],
        },
        "terms_review": adapter.check_review_date(entry.get("review_by")),
        "runtime_policy": _runtime_policy(),
        "promotion_requirements": list(
            (read_state("apify.actors").content or {}).get("promotion_requirements") or []
        ),
        "operational_data_available": False,
        "operational_data_note": (
            "Run history, spend, quality metrics, and quarantine live in canonical "
            "operational state. No database is connected, so they are unknown rather than zero."
        ),
        "evaluated_at": utc_now_iso(),
    }


def _task_templates(actor_id: str | None) -> list[dict[str, Any]]:
    """Approved task templates, read as data.

    Template contents are shown so an operator can see exactly what a run would
    submit. They are never editable here: a run materialises its input server-side
    from the approved template and the target market, and accepts no operator JSON.
    """
    settings = get_settings()
    directory = settings.workspace_root / TASK_TEMPLATE_DIR
    if not directory.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            out.append(
                {
                    "template_id": path.stem,
                    "path": f"{TASK_TEMPLATE_DIR}/{path.name}",
                    "parse_error": str(exc),
                }
            )
            continue
        template_actor = payload.get("actor_id") or payload.get("actorId")
        if actor_id and template_actor and template_actor != actor_id:
            continue
        out.append(
            {
                "template_id": path.stem,
                "path": f"{TASK_TEMPLATE_DIR}/{path.name}",
                "actor_id": template_actor,
                "immutable": True,
                "content": payload,
            }
        )
    return out


def list_actors() -> dict[str, Any]:
    state = read_state("apify.actors")
    content = state.content or {}
    return {
        "actors": list(content.get("actors") or []),
        "promotion_requirements": list(content.get("promotion_requirements") or []),
        "version": state.version,
        "content_sha256": state.content_sha256,
        "canonical_path": state.entry.canonical_path,
        "evaluated_at": utc_now_iso(),
    }
