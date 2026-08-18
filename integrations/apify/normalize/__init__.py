"""Per-Actor field vocabularies.

One module per promoted Actor, each declaring only the paths that Actor actually
produces. The registry below is the single place that maps an Actor ID to its
vocabulary.

The rule this package exists to enforce is in `README.md`: **no generic best-guess
mapper.** A shared path list that tries every vendor's field names against every
vendor's output looks harmless while the names happen to agree, and it silently
mis-maps the moment one of them reuses a name for something else. Redfin's
`status` and Zillow's `homeStatus` are not the same vocabulary just because both
describe a listing.

The practical consequence: when an Actor changes shape, its own required paths stop
resolving, the contract test sees it, and the batch quarantines. Under a shared map
another vendor's path can quietly supply a plausible value instead, and nothing
fires.
"""
from __future__ import annotations

from typing import Mapping

from . import homes, redfin, zillow

# actor_id -> module. Adding an Actor means adding a module, not widening a list.
VOCABULARIES = {
    redfin.ACTOR_ID: redfin,
    homes.ACTOR_ID: homes,
    zillow.ACTOR_ID: zillow,
}


def field_paths_for(actor_id: str) -> Mapping[str, tuple[str, ...]]:
    """The declared vocabulary for one Actor.

    Raises KeyError for an unregistered Actor; the caller turns that into an
    AdapterError. An Actor with no declared vocabulary has no approved adapter, and
    guessing one is the failure mode this package prevents.
    """
    return VOCABULARIES[actor_id].FIELD_PATHS


def source_name_for(actor_id: str) -> str:
    return VOCABULARIES[actor_id].SOURCE_NAME


def registered_actor_ids() -> frozenset[str]:
    return frozenset(VOCABULARIES)


__all__ = [
    "VOCABULARIES", "field_paths_for", "source_name_for", "registered_actor_ids",
    "redfin", "homes", "zillow",
]
