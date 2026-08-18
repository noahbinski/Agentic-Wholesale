"""Entity resolution.

Many source records become one canonical property — without losing what any
individual source said, and without merging two things that are not the same.

Two rules govern:
  * No irreversible merge below the auto-merge threshold. Ambiguity is held for
    review, not resolved by preference.
  * Source-specific status, price, timestamp, URL, and identifier survive intact.
    A canonical view is derived from them; it never replaces them.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterable, Mapping, Sequence

from .. import config
from ..errors import R
from .address import NormalizedAddress, address_key, normalize_address, normalize_apn, street_block_key

RESOLUTION_VERSION = "entity-resolution@1.1.0"

AUTO_MERGE_MIN_SCORE = 0.92
REVIEW_MIN_SCORE = 0.70


@dataclass
class Candidate:
    """One source record, ready for matching."""

    source_record_id: str
    source_id: str
    address: NormalizedAddress
    apn: str | None = None
    source_listing_id: str | None = None
    source_url: str | None = None
    source_status_raw: str | None = None
    source_price: float | None = None
    source_price_kind: str | None = None
    source_observed_at: str | None = None
    fetched_at: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    property_type_raw: str | None = None
    living_area_sqft: float | None = None
    bedrooms: float | None = None
    year_built: int | None = None
    evidence_tier: str | None = None
    permitted_use_decision: str = "ALLOW"

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> "Candidate":
        address = normalize_address(
            record.get("address_line_1"),
            city=record.get("city"),
            state_code=record.get("state_code"),
            postal_code=record.get("postal_code"),
            county=record.get("county"),
            unit=record.get("unit"),
        )
        return cls(
            source_record_id=str(record["source_record_id"]),
            source_id=str(record.get("source_id", "unknown")),
            address=address,
            apn=normalize_apn(record.get("apn"), county_fips=record.get("county_fips")),
            source_listing_id=record.get("source_listing_id"),
            source_url=record.get("source_url"),
            source_status_raw=record.get("source_status"),
            source_price=record.get("source_price"),
            source_price_kind=record.get("source_price_kind"),
            source_observed_at=record.get("source_observed_at"),
            fetched_at=record.get("fetched_at"),
            latitude=record.get("latitude"),
            longitude=record.get("longitude"),
            property_type_raw=record.get("property_type_source"),
            living_area_sqft=record.get("living_area_sqft"),
            bedrooms=record.get("bedrooms"),
            year_built=record.get("year_built"),
            permitted_use_decision=record.get("permitted_use_decision", "ALLOW"),
        )


@dataclass
class MergeDecision:
    decision: str  # AUTO_MERGED | HELD_FOR_REVIEW | NOT_MERGED
    match_score: float
    match_basis: list[str] = field(default_factory=list)
    feature_scores: dict[str, float] = field(default_factory=dict)
    reason_codes: list[str] = field(default_factory=list)
    reversible: bool = True


@dataclass
class Cluster:
    cluster_id: str
    members: list[Candidate]
    decision: MergeDecision
    blocking_key: str | None = None
    conflicts: list[dict[str, Any]] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)

    @property
    def source_record_ids(self) -> list[str]:
        return [m.source_record_id for m in self.members]

    def to_dict(self) -> dict[str, Any]:
        return {
            "cluster_id": self.cluster_id,
            "decision": self.decision.decision,
            "member_source_record_ids": self.source_record_ids,
            "match_score": self.decision.match_score,
            "match_basis": self.decision.match_basis,
            "feature_scores": self.decision.feature_scores,
            "blocking_key": self.blocking_key,
            "conflicts": self.conflicts,
            "flags": self.flags,
            "reason_codes": self.decision.reason_codes,
            "reversible": self.decision.reversible,
        }


# --- Similarity -------------------------------------------------------------

def _numeric_similarity(a: float | None, b: float | None, tolerance_percent: float) -> float | None:
    """Similarity of two measurements, decaying monotonically with their difference.

    Two piecewise segments, joined at the tolerance so the curve is continuous:
    inside tolerance it decays 1.0 → 0.7, beyond it decays 0.7 → 0.0 at a total
    mismatch.

    The continuity matters. An earlier version used an unrelated formula on each
    side, which put a jump *upward* at the join: a 9.5% difference scored 0.715
    while a 10.7% difference scored 0.893, so the less similar pair looked more
    alike. That discontinuity sat exactly where the auto-merge threshold decides,
    and it pushed the wrong way.
    """
    if a is None or b is None:
        return None
    denominator = max(abs(a), abs(b))
    if denominator == 0:
        return 1.0

    delta_percent = abs(a - b) / denominator * 100
    tolerance_percent = max(float(tolerance_percent), 1e-9)

    if delta_percent <= tolerance_percent:
        return 1.0 - 0.3 * (delta_percent / tolerance_percent)

    span = 100.0 - tolerance_percent
    if span <= 0:
        return 0.0
    beyond = (delta_percent - tolerance_percent) / span
    return max(0.0, 0.7 * (1.0 - beyond))


def _haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    from math import asin, cos, radians, sin, sqrt

    r = 3958.7613
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * r * asin(sqrt(a))


def score_pair(left: Candidate, right: Candidate) -> MergeDecision:
    """Score two candidates as the same property.

    Deterministic identifiers short-circuit. Everything else accumulates, and a
    unit-number conflict caps the score below auto-merge no matter what else agrees.
    """
    basis: list[str] = []
    features: dict[str, float] = {}
    reasons: list[str] = []

    # Deterministic: same normalized APN.
    if left.apn and right.apn and left.apn == right.apn:
        basis.append("EXACT_APN" if ":" in left.apn else "NORMALIZED_APN")
        features["apn"] = 1.0
        return MergeDecision(decision="AUTO_MERGED", match_score=1.0, match_basis=basis,
                             feature_scores=features, reversible=False)

    # Deterministic: same source and same listing id.
    if (left.source_id == right.source_id and left.source_listing_id
            and left.source_listing_id == right.source_listing_id):
        basis.append("SOURCE_LISTING_ID")
        features["listing_id"] = 1.0
        return MergeDecision(decision="AUTO_MERGED", match_score=1.0, match_basis=basis,
                             feature_scores=features, reversible=False)

    left_key = address_key(left.address)
    right_key = address_key(right.address)
    if left_key and right_key and left_key == right_key:
        basis.append("EXACT_NORMALIZED_ADDRESS")
        features["address"] = 1.0
        score = 0.95
    else:
        left_block = street_block_key(left.address)
        right_block = street_block_key(right.address)
        if left_block and right_block and left_block == right_block:
            basis.append("ADDRESS_PLUS_UNIT")
            features["street"] = 1.0
            score = 0.60
        else:
            features["street"] = 0.0
            score = 0.0

    # A unit conflict is decisive: two apartments are two properties.
    unit_conflict = (
        left.address.unit_number is not None
        and right.address.unit_number is not None
        and left.address.unit_number != right.address.unit_number
    )
    if unit_conflict:
        reasons.append(R.MERGE_BELOW_THRESHOLD)
        return MergeDecision(decision="NOT_MERGED", match_score=0.0,
                             match_basis=basis, feature_scores=features, reason_codes=reasons)

    # One side has a unit and the other does not: possibly the same building,
    # possibly a data gap. Held, never merged automatically.
    unit_asymmetry = (left.address.unit_number is None) != (right.address.unit_number is None)

    if left.latitude and left.longitude and right.latitude and right.longitude:
        distance = _haversine_miles(left.latitude, left.longitude, right.latitude, right.longitude)
        features["geo_miles"] = round(distance, 5)
        if distance <= 0.02:
            score += 0.05
            if "GEO_PROXIMITY_PLUS_ATTRIBUTES" not in basis:
                basis.append("GEO_PROXIMITY_PLUS_ATTRIBUTES")
        elif distance > 0.25:
            score -= 0.30

    area = _numeric_similarity(left.living_area_sqft, right.living_area_sqft, tolerance_percent=10)
    if area is not None:
        features["living_area"] = round(area, 4)
        score += 0.03 * area - 0.05 * (1 - area)

    if left.year_built and right.year_built:
        same_year = 1.0 if left.year_built == right.year_built else 0.0
        features["year_built"] = same_year
        score += 0.02 if same_year else -0.10

    if left.bedrooms is not None and right.bedrooms is not None:
        same_beds = 1.0 if left.bedrooms == right.bedrooms else 0.0
        features["bedrooms"] = same_beds
        score += 0.01 if same_beds else -0.05

    score = max(0.0, min(1.0, score))
    if not basis:
        basis.append("PROBABILISTIC")

    if unit_asymmetry:
        score = min(score, REVIEW_MIN_SCORE + 0.15)
        reasons.append(R.MERGE_BELOW_THRESHOLD)
        return MergeDecision(decision="HELD_FOR_REVIEW", match_score=round(score, 4),
                             match_basis=basis, feature_scores=features, reason_codes=reasons)

    if score >= AUTO_MERGE_MIN_SCORE:
        decision = "AUTO_MERGED"
    elif score >= REVIEW_MIN_SCORE:
        decision = "HELD_FOR_REVIEW"
        reasons.append(R.MERGE_BELOW_THRESHOLD)
    else:
        decision = "NOT_MERGED"

    return MergeDecision(
        decision=decision,
        match_score=round(score, 4),
        match_basis=basis,
        feature_scores=features,
        reason_codes=reasons,
        reversible=score < AUTO_MERGE_MIN_SCORE,
    )


# --- Clustering -------------------------------------------------------------

def _blocking_keys(candidate: Candidate) -> list[str]:
    keys: list[str] = []
    if candidate.apn:
        keys.append(f"apn:{candidate.apn}")
    key = address_key(candidate.address)
    if key:
        keys.append(f"addr:{key}")
    block = street_block_key(candidate.address)
    if block:
        keys.append(f"blk:{block}")
    if candidate.source_listing_id:
        keys.append(f"lst:{candidate.source_id}:{candidate.source_listing_id}")
    return keys


def resolve(candidates: Sequence[Candidate]) -> list[Cluster]:
    """Group candidates into clusters with a recorded decision for each.

    A cluster is only auto-merged when every pairwise decision inside it is
    AUTO_MERGED. One held pair holds the whole cluster: partial confidence is
    not a licence to merge the confident subset and quietly drop the rest.
    """
    if not candidates:
        return []

    # Block, then compare only within blocks. O(n) blocks, small groups.
    blocks: dict[str, list[int]] = {}
    for index, candidate in enumerate(candidates):
        for key in _blocking_keys(candidate):
            blocks.setdefault(key, []).append(index)

    parent = list(range(len(candidates)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int) -> None:
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)

    pair_decisions: dict[tuple[int, int], MergeDecision] = {}
    for indices in blocks.values():
        if len(indices) < 2:
            continue
        for a_pos in range(len(indices)):
            for b_pos in range(a_pos + 1, len(indices)):
                i, j = indices[a_pos], indices[b_pos]
                pair = (min(i, j), max(i, j))
                if pair in pair_decisions:
                    continue
                decision = score_pair(candidates[i], candidates[j])
                pair_decisions[pair] = decision
                if decision.decision in ("AUTO_MERGED", "HELD_FOR_REVIEW"):
                    union(i, j)

    groups: dict[int, list[int]] = {}
    for index in range(len(candidates)):
        groups.setdefault(find(index), []).append(index)

    clusters: list[Cluster] = []
    for root, indices in sorted(groups.items()):
        members = [candidates[i] for i in indices]
        relevant = [
            d for (i, j), d in pair_decisions.items()
            if i in indices and j in indices
        ]
        if not relevant:
            decision = MergeDecision(decision="AUTO_MERGED", match_score=1.0,
                                     match_basis=["SINGLE_RECORD"], reversible=False)
        elif all(d.decision == "AUTO_MERGED" for d in relevant):
            decision = MergeDecision(
                decision="AUTO_MERGED",
                match_score=round(min(d.match_score for d in relevant), 4),
                match_basis=sorted({b for d in relevant for b in d.match_basis}),
                feature_scores=relevant[0].feature_scores,
                reversible=False,
            )
        else:
            worst = min(relevant, key=lambda d: d.match_score)
            decision = MergeDecision(
                decision="HELD_FOR_REVIEW",
                match_score=worst.match_score,
                match_basis=sorted({b for d in relevant for b in d.match_basis}),
                feature_scores=worst.feature_scores,
                reason_codes=[R.MERGE_BELOW_THRESHOLD],
                reversible=True,
            )

        cluster = Cluster(
            cluster_id=f"clu_{config.sha256_of(sorted(m.source_record_id for m in members))[:16]}",
            members=members,
            decision=decision,
            blocking_key=next(iter(_blocking_keys(members[0])), None),
        )
        cluster.conflicts = detect_conflicts(members)
        cluster.flags = detect_flags(members)
        if any(c.get("material") for c in cluster.conflicts) and decision.decision == "AUTO_MERGED":
            # Identity is confident but a material fact disagrees. Merge stands;
            # the conflict is surfaced for review rather than silently resolved.
            cluster.decision.reason_codes.append(R.SOURCE_CONFLICT_UNRESOLVED)
        clusters.append(cluster)

    return clusters


MATERIAL_CONFLICT_FIELDS = {"living_area_sqft", "year_built", "property_type", "bedrooms"}


def detect_conflicts(members: Sequence[Candidate]) -> list[dict[str, Any]]:
    """Surface cross-source disagreement. Never resolve it by preference."""
    conflicts: list[dict[str, Any]] = []

    def collect(field_name: str, getter) -> None:
        seen: dict[Any, list[str]] = {}
        for member in members:
            value = getter(member)
            if value is None:
                continue
            seen.setdefault(value, []).append(member.source_record_id)
        if len(seen) > 1:
            conflicts.append({
                "field": field_name,
                "values": [
                    {"value": value, "source_record_ids": ids}
                    for value, ids in sorted(seen.items(), key=lambda kv: str(kv[0]))
                ],
                "material": field_name in MATERIAL_CONFLICT_FIELDS,
            })

    collect("living_area_sqft", lambda m: m.living_area_sqft)
    collect("year_built", lambda m: m.year_built)
    collect("bedrooms", lambda m: m.bedrooms)
    collect("property_type", lambda m: normalize_property_type(m.property_type_raw, m.source_id)[0])
    collect("source_status", lambda m: normalize_listing_status(m.source_status_raw, m.source_id)[0])
    return conflicts


def detect_flags(members: Sequence[Candidate]) -> list[str]:
    flags: list[str] = []
    if any(m.address.unit_number for m in members):
        flags.append("POSSIBLE_MULTI_UNIT")
    types = {normalize_property_type(m.property_type_raw, m.source_id)[0] for m in members}
    if "SMALL_MULTIFAMILY_AMBIGUOUS" in types:
        flags.append("POSSIBLE_MULTI_UNIT")
    if "MANUFACTURED_AMBIGUOUS" in types:
        flags.append("POSSIBLE_MOBILE_HOME")
    if "CONDO" in types:
        flags.append("POSSIBLE_CONDO")
    if None in types and len(types) > 1:
        flags.append("AMBIGUOUS_PROPERTY_TYPE")
    if any(m.address.warnings for m in members):
        flags.append("GEOCODE_LOW_PRECISION")
    return sorted(set(flags))


# --- Vocabulary mapping -----------------------------------------------------

def normalize_property_type(raw: str | None, source_id: str | None = None) -> tuple[str | None, str | None]:
    """Map a source property-type string to the canonical vocabulary.

    Returns (canonical_value, reason). An unmapped value returns (None, reason)
    and the raw value is preserved by the caller. Nothing is guessed.
    """
    if not raw:
        return None, "MISSING_SOURCE_VALUE"
    taxonomy = config.property_types()
    key = str(raw).strip().lower()

    mappings = taxonomy.get("source_mappings") or {}
    adapter = _adapter_name(source_id)
    if adapter and adapter in mappings and key in mappings[adapter]:
        return mappings[adapter][key], None

    for table in mappings.values():
        if key in table:
            return table[key], None

    canonical = str(raw).strip().upper().replace(" ", "_")
    if canonical in (taxonomy.get("canonical_types") or {}):
        return canonical, None
    return None, "UNMAPPED_SOURCE_VALUE"


def normalize_listing_status(raw: str | None, source_id: str | None = None) -> tuple[str, str | None]:
    """Map a source status string to the canonical vocabulary.

    Unmapped resolves to UNKNOWN with a reason. The raw value is always preserved
    by the caller in the source assertion.
    """
    if not raw:
        return "UNKNOWN", "MISSING_SOURCE_VALUE"
    taxonomy = config.listing_status_map()
    key = str(raw).strip().lower()

    mappings = taxonomy.get("source_mappings") or {}
    adapter = _adapter_name(source_id)
    if adapter and adapter in mappings and key in mappings[adapter]:
        return mappings[adapter][key], None

    for table in mappings.values():
        if key in table:
            return table[key], None

    canonical = str(raw).strip().upper().replace(" ", "_").replace("-", "_")
    if canonical in (taxonomy.get("canonical_statuses") or {}):
        return canonical, None
    return "UNKNOWN", "UNMAPPED_SOURCE_VALUE"


def _adapter_name(source_id: str | None) -> str | None:
    if not source_id:
        return None
    for name in ("redfin", "zillow", "homes"):
        if name in source_id.lower():
            return name
    return None


def canonical_listing_view(members: Sequence[Candidate]) -> dict[str, Any]:
    """Derive a display view by precedence. Never replaces source assertions."""
    taxonomy = config.listing_status_map()
    tie_break = (taxonomy.get("precedence") or {}).get("tie_break_order") or []

    def tier_rank(candidate: Candidate) -> int:
        # Lower is better. Unknown tiers sort last.
        for index, label in enumerate(tie_break):
            if label.split("_", 1)[-1].lower() in (candidate.source_id or "").lower():
                return index
        return len(tie_break)

    def observed(candidate: Candidate) -> datetime:
        for value in (candidate.source_observed_at, candidate.fetched_at):
            if value:
                try:
                    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
                except ValueError:
                    continue
        return datetime.min

    ranked = sorted(members, key=lambda c: (-observed(c).timestamp() if observed(c) != datetime.min else 0, tier_rank(c)))
    freshest = ranked[0] if ranked else None

    statuses = {normalize_listing_status(m.source_status_raw, m.source_id)[0] for m in members}
    statuses.discard("UNKNOWN")
    prices = {m.source_price for m in members if m.source_price is not None}

    return {
        "status": normalize_listing_status(freshest.source_status_raw, freshest.source_id)[0] if freshest else "UNKNOWN",
        "status_as_of": freshest.source_observed_at or freshest.fetched_at if freshest else None,
        "list_price": freshest.source_price if freshest else None,
        "precedence_rule": "FRESHEST_TIMESTAMP_THEN_TIER",
        "status_conflict_present": len(statuses) > 1,
        "price_conflict_present": len(prices) > 1,
    }
