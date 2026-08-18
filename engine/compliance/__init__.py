"""Contact eligibility.

Produces signed, expiring decisions. This package has no send capability, so it
cannot act on its own output — which is the point.
"""

from .eligibility import (
    ContactContext,
    EligibilityDecision,
    evaluate_eligibility,
    verify_at_send_time,
)

__all__ = [
    "ContactContext", "EligibilityDecision",
    "evaluate_eligibility", "verify_at_send_time",
]
