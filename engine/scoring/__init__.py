"""Deal scoring and buyer liquidity.

Hard gates run first and are not weighted. A gate failure is a stop with a
reason code, never a low score. Every feature value comes from a deterministic
source; a model may explain a score but never supply an input to one.
"""

from .deal_score import DealScore, GateResult, FeatureValue, score_deal
from .buyer_liquidity import (
    BuyBoxCell,
    LiquidityCell,
    LiquiditySnapshot,
    VerifiedBuyer,
    compute_liquidity,
    buyer_performance_score,
    buyer_pool_for_offer,
    cell_for_property,
)

__all__ = [
    "DealScore", "GateResult", "FeatureValue", "score_deal",
    "BuyBoxCell", "LiquidityCell", "LiquiditySnapshot", "VerifiedBuyer",
    "compute_liquidity", "buyer_performance_score",
    "buyer_pool_for_offer", "cell_for_property",
]
