"""Deterministic underwriting.

Ordering is fixed and reordering changes the answer:

  1. comps        → low / base / high value, or blocked on insufficient evidence
  2. repair       → low / base / high scope, with contingency sized to evidence
  3. exits        → buyer MAO first, then the operator's maximum contract price
  4. offer_model  → the practitioner rule, pressure-tested against step 3

Steps 3 and 4 answer different questions and neither is redundant. Step 3 asks
what an end buyer can pay given the full cost stack. Step 4 asks what the
operation is willing to offer under a uniform rule. The lower price controls.

The assignment fee changes role between them: it is a target INPUT to the rule
in step 4, and the residual OUTPUT of step 3. Both are true, and the realized
fee is whatever survives after the lower ceiling wins.
"""

from .comps import CompCandidate, CompSet, select_comps
from .cost_model import BuyerCostModel, build_cost_model
from .repair import (
    RepairEstimate, ScopeItem, estimate_repair, screening_band,
    strategy_offer_estimate,
)
from .exits import (
    ExitAnalysis, ExitScenario, analyze_exits,
    buyer_net_profit_at_price, price_for_buyer_net_profit,
)
from .offer_model import (
    BuyerPoolEvidence, DiscrepancyControl, OfferStep, PressureTest, RuleOffer,
    approved_regime, compute_offer, evaluate_offer_discrepancy_control,
    require_offer_deliverable, resolve_discount_factor, resolve_repair_basis,
    sequence_labels,
)

__all__ = [
    "CompCandidate", "CompSet", "select_comps",
    "BuyerCostModel", "build_cost_model",
    "RepairEstimate", "ScopeItem", "estimate_repair", "screening_band",
    "strategy_offer_estimate",
    "ExitAnalysis", "ExitScenario", "analyze_exits",
    "buyer_net_profit_at_price", "price_for_buyer_net_profit",
    "BuyerPoolEvidence", "DiscrepancyControl", "OfferStep", "PressureTest",
    "RuleOffer", "approved_regime", "compute_offer",
    "evaluate_offer_discrepancy_control", "require_offer_deliverable",
    "resolve_discount_factor", "resolve_repair_basis", "sequence_labels",
]
