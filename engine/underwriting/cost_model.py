"""Buyer-side transaction costs, reconciled across the two files that describe them.

`exit_models.yaml` carries one rolled-up percentage per buyer cost category.
`transaction_costs.yaml` carries the line items behind those percentages. Two
files describing the same money is exactly the duplication the workspace forbids
elsewhere, so it is resolved here rather than left to whoever happens to read one
file and not the other.

The resolution rule, in two parts:

* **Competing percentages** — the itemization and the rolled-up value are two
  estimates of one quantity. The **higher** wins. A cost book nobody has
  confirmed must not produce a more aggressive offer than either of its own
  sources, and a disagreement is recorded on the artifact rather than absorbed
  into a number that no longer explains itself.
* **Line items only the itemization has** — fixed dollar costs such as lender
  junk fees or a survey measure something the rolled-up percentage never
  included. They are added, not compared.

A line marked `<name>_computed_separately: true` is excluded from its roll-up
because another model already charges it. Loan interest and lender origination
points are both charged against the drawn loan in `exit_models.yaml:financing`;
counting them again here would bill the buyer twice for one loan.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from ..errors import R

# Two estimates of the same percentage agree when they are within this many
# percentage points. Tighter than any real cost difference, loose enough that
# float addition of six line items does not manufacture a finding.
AGREEMENT_TOLERANCE_PP = 0.01


@dataclass(frozen=True)
class LineReconciliation:
    """One cost category, as both files describe it."""

    category: str
    itemized_percent: float
    declared_percent: float
    resolved_percent: float
    basis: str  # AGREED | ITEMIZED_HIGHER | DECLARED_HIGHER
    delta_percentage_points: float

    @property
    def agrees(self) -> bool:
        return self.basis == "AGREED"

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "itemized_percent": round(self.itemized_percent, 4),
            "declared_percent": round(self.declared_percent, 4),
            "resolved_percent": round(self.resolved_percent, 4),
            "basis": self.basis,
            "delta_percentage_points": round(self.delta_percentage_points, 4),
        }


@dataclass(frozen=True)
class BuyerCostModel:
    """The buyer-side costs an exit calculation consumed, with their provenance."""

    acquisition_percent_of_purchase: float
    acquisition_fixed_usd: float
    holding_monthly_percent_of_arv: float
    resale_percent_of_arv: float
    confirmed_by_title_partner: bool
    status: str
    reconciliation: tuple[LineReconciliation, ...]
    transaction_costs_version: str
    exit_models_version: str

    @property
    def unreconciled(self) -> tuple[LineReconciliation, ...]:
        return tuple(line for line in self.reconciliation if not line.agrees)

    @property
    def binding_offer_block_reasons(self) -> tuple[str, ...]:
        reasons: list[str] = []
        if not self.confirmed_by_title_partner:
            reasons.append(R.COSTS_NOT_CONFIRMED_BY_TITLE_PARTNER)
        if self.unreconciled:
            reasons.append(R.COST_MODEL_UNRECONCILED)
        return tuple(reasons)

    @property
    def binding_offer_eligible(self) -> bool:
        """A binding offer needs a cost book that is confirmed and self-consistent."""
        return not self.binding_offer_block_reasons

    def to_dict(self) -> dict[str, Any]:
        return {
            "transaction_costs_version": self.transaction_costs_version,
            "exit_models_version": self.exit_models_version,
            "status": self.status,
            "confirmed_by_title_partner": self.confirmed_by_title_partner,
            "binding_offer_eligible": self.binding_offer_eligible,
            "resolved": {
                "acquisition_percent_of_purchase": round(self.acquisition_percent_of_purchase, 4),
                "acquisition_fixed_usd": round(self.acquisition_fixed_usd, 2),
                "holding_monthly_percent_of_arv": round(self.holding_monthly_percent_of_arv, 4),
                "resale_percent_of_arv": round(self.resale_percent_of_arv, 4),
            },
            "reconciliation": [line.to_dict() for line in self.reconciliation],
            "block_reasons": list(self.binding_offer_block_reasons),
        }


# --- Roll-up ----------------------------------------------------------------

def _base_of(value: Any) -> float:
    """A line item is either a scalar or a low/base/high band. Bands use base."""
    if isinstance(value, bool):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, Mapping):
        base = value.get("base")
        return float(base) if isinstance(base, (int, float)) and not isinstance(base, bool) else 0.0
    return 0.0


def _charged_elsewhere(section: Mapping[str, Any], key: str) -> bool:
    """`<name>_computed_separately: true` excludes `<name>_percent` from the roll-up."""
    for suffix in ("_percent", "_usd"):
        if key.endswith(suffix):
            stem = key[: -len(suffix)]
            if section.get(f"{stem}_computed_separately") is True:
                return True
    return False


def sum_percent_lines(section: Mapping[str, Any]) -> float:
    """Total of every `*_percent` line the section charges here."""
    return sum(
        _base_of(value)
        for key, value in section.items()
        if key.endswith("_percent") and not _charged_elsewhere(section, key)
    )


def sum_usd_lines(section: Mapping[str, Any]) -> float:
    """Total of every `*_usd` line the section charges here."""
    return sum(
        _base_of(value)
        for key, value in section.items()
        if key.endswith("_usd") and not _charged_elsewhere(section, key)
    )


def _reconcile(category: str, itemized: float, declared: float) -> LineReconciliation:
    delta = itemized - declared
    # The tolerance decides whether the two *disagree* — it never decides which
    # figure is used. Resolving an "agreed" line to the declared value let a
    # slightly higher itemization round downward, a small bias in the one
    # direction this model is not allowed to drift.
    resolved = max(itemized, declared)
    if abs(delta) <= AGREEMENT_TOLERANCE_PP:
        basis = "AGREED"
    elif itemized > declared:
        basis = "ITEMIZED_HIGHER"
    else:
        basis = "DECLARED_HIGHER"
    return LineReconciliation(
        category=category,
        itemized_percent=itemized,
        declared_percent=declared,
        resolved_percent=resolved,
        basis=basis,
        delta_percentage_points=delta,
    )


def build_cost_model(
    models: Mapping[str, Any],
    costs: Mapping[str, Any],
    *,
    transaction_costs_version: str = "UNVERSIONED",
    exit_models_version: str = "UNVERSIONED",
) -> BuyerCostModel:
    """Resolve the buyer cost percentages both files claim to define."""
    flip = models.get("flip_buyer") or {}
    holding = flip.get("holding") or {}

    acquisition_section = costs.get("buyer_acquisition") or {}
    holding_section = costs.get("buyer_holding_monthly") or {}
    resale_section = costs.get("buyer_resale") or {}

    lines = (
        _reconcile(
            "buyer_acquisition_percent_of_purchase",
            sum_percent_lines(acquisition_section),
            float(flip.get("buyer_acquisition_closing_percent_of_purchase", 0.0)),
        ),
        _reconcile(
            "buyer_holding_monthly_percent_of_arv",
            sum_percent_lines(holding_section),
            float(holding.get("monthly_cost_percent_of_arv", 0.0)),
        ),
        _reconcile(
            "buyer_resale_percent_of_arv",
            sum_percent_lines(resale_section),
            float(flip.get("buyer_resale_cost_percent_of_arv", 0.0)),
        ),
    )
    resolved = {line.category: line.resolved_percent for line in lines}

    return BuyerCostModel(
        acquisition_percent_of_purchase=resolved["buyer_acquisition_percent_of_purchase"],
        # Fixed costs exist only in the itemization; the rolled-up percentage never
        # included them, so they are added rather than compared.
        acquisition_fixed_usd=sum_usd_lines(acquisition_section),
        holding_monthly_percent_of_arv=resolved["buyer_holding_monthly_percent_of_arv"],
        resale_percent_of_arv=resolved["buyer_resale_percent_of_arv"],
        confirmed_by_title_partner=bool(costs.get("confirmed_by_title_partner", False)),
        status=str(costs.get("status", "UNKNOWN")),
        reconciliation=lines,
        transaction_costs_version=transaction_costs_version,
        exit_models_version=exit_models_version,
    )
