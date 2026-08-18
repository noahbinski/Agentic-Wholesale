"""Source authorization and risk gate.

Four questions this gate keeps separate, because collapsing them is the central
error the architecture exists to prevent:

  1. Can the Actor technically return data?      (not this gate's business)
  2. Do the source's terms permit this access?   (registry: authorization basis, terms review)
  3. May we use, retain, contact from, or display each field?  (registry: purposes, fields, rights)
  4. Is the data reliable enough for this decision?            (contract tests, corroboration)

An Actor can pass (1) and fail (2)-(4). Availability is never permission.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any, Iterable, Mapping, Sequence

from .. import config
from ..errors import R


@dataclass(frozen=True)
class SourceGateResult:
    passed: bool
    source_id: str
    reason_codes: tuple[str, ...] = ()
    detail: tuple[str, ...] = ()
    permitted_use_decision: str = "DENY"
    allowed_fields: tuple[str, ...] = ()
    dropped_fields: tuple[str, ...] = ()
    raw_retention_days: int | None = None
    fallback_source_id: str | None = None
    checked_at: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "source_id": self.source_id,
            "reason_codes": list(self.reason_codes),
            "detail": list(self.detail),
            "permitted_use_decision": self.permitted_use_decision,
            "allowed_fields": list(self.allowed_fields),
            "dropped_fields": list(self.dropped_fields),
            "raw_retention_days": self.raw_retention_days,
            "fallback_source_id": self.fallback_source_id,
            "checked_at": self.checked_at,
        }


@dataclass
class _Acc:
    codes: list[str] = field(default_factory=list)
    detail: list[str] = field(default_factory=list)

    def fail(self, code: str, message: str) -> None:
        self.codes.append(code)
        self.detail.append(message)


def _registry_entry(source_id: str, registry: Mapping[str, Any] | None = None) -> Mapping[str, Any] | None:
    registry = registry if registry is not None else config.source_registry()
    for entry in registry.get("sources") or []:
        if entry.get("source_id") == source_id:
            return entry
    return None


def check_source_run(
    source_id: str,
    *,
    purpose: str,
    requested_fields: Iterable[str] = (),
    intends_contact_use: bool = False,
    intends_public_display: bool = False,
    registry: Mapping[str, Any] | None = None,
    actor_registry: Mapping[str, Any] | None = None,
    as_of: date | None = None,
) -> SourceGateResult:
    """Decide whether one source may be run for one purpose, right now."""
    as_of = as_of or datetime.now(timezone.utc).date()
    acc = _Acc()
    entry = _registry_entry(source_id, registry)

    if entry is None:
        return SourceGateResult(
            passed=False,
            source_id=source_id,
            reason_codes=(R.NO_REGISTRY_ENTRY,),
            detail=(f"{source_id!r} has no entry in the source registry",),
            checked_at=datetime.now(timezone.utc).isoformat(),
        )

    # --- Enablement and tier ------------------------------------------------
    if not entry.get("enabled", False):
        acc.fail(R.SOURCE_DISABLED, f"{source_id} is present in the registry but not enabled")

    tier = entry.get("risk_tier")
    if tier == "D":
        acc.fail(R.TIER_D_BLOCKED, f"{source_id} is Tier D and is never enabled")

    # --- Actor identity -----------------------------------------------------
    actor_id = entry.get("actor_id")
    if actor_id:
        actor = _actor_entry(actor_id, actor_registry)
        if actor is None:
            acc.fail(R.ACTOR_UNRESOLVED, f"actor {actor_id} has no registry entry")
        else:
            if actor.get("canonical_name") in (None, "", "UNRESOLVED"):
                acc.fail(R.ACTOR_UNRESOLVED, f"actor {actor_id} identity is unresolved")
            if not actor.get("production_enabled", False):
                acc.fail(R.SOURCE_DISABLED, f"actor {actor_id} is not production-enabled")
            if actor.get("hard_block"):
                acc.fail(R.ACTOR_UNRESOLVED, str(actor["hard_block"]))

    # --- Purpose ------------------------------------------------------------
    purposes = set(entry.get("intended_purposes") or [])
    if not purposes:
        acc.fail(R.PURPOSE_NOT_APPROVED, f"{source_id} declares no approved purposes")
    elif purpose not in purposes:
        acc.fail(
            R.PURPOSE_NOT_APPROVED,
            f"purpose {purpose!r} is not among the approved purposes for {source_id}",
        )

    # --- Terms review -------------------------------------------------------
    freshness = config.check_review_date(entry.get("review_by"), as_of=as_of)
    if freshness.missing:
        acc.fail(R.TERMS_REVIEW_EXPIRED, f"{source_id} has no terms review date; absence is not permission")
    elif not freshness.fresh:
        acc.fail(
            R.TERMS_REVIEW_EXPIRED,
            f"{source_id} terms review expired {abs(freshness.days_remaining or 0)} day(s) ago",
        )

    if not entry.get("approved_by"):
        acc.fail(R.SOURCE_DISABLED, f"{source_id} has no recorded approver")

    # --- Field policy -------------------------------------------------------
    allowed = tuple(entry.get("allowed_fields") or ())
    dropped = tuple(entry.get("dropped_fields_default") or ())
    requested = list(requested_fields)
    if requested and allowed:
        outside = [f for f in requested if f not in allowed]
        if outside:
            acc.fail(R.FIELD_NOT_ALLOWED, f"fields outside the allowlist: {', '.join(sorted(outside))}")
    if requested:
        forbidden = [f for f in requested if f in dropped]
        if forbidden:
            acc.fail(R.FIELD_NOT_ALLOWED, f"fields on the drop list: {', '.join(sorted(forbidden))}")

    # --- Downstream use -----------------------------------------------------
    if intends_contact_use and not entry.get("contact_outreach_use_allowed", False):
        acc.fail(
            R.CONTACT_USE_NOT_PERMITTED,
            f"{source_id} does not permit contact use; a record's presence is not permission",
        )
    if intends_public_display and entry.get("display_rights", "none") in ("none", "none_by_default"):
        acc.fail(R.FIELD_NOT_ALLOWED, f"{source_id} carries no public display rights")

    # --- Prohibited uses ----------------------------------------------------
    prohibited = set(entry.get("prohibited_uses") or [])
    if "ALL_PRODUCTION_USE_UNTIL_DISCOVERY_AND_APPROVAL" in prohibited:
        acc.fail(R.ACTOR_UNRESOLVED, f"{source_id} is blocked pending discovery and approval")

    passed = not acc.codes
    return SourceGateResult(
        passed=passed,
        source_id=source_id,
        reason_codes=tuple(acc.codes),
        detail=tuple(acc.detail),
        permitted_use_decision="ALLOW" if passed else "DENY",
        allowed_fields=allowed,
        dropped_fields=dropped,
        raw_retention_days=entry.get("raw_retention_days"),
        fallback_source_id=entry.get("fallback_source_id"),
        checked_at=datetime.now(timezone.utc).isoformat(),
    )


def _actor_entry(actor_id: str, actor_registry: Mapping[str, Any] | None = None) -> Mapping[str, Any] | None:
    registry = actor_registry if actor_registry is not None else config.actors()
    for entry in registry.get("actors") or []:
        if entry.get("actor_id") == actor_id:
            return entry
    return None


def filter_fields(
    payload: Mapping[str, Any], gate: SourceGateResult
) -> tuple[dict[str, Any], list[str]]:
    """Drop restricted fields before canonical promotion.

    Minimization happens here, at the adapter boundary — not in a later cleanup
    job. A field that never lands cannot leak, cannot be retained past its
    limit, and cannot reach a disposition packet.
    """
    dropped: list[str] = []
    kept: dict[str, Any] = {}
    allowed = set(gate.allowed_fields)
    restricted = set(gate.dropped_fields)

    for key, value in payload.items():
        if key in restricted:
            dropped.append(key)
            continue
        if allowed and key not in allowed:
            dropped.append(key)
            continue
        kept[key] = value
    return kept, sorted(dropped)


def retention_delete_at(gate: SourceGateResult, fetched_at: datetime) -> datetime | None:
    """When this source's raw record must be deleted or minimized."""
    if gate.raw_retention_days is None:
        return None
    from datetime import timedelta

    return fetched_at + timedelta(days=int(gate.raw_retention_days))


