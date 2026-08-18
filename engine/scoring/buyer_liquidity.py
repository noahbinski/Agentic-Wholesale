"""Buyer liquidity.

A market is not liquid. A *cell* is liquid: this submarket, this property type,
this price band, this condition, this buyer strategy. Depth in three-bedroom
cosmetic flips at $180-230k says nothing about a gut-rehab duplex at $95k.

A DRY cell is removed from the sourcing queue entirely. That is the buyer-first
rule expressed as a filter rather than as advice.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Iterable, Mapping, Sequence

from .. import config
from ..errors import R

CALCULATION_VERSION = "buyer-liquidity@1.1.0"


@dataclass(frozen=True)
class BuyBoxCell:
    submarket: str
    property_type: str
    price_band_low: float
    price_band_high: float
    condition_profile: str
    strategy: str

    @property
    def cell_id(self) -> str:
        return "|".join([
            self.submarket, self.property_type,
            f"{int(self.price_band_low)}-{int(self.price_band_high)}",
            self.condition_profile, self.strategy,
        ])


@dataclass
class VerifiedBuyer:
    """A buyer as the liquidity model sees it.

    `verified` is computed here from the individual elements rather than trusted
    as a flag, so a stale proof of funds cannot silently keep counting.
    """

    buyer_id: str
    identity_verified: bool
    contact_permission_recorded: bool
    buy_box_captured_at: date
    buy_box_capture_method: str
    proof_of_funds_expires_at: date | None
    assignment_posture: str
    suspended: bool
    cells: list[BuyBoxCell] = field(default_factory=list)
    performance_score: float | None = None
    recent_acquisitions_90d: int = 0
    bid_rate: float | None = None
    offer_to_close_rate: float | None = None
    median_days_to_close: float | None = None
    deposit_reliability: float | None = None

    def verification_failures(
        self, *, as_of: date, max_pof_age_days: int, max_buy_box_age_days: int
    ) -> list[str]:
        failures: list[str] = []
        if self.suspended:
            failures.append(R.BUYER_SUSPENDED)
        if not self.identity_verified:
            failures.append(R.PROOF_OF_FUNDS_UNVERIFIED)
        if not self.contact_permission_recorded:
            failures.append(R.NO_CONSENT_BASIS)
        if self.assignment_posture == "REFUSES_BOTH":
            failures.append(R.BELOW_SOURCING_THRESHOLD)
        if (as_of - self.buy_box_captured_at).days > max_buy_box_age_days:
            failures.append(R.BUY_BOX_STALE)
        if self.proof_of_funds_expires_at is None or self.proof_of_funds_expires_at < as_of:
            failures.append(R.PROOF_OF_FUNDS_STALE)
        elif (self.proof_of_funds_expires_at - as_of).days > max_pof_age_days * 2:
            # A funding letter valid for years is not current evidence.
            failures.append(R.PROOF_OF_FUNDS_STALE)
        return failures

    def counts_toward_depth(self, *, as_of: date, max_pof_age_days: int, max_buy_box_age_days: int) -> bool:
        if self.buy_box_capture_method == "INFERRED_FROM_PAST_PURCHASES":
            # An inferred box is a hypothesis about a buyer, not a commitment.
            return False
        return not self.verification_failures(
            as_of=as_of,
            max_pof_age_days=max_pof_age_days,
            max_buy_box_age_days=max_buy_box_age_days,
        )


@dataclass
class LiquidityCell:
    cell: BuyBoxCell
    verified_buyer_count: int
    unverified_buyer_count: int
    verified_buyer_ids: list[str]
    level: str
    sourcing_allowed: bool
    contracting_allowed: bool
    high_volume_allowed: bool
    demand_score: float | None
    stated_only: bool
    concentration_top_buyer_percent: float | None
    concentration_basis: str
    stale_buy_box_count: int
    stale_proof_of_funds_count: int
    block_reason_codes: list[str] = field(default_factory=list)
    observed_signals: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "cell_id": self.cell.cell_id,
            "submarket": self.cell.submarket,
            "property_type": self.cell.property_type,
            "price_band_low": self.cell.price_band_low,
            "price_band_high": self.cell.price_band_high,
            "condition_profile": self.cell.condition_profile,
            "strategy": self.cell.strategy,
            "verified_buyer_count": self.verified_buyer_count,
            "unverified_buyer_count": self.unverified_buyer_count,
            "verified_buyer_ids": list(self.verified_buyer_ids),
            "level": self.level,
            "sourcing_allowed": self.sourcing_allowed,
            "contracting_allowed": self.contracting_allowed,
            "high_volume_allowed": self.high_volume_allowed,
            "block_reason_codes": list(self.block_reason_codes),
            "observed_signals": self.observed_signals,
            "demand_score": self.demand_score,
            "stated_only": self.stated_only,
            "concentration_top_buyer_percent": self.concentration_top_buyer_percent,
            "concentration_basis": self.concentration_basis,
            "stale_buy_box_count": self.stale_buy_box_count,
            "stale_proof_of_funds_count": self.stale_proof_of_funds_count,
        }


@dataclass
class LiquiditySnapshot:
    snapshot_id: str
    market_id: str
    cells: list[LiquidityCell]
    computed_at: str
    expires_at: str | None
    model_version: str = CALCULATION_VERSION

    def cell_for(self, cell_id: str) -> LiquidityCell | None:
        return next((c for c in self.cells if c.cell.cell_id == cell_id), None)

    def to_dict(self) -> dict[str, Any]:
        levels = [c.level for c in self.cells]
        return {
            "snapshot_id": self.snapshot_id,
            "market_id": self.market_id,
            "model_version": self.model_version,
            "computed_at": self.computed_at,
            "expires_at": self.expires_at,
            "cells": [c.to_dict() for c in self.cells],
            "totals": {
                "verified_buyers": len({b for c in self.cells for b in c.verified_buyer_ids}),
                "cells_deep": levels.count("DEEP"),
                "cells_adequate": levels.count("ADEQUATE"),
                "cells_thin": levels.count("THIN"),
                "cells_dry": levels.count("DRY"),
            },
        }


def price_band(price: float, width: float) -> tuple[float, float]:
    low = (price // width) * width
    return low, low + width


def cell_for_property(
    *,
    submarket: str,
    property_type: str,
    contract_price: float,
    condition_profile: str,
    strategy: str,
    model: Mapping[str, Any] | None = None,
) -> BuyBoxCell:
    model = model if model is not None else config.buyer_liquidity_model()
    width = float((model.get("cell_definition") or {}).get("price_band_width_usd", 50000))
    low, high = price_band(contract_price, width)
    return BuyBoxCell(
        submarket=submarket,
        property_type=property_type,
        price_band_low=low,
        price_band_high=high,
        condition_profile=condition_profile,
        strategy=strategy,
    )


def compute_liquidity(
    market_id: str,
    buyers: Sequence[VerifiedBuyer],
    *,
    cells: Iterable[BuyBoxCell] | None = None,
    as_of: date | None = None,
    model: Mapping[str, Any] | None = None,
) -> LiquiditySnapshot:
    """Depth per cell, with the gate decisions each level implies."""
    model = model if model is not None else config.buyer_liquidity_model()
    as_of = as_of or datetime.now(timezone.utc).date()

    definition = model.get("verified_buyer_definition") or {}
    thresholds = model.get("depth_thresholds") or {}
    heat = model.get("heat_map") or {}
    weights = (model.get("demand_signals") or {}).get("weights") or {}
    stated_cap = float((model.get("demand_signals") or {}).get("stated_buy_box_only_weight_cap", 0.35))
    require_observed = bool((model.get("demand_signals") or {}).get("observed_behaviour_required_for_deep_rating", True))

    max_pof = int(definition.get("proof_of_funds_max_age_days", 30))
    max_box = int(definition.get("buy_box_max_age_days", 60))

    min_source = int(thresholds.get("minimum_verified_buyers_to_source", 2))
    min_contract = int(thresholds.get("minimum_verified_buyers_to_contract", 3))
    min_volume = int(thresholds.get("minimum_verified_buyers_for_high_volume", 5))
    concentration_limit = float(thresholds.get("concentration_limit_percent_single_buyer", 40))

    # Cells come from the buyers' own boxes unless a fixed set is supplied.
    target_cells: list[BuyBoxCell] = list(cells) if cells is not None else sorted(
        {c for b in buyers for c in b.cells}, key=lambda c: c.cell_id
    )

    results: list[LiquidityCell] = []
    for cell in target_cells:
        in_cell = [b for b in buyers if cell in b.cells]
        verified = [
            b for b in in_cell
            if b.counts_toward_depth(as_of=as_of, max_pof_age_days=max_pof, max_buy_box_age_days=max_box)
        ]
        unverified = [b for b in in_cell if b not in verified]

        stale_boxes = sum(
            1 for b in in_cell if (as_of - b.buy_box_captured_at).days > max_box
        )
        stale_pof = sum(
            1 for b in in_cell
            if b.proof_of_funds_expires_at is None or b.proof_of_funds_expires_at < as_of
        )

        count = len(verified)
        level = _level_for(count, heat.get("levels") or [])

        observed = _observed_signals(verified)
        stated_only = not observed["observed_behaviour_present"]
        demand = _demand_score(count, verified, weights)
        if stated_only:
            demand = min(demand, stated_cap)
            if require_observed and level == "DEEP":
                level = "ADEQUATE"

        blocks: list[str] = []
        sourcing = count >= min_source
        contracting = count >= min_contract
        if level == "DRY":
            sourcing = False
            contracting = False
            blocks.append(R.DRY_CELL)
        if not sourcing:
            blocks.append(R.BELOW_SOURCING_THRESHOLD)
        if not contracting:
            blocks.append(R.BELOW_CONTRACT_THRESHOLD)
        if stale_pof and count == 0:
            blocks.append(R.PROOF_OF_FUNDS_STALE)
        if stale_boxes and count == 0:
            blocks.append(R.BUY_BOX_STALE)

        concentration, concentration_basis = _concentration(verified)
        if concentration is not None and concentration > concentration_limit:
            blocks.append(R.CONCENTRATION_LIMIT)

        results.append(LiquidityCell(
            cell=cell,
            verified_buyer_count=count,
            unverified_buyer_count=len(unverified),
            verified_buyer_ids=[b.buyer_id for b in verified],
            level=level,
            sourcing_allowed=sourcing,
            contracting_allowed=contracting,
            high_volume_allowed=count >= min_volume,
            demand_score=round(demand, 4),
            stated_only=stated_only,
            concentration_top_buyer_percent=concentration,
            concentration_basis=concentration_basis,
            stale_buy_box_count=stale_boxes,
            stale_proof_of_funds_count=stale_pof,
            block_reason_codes=sorted(set(blocks)),
            observed_signals=observed,
        ))

    recompute_hours = int(heat.get("stale_cell_recompute_hours", 24))
    now = datetime.now(timezone.utc)
    return LiquiditySnapshot(
        snapshot_id=f"liq_{config.sha256_of([market_id, [c.cell.cell_id for c in results]])[:20]}",
        market_id=market_id,
        cells=results,
        computed_at=now.isoformat(),
        expires_at=(now + timedelta(hours=recompute_hours)).isoformat(),
    )


def _concentration(buyers: Sequence[VerifiedBuyer]) -> tuple[float | None, str]:
    """The largest single buyer's share of observed acquisitions in this cell.

    Returns the percentage and the basis it was computed on.

    An earlier version returned `100 / buyer_count`, which is not a measurement of
    anything: it assumes every buyer takes an equal share, so a cell where one
    buyer took twenty of twenty-two recent deals reported the same 25% as a
    perfectly even cell and cleared a 40% limit comfortably. That inverts the
    purpose of the limit, which exists precisely to catch a cell whose depth is one
    buyer wearing four names.

    When no acquisitions are observed the uniform assumption is the only thing
    available, so it is used — and labelled, because an artifact must not present
    an assumption in the same field shape as an observation.
    """
    if not buyers:
        return None, "NO_VERIFIED_BUYERS"

    acquisitions = [b.recent_acquisitions_90d for b in buyers]
    total = sum(acquisitions)
    if total > 0:
        return round(max(acquisitions) / total * 100, 2), "OBSERVED_ACQUISITIONS"
    return round(100.0 / len(buyers), 2), "ASSUMED_UNIFORM_NO_OBSERVED_ACQUISITIONS"


def _level_for(count: int, levels: Sequence[Mapping[str, Any]]) -> str:
    for level in sorted(levels, key=lambda l: -int(l.get("min_verified_buyers", 0))):
        if count >= int(level.get("min_verified_buyers", 0)):
            return str(level.get("name"))
    return "DRY"


def _observed_signals(buyers: Sequence[VerifiedBuyer]) -> dict[str, Any]:
    if not buyers:
        return {
            "recent_acquisitions_90d": 0,
            "bid_rate": None,
            "offer_to_close_rate": None,
            "median_days_to_close": None,
            "deposit_reliability": None,
            "observed_behaviour_present": False,
        }

    def mean(values: list[float]) -> float | None:
        return round(sum(values) / len(values), 4) if values else None

    acquisitions = sum(b.recent_acquisitions_90d for b in buyers)
    bid = mean([b.bid_rate for b in buyers if b.bid_rate is not None])
    close = mean([b.offer_to_close_rate for b in buyers if b.offer_to_close_rate is not None])
    days = mean([b.median_days_to_close for b in buyers if b.median_days_to_close is not None])
    deposit = mean([b.deposit_reliability for b in buyers if b.deposit_reliability is not None])

    return {
        "recent_acquisitions_90d": acquisitions,
        "bid_rate": bid,
        "offer_to_close_rate": close,
        "median_days_to_close": days,
        "deposit_reliability": deposit,
        "observed_behaviour_present": acquisitions > 0 or close is not None,
    }


def _demand_score(count: int, buyers: Sequence[VerifiedBuyer], weights: Mapping[str, Any]) -> float:
    """Weighted blend. Observed behaviour outranks stated preference."""
    signals = _observed_signals(buyers)
    normalized_count = min(1.0, count / 8.0)
    normalized_acq = min(1.0, signals["recent_acquisitions_90d"] / 6.0)
    days = signals["median_days_to_close"]
    normalized_days = max(0.0, 1.0 - (days / 45.0)) if days is not None else 0.0

    components = {
        "verified_buyer_count": normalized_count,
        "recent_acquisitions_in_cell_90d": normalized_acq,
        "bid_rate_on_offered_deals": signals["bid_rate"] or 0.0,
        "offer_to_close_rate": signals["offer_to_close_rate"] or 0.0,
        "median_days_to_close": normalized_days,
        "deposit_reliability": signals["deposit_reliability"] or 0.0,
    }
    total = 0.0
    for key, value in components.items():
        total += float(weights.get(key, 0)) * float(value)
    return max(0.0, min(1.0, total))


# --- Buyer performance ------------------------------------------------------

def buyer_performance_score(
    events: Mapping[str, int],
    *,
    metrics: Mapping[str, float] | None = None,
    model: Mapping[str, Any] | None = None,
    liquidity_model: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Composite 0-1 score with the actions its thresholds trigger.

    `events` counts by event type; `metrics` supplies precomputed rates where
    the caller already has them. Below the minimum event count the score is
    provisional and labeled.
    """
    model = model if model is not None else config.buyer_performance_scoring()
    liquidity_model = liquidity_model if liquidity_model is not None else config.buyer_liquidity_model()
    spec = liquidity_model.get("buyer_performance_score") or {}
    weights = spec.get("components") or {}
    minimum_events = int(spec.get("minimum_transactions_for_full_score", 3))

    accepted = events.get("OFFER_ACCEPTED", 0)
    presented = events.get("DEAL_PRESENTED", 0)

    computed = dict(metrics or {})
    if "close_rate" not in computed and accepted:
        computed["close_rate"] = events.get("CLOSED", 0) / accepted
    if "retrade_rate" not in computed and accepted:
        computed["retrade_rate"] = events.get("RETRADE_REQUESTED", 0) / accepted
    if "deposit_failure_rate" not in computed and accepted:
        computed["deposit_failure_rate"] = events.get("DEPOSIT_FAILED", 0) / accepted
    if "response_rate" not in computed and presented:
        computed["response_rate"] = events.get("RESPONSE_RECEIVED", 0) / presented

    provisional = accepted < minimum_events
    if provisional and not computed:
        return {
            "score": float(spec.get("new_buyer_default_score", 0.40)),
            "provisional": True,
            "label": "UNPROVEN_REQUIRES_BACKUP",
            "metrics": {},
            "actions": ["BACKUP_BUYER_REQUIRED"],
        }

    inverted = {"retrade_rate", "deposit_failure_rate", "median_days_to_close", "dispute_or_complaint_flags"}
    total = 0.0
    used_weight = 0.0
    for component, weight in weights.items():
        if component not in computed:
            continue
        value = float(computed[component])
        if component == "median_days_to_close":
            value = max(0.0, 1.0 - value / 45.0)
        elif component in inverted:
            value = max(0.0, 1.0 - value)
        total += float(weight) * max(0.0, min(1.0, value))
        used_weight += float(weight)

    score = round(total / used_weight, 4) if used_weight else float(spec.get("new_buyer_default_score", 0.40))

    actions: list[str] = []
    for threshold in model.get("action_thresholds") or []:
        metric = str(threshold.get("metric"))
        if metric not in computed:
            continue
        if accepted < int(threshold.get("min_events", 0)) and presented < int(threshold.get("min_events", 0)):
            continue
        if float(computed[metric]) >= float(threshold.get("threshold", 1.0)):
            actions.append(str(threshold.get("action")))
    if provisional:
        actions.append("BACKUP_BUYER_REQUIRED")

    return {
        "score": score,
        "provisional": provisional,
        "label": "UNPROVEN_REQUIRES_BACKUP" if provisional else None,
        "metrics": {k: round(float(v), 4) for k, v in computed.items()},
        "actions": sorted(set(actions)),
    }


