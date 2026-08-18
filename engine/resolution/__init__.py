"""Address normalization and entity resolution.

Turning many source records into one canonical property without losing what any
individual source said.
"""

from .address import NormalizedAddress, normalize_address, address_key
from .entity_resolution import (
    Candidate,
    Cluster,
    MergeDecision,
    resolve,
    normalize_property_type,
    normalize_listing_status,
)

__all__ = [
    "NormalizedAddress", "normalize_address", "address_key",
    "Candidate", "Cluster", "MergeDecision", "resolve",
    "normalize_property_type", "normalize_listing_status",
]