def check_budget(
    *,
    spent_today_usd: float,
    spent_month_usd: float,
    requested_usd: float,
    daily_cap_usd: float | None,
    monthly_cap_usd: float | None,
) -> SourceGateResult | None:
    """Budget ceilings. A cost-cap failure never auto-retries."""
    acc = _Acc()
    if daily_cap_usd is not None and spent_today_usd + requested_usd > daily_cap_usd:
        acc.fail(
            R.COST_CAP_REACHED,
            f"daily budget would be exceeded: {spent_today_usd} + {requested_usd} > {daily_cap_usd}",
        )
    if monthly_cap_usd is not None and spent_month_usd + requested_usd > monthly_cap_usd:
        acc.fail(
            R.COST_CAP_REACHED,
            f"monthly budget would be exceeded: {spent_month_usd} + {requested_usd} > {monthly_cap_usd}",
        )
    if not acc.codes:
        return None
    return SourceGateResult(
        passed=False,
        source_id="__budget__",
        reason_codes=tuple(acc.codes),
        detail=tuple(acc.detail),
        checked_at=datetime.now(timezone.utc).isoformat(),
    )


def run_caps(runtime: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Mandatory per-run ceilings from the runtime policy.

    A run without item, charge, and timeout caps is refused at creation.
    """
    runtime = runtime if runtime is not None else config.runtime_policy()
    production = runtime.get("production") or {}
    return {
        "max_items": production.get("default_max_items"),
        "max_total_charge_usd": production.get("default_max_total_charge_usd"),
        "timeout_seconds": production.get("hard_timeout_seconds"),
        "input_hash_required": production.get("input_hash_required", True),
        "idempotency_key_required": production.get("internal_idempotency_key_required", True),
        "build_pinning_required": production.get("pinned_or_recorded_build_required", True),
    }


def no_auto_retry_classes(runtime: Mapping[str, Any] | None = None) -> Sequence[str]:
    """Failure classes that must never be retried automatically."""
    runtime = runtime if runtime is not None else config.runtime_policy()
    retry = ((runtime.get("production") or {}).get("retry") or {})
    return tuple(retry.get("automatic_retry_prohibited_for") or ())