# --- Handoff to the offer discrepancy control -------------------------------

def buyer_pool_for_offer(
    snapshot: LiquiditySnapshot,
    cell: "BuyBoxCell | str",
    *,
    comp_review_approval_id: str | None = None,
    comp_review_role: str | None = None,
) -> "BuyerPoolEvidence":
    """Shape a liquidity snapshot into the evidence the offer control reads.

    The mapping lives here rather than in `offer_model`, which deliberately takes
    primitives so it stays unaware of this module. Hand-mapping these five fields
    at every call site is a footgun: the control fails closed, so a caller who
    gets it wrong sees a blocked offer rather than a bad one -- safe, but it looks
    like a market problem instead of a wiring problem.

    A cell the snapshot does not contain yields evidence that establishes nothing,
    which the control refuses. That is the intended reading and not a degenerate
    case: a missing cell means the liquidity model never looked at this price
    band, which is precisely what "nobody checked" means.
    """
    from ..underwriting.offer_model import BuyerPoolEvidence

    cell_id = cell if isinstance(cell, str) else cell.cell_id
    found = snapshot.cell_for(cell_id)
    if found is None:
        return BuyerPoolEvidence(
            cell_id=cell_id,
            comp_review_approval_id=comp_review_approval_id,
            comp_review_role=comp_review_role,
        )
    return BuyerPoolEvidence(
        verified_buyer_in_price_band=found.verified_buyer_count > 0,
        verified_buyer_ids=tuple(found.verified_buyer_ids),
        cell_id=cell_id,
        cell_level=found.level,
        cell_contracting_allowed=found.contracting_allowed,
        comp_review_approval_id=comp_review_approval_id,
        comp_review_role=comp_review_role,
    )
