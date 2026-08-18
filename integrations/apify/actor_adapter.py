"""Explicit Apify Actor adapters for Stage 01.

The adapter layer is intentionally conservative. Actor output shapes can change, so
this module extracts only a small set of preliminary fields, preserves the complete
raw item by immutable reference elsewhere, and emits warnings rather than silently
inventing a mapping. No output from this module is verified title, ownership, sale,
or contact evidence.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from hashlib import sha256
from typing import Any, Iterable, Mapping
import json

import normalize


class AdapterError(RuntimeError):
    """Raised when an Actor is unsupported or its output violates the contract."""


@dataclass
class CanonicalListingCandidate:
    source_record_id: str
    source_id: str
    actor_id: str
    apify_run_id: str
    dataset_id: str
    market_id: str
    fetched_at: str
    source_url: str | None = None
    source_listing_id: str | None = None
    source_status: str | None = None
    source_price: float | None = None
    source_currency: str = "USD"
    address_line_1: str | None = None
    city: str | None = None
    state_code: str | None = None
    postal_code: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    bedrooms: float | None = None
    bathrooms: float | None = None
    living_area_sqft: float | None = None
    lot_area_sqft: float | None = None
    year_built: int | None = None
    property_type_source: str | None = None
    listed_at: str | None = None
    sold_at: str | None = None
    preliminary_only: bool = True
    verification_state: str = "UNVERIFIED_SOURCE_CANDIDATE"
    warnings: list[str] = field(default_factory=list)
    evidence_paths: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _get(item: Mapping[str, Any], *paths: str) -> tuple[Any, str | None]:
    """Return the first non-empty value and the exact source path used."""
    for path in paths:
        current: Any = item
        ok = True
        for part in path.split('.'):
            if isinstance(current, Mapping) and part in current:
                current = current[part]
            else:
                ok = False
                break
        if ok and current not in (None, "", [], {}):
            return current, path
    return None, None


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = ''.join(ch for ch in value if ch.isdigit() or ch in '.-')
        try:
            return float(cleaned) if cleaned else None
        except ValueError:
            return None
    return None


def _integer(value: Any) -> int | None:
    number = _number(value)
    return int(number) if number is not None else None


def _stable_source_record_id(actor_id: str, run_id: str, item: Mapping[str, Any]) -> str:
    body = json.dumps(item, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return f"src_{sha256(actor_id.encode() + b':' + run_id.encode() + b':' + body).hexdigest()[:32]}"


def schema_fingerprint(items: Iterable[Mapping[str, Any]]) -> str:
    """Fingerprint recursively observed field paths and value kinds."""
    observed: set[tuple[str, str]] = set()

    def walk(value: Any, path: str) -> None:
        if isinstance(value, Mapping):
            observed.add((path or "$", "object"))
            for key, child in value.items():
                walk(child, f"{path}.{key}" if path else str(key))
        elif isinstance(value, list):
            observed.add((path or "$", "array"))
            for child in value[:5]:
                walk(child, f"{path}[]")
        else:
            observed.add((path or "$", type(value).__name__))

    for item in items:
        walk(item, "")
    encoded = json.dumps(sorted(observed), separators=(",", ":")).encode()
    return sha256(encoded).hexdigest()


def _adapt_common(
    item: Mapping[str, Any], *, source_id: str, actor_id: str, run_id: str,
    dataset_id: str, market_id: str, fetched_at: str, candidate_paths: Mapping[str, tuple[str, ...]]
) -> CanonicalListingCandidate:
    values: dict[str, Any] = {}
    evidence_paths: dict[str, str] = {}
    for target, paths in candidate_paths.items():
        value, source_path = _get(item, *paths)
        values[target] = value
        if source_path:
            evidence_paths[target] = source_path

    required_present = any(values.get(k) not in (None, "") for k in ("source_url", "source_listing_id", "address_line_1"))
    if not required_present:
        raise AdapterError("Item has no source URL, source listing ID, or address candidate")

    warnings: list[str] = []
    if not values.get("source_url"):
        warnings.append("MISSING_SOURCE_URL")
    if not values.get("address_line_1"):
        warnings.append("MISSING_STREET_ADDRESS")
    if values.get("source_price") is None:
        warnings.append("MISSING_SOURCE_PRICE")

    return CanonicalListingCandidate(
        source_record_id=_stable_source_record_id(actor_id, run_id, item),
        source_id=source_id,
        actor_id=actor_id,
        apify_run_id=run_id,
        dataset_id=dataset_id,
        market_id=market_id,
        fetched_at=fetched_at,
        source_url=str(values["source_url"]) if values.get("source_url") else None,
        source_listing_id=str(values["source_listing_id"]) if values.get("source_listing_id") else None,
        source_status=str(values["source_status"]) if values.get("source_status") else None,
        source_price=_number(values.get("source_price")),
        address_line_1=str(values["address_line_1"]) if values.get("address_line_1") else None,
        city=str(values["city"]) if values.get("city") else None,
        state_code=str(values["state_code"]) if values.get("state_code") else None,
        postal_code=str(values["postal_code"]) if values.get("postal_code") else None,
        latitude=_number(values.get("latitude")),
        longitude=_number(values.get("longitude")),
        bedrooms=_number(values.get("bedrooms")),
        bathrooms=_number(values.get("bathrooms")),
        living_area_sqft=_number(values.get("living_area_sqft")),
        lot_area_sqft=_number(values.get("lot_area_sqft")),
        year_built=_integer(values.get("year_built")),
        property_type_source=str(values["property_type_source"]) if values.get("property_type_source") else None,
        listed_at=str(values["listed_at"]) if values.get("listed_at") else None,
        sold_at=str(values["sold_at"]) if values.get("sold_at") else None,
        warnings=warnings,
        evidence_paths=evidence_paths,
    )


def adapt_item(actor_id: str, item: Mapping[str, Any], **context: Any) -> CanonicalListingCandidate:
    """Adapt one raw item using only the Actor's own declared field vocabulary.

    There is deliberately no shared fallback path list. An earlier version tried
    every vendor's field names against every vendor's output, which reads as
    tolerant and behaves as a silent mis-mapper: the day one source reuses another's
    field name for a different meaning, the wrong value lands in a canonical record
    with no warning and full provenance pointing at the wrong path.

    An Actor with no registered vocabulary has no approved adapter. Guessing one
    here is exactly the shortcut `normalize/README.md` prohibits.
    """
    try:
        paths = normalize.field_paths_for(actor_id)
    except KeyError:
        raise AdapterError(f"Actor {actor_id!r} has no approved adapter") from None
    return _adapt_common(item=item, candidate_paths=paths, actor_id=actor_id, **context)


def supported_actor_ids() -> frozenset[str]:
    return normalize.registered_actor_ids()
