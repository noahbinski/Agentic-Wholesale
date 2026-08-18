"""US address normalization.

Deterministic and conservative. Where a component cannot be parsed confidently,
it is left null with a reason rather than guessed — a wrong unit number merges
two apartments into one property, which corrupts everything downstream.

This is not a CASS-certified standardizer. Production should add one for
deliverability; this module produces the stable matching key.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

# --- Vocabulary -------------------------------------------------------------

DIRECTIONALS = {
    "north": "N", "n": "N", "south": "S", "s": "S", "east": "E", "e": "E",
    "west": "W", "w": "W", "northeast": "NE", "ne": "NE", "northwest": "NW",
    "nw": "NW", "southeast": "SE", "se": "SE", "southwest": "SW", "sw": "SW",
}

STREET_SUFFIXES = {
    "street": "ST", "st": "ST", "avenue": "AVE", "ave": "AVE", "av": "AVE",
    "boulevard": "BLVD", "blvd": "BLVD", "road": "RD", "rd": "RD",
    "drive": "DR", "dr": "DR", "lane": "LN", "ln": "LN", "court": "CT", "ct": "CT",
    "circle": "CIR", "cir": "CIR", "place": "PL", "pl": "PL", "terrace": "TER",
    "ter": "TER", "trail": "TRL", "trl": "TRL", "parkway": "PKWY", "pkwy": "PKWY",
    "highway": "HWY", "hwy": "HWY", "way": "WAY", "loop": "LOOP", "path": "PATH",
    "pike": "PIKE", "plaza": "PLZ", "plz": "PLZ", "square": "SQ", "sq": "SQ",
    "run": "RUN", "row": "ROW", "bend": "BND", "crossing": "XING", "xing": "XING",
    "cove": "CV", "cv": "CV", "point": "PT", "pt": "PT", "ridge": "RDG", "rdg": "RDG",
    "creek": "CRK", "crk": "CRK", "manor": "MNR", "mnr": "MNR", "gardens": "GDNS",
    "green": "GRN", "grove": "GRV", "grv": "GRV", "hill": "HL", "hills": "HLS",
    "island": "IS", "junction": "JCT", "knoll": "KNL", "landing": "LNDG",
    "meadows": "MDWS", "mount": "MT", "park": "PARK", "pass": "PASS",
    "spring": "SPG", "station": "STA", "summit": "SMT", "valley": "VLY",
    "view": "VW", "village": "VLG", "walk": "WALK", "expressway": "EXPY",
    "freeway": "FWY", "turnpike": "TPKE", "extension": "EXT",
}

UNIT_DESIGNATORS = {
    "apt": "APT", "apartment": "APT", "unit": "UNIT", "ste": "STE", "suite": "STE",
    "bldg": "BLDG", "building": "BLDG", "fl": "FL", "floor": "FL", "rm": "RM",
    "room": "RM", "lot": "LOT", "trlr": "TRLR", "trailer": "TRLR", "spc": "SPC",
    "space": "SPC", "ph": "PH", "penthouse": "PH", "#": "UNIT", "no": "UNIT",
}

_UNIT_RE = re.compile(
    r"(?:^|[\s,])(?P<designator>#|apt|apartment|unit|ste|suite|bldg|building|fl|floor|"
    r"rm|room|lot|trlr|trailer|spc|space|ph|penthouse|no)\.?\s*(?P<number>[A-Za-z0-9\-]+)\s*$",
    re.IGNORECASE,
)
_PO_BOX_RE = re.compile(r"^\s*(p\.?\s*o\.?\s*box|post\s+office\s+box)\s+(\w+)", re.IGNORECASE)
_ZIP_RE = re.compile(r"^(?P<zip5>\d{5})(?:[-\s]?(?P<plus4>\d{4}))?$")


@dataclass
class NormalizedAddress:
    line_1: str | None = None
    unit_designator: str | None = None
    unit_number: str | None = None
    city: str | None = None
    county: str | None = None
    state_code: str | None = None
    postal_code: str | None = None
    postal_code_plus4: str | None = None
    is_po_box: bool = False
    normalization_version: str = "address-normalizer@1.0.0"
    warnings: list[str] = field(default_factory=list)
    raw: str | None = None

    @property
    def usable_for_matching(self) -> bool:
        """A key needs at least a street line and one geographic anchor."""
        return bool(self.line_1) and bool(self.postal_code or (self.city and self.state_code))

    def to_dict(self) -> dict[str, Any]:
        return {
            "normalized_line_1": self.line_1,
            "unit_designator": self.unit_designator,
            "unit_number": self.unit_number,
            "city": self.city,
            "county": self.county,
            "state_code": self.state_code,
            "postal_code": self.postal_code,
            "postal_code_plus4": self.postal_code_plus4,
            "is_po_box": self.is_po_box,
            "normalization_version": self.normalization_version,
            "warnings": list(self.warnings),
        }


def _clean(value: str | None) -> str:
    if not value:
        return ""
    text = value.replace(" ", " ")
    text = re.sub(r"[.,]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _token(word: str) -> str:
    lowered = word.lower().strip("-")
    if lowered in DIRECTIONALS:
        return DIRECTIONALS[lowered]
    if lowered in STREET_SUFFIXES:
        return STREET_SUFFIXES[lowered]
    return word.upper()


def _normalize_zip(value: str | None) -> tuple[str | None, str | None, list[str]]:
    text = _clean(value)
    if not text:
        return None, None, []
    match = _ZIP_RE.match(text)
    if not match:
        digits = re.sub(r"\D", "", text)
        if len(digits) == 5:
            return digits, None, []
        if len(digits) == 9:
            return digits[:5], digits[5:], []
        return None, None, ["POSTAL_CODE_UNPARSEABLE"]
    return match.group("zip5"), match.group("plus4"), []


def normalize_address(
    line_1: str | None,
    *,
    city: str | None = None,
    state_code: str | None = None,
    postal_code: str | None = None,
    county: str | None = None,
    unit: str | None = None,
) -> NormalizedAddress:
    """Normalize into stable, comparable components.

    Unparseable components become null with a warning. Nothing is invented.
    """
    raw = " ".join(filter(None, [line_1, unit, city, state_code, postal_code]))
    result = NormalizedAddress(raw=raw or None)

    zip5, plus4, zip_warnings = _normalize_zip(postal_code)
    result.postal_code = zip5
    result.postal_code_plus4 = plus4
    result.warnings.extend(zip_warnings)

    state = _clean(state_code).upper()
    if state and len(state) == 2 and state.isalpha():
        result.state_code = state
    elif state:
        result.warnings.append("STATE_CODE_UNPARSEABLE")

    result.city = _clean(city).upper() or None
    result.county = _clean(county).upper() or None

    street = _clean(line_1)
    if not street:
        result.warnings.append("MISSING_STREET_LINE")
        return result

    po_box = _PO_BOX_RE.match(street)
    if po_box:
        result.is_po_box = True
        result.line_1 = f"PO BOX {po_box.group(2).upper()}"
        result.warnings.append("PO_BOX_NOT_A_PROPERTY_ADDRESS")
        return result

    # Explicit unit argument wins over one embedded in the street line.
    explicit_unit = _clean(unit)
    if explicit_unit:
        parts = explicit_unit.split()
        if len(parts) >= 2 and parts[0].lower().strip("#.") in UNIT_DESIGNATORS:
            result.unit_designator = UNIT_DESIGNATORS[parts[0].lower().strip("#.")]
            result.unit_number = " ".join(parts[1:]).upper()
        else:
            result.unit_designator = "UNIT"
            result.unit_number = explicit_unit.upper().lstrip("#")
    else:
        embedded = _UNIT_RE.search(street)
        if embedded:
            designator = embedded.group("designator").lower().strip(".")
            result.unit_designator = UNIT_DESIGNATORS.get(designator, "UNIT")
            result.unit_number = embedded.group("number").upper()
            street = street[: embedded.start()].strip()

    tokens = [_token(t) for t in street.split() if t]
    result.line_1 = " ".join(tokens) or None
    if result.line_1 and not re.match(r"^\d", result.line_1):
        result.warnings.append("NO_LEADING_HOUSE_NUMBER")
    return result


def _geographic_anchor(address: NormalizedAddress) -> str | None:
    """A postal code, or a complete city-and-state pair. Nothing partial.

    Both keys go through here so they cannot disagree about what counts as an
    anchor. `street_block_key` previously built its own and rejected only the
    exact string "None|None", so a city with no state produced
    "123 MAIN ST|SPRINGFIELD|None" — and there is a Springfield in roughly thirty
    states, every one of them colliding on that key.
    """
    if address.postal_code:
        return address.postal_code
    if address.city and address.state_code:
        return f"{address.city}|{address.state_code}"
    return None


def address_key(address: NormalizedAddress) -> str | None:
    """Deterministic blocking key for candidate generation.

    Deliberately includes the unit: two units at one street address are two
    properties, and merging them is the failure this key exists to prevent.
    """
    if not address.usable_for_matching:
        return None
    anchor = _geographic_anchor(address)
    if anchor is None:
        return None
    unit = f"|{address.unit_designator or ''}{address.unit_number or ''}" if address.unit_number else ""
    return f"{address.line_1}|{anchor}{unit}"


def street_block_key(address: NormalizedAddress) -> str | None:
    """Unit-insensitive key, for finding candidates that may be the same building.

    Used to *propose* review, never to merge. Two records sharing this key but
    differing on unit are held, not joined.
    """
    if not address.line_1:
        return None
    anchor = _geographic_anchor(address)
    if anchor is None:
        return None
    return f"{address.line_1}|{anchor}"


def normalize_apn(apn: str | None, *, county_fips: str | None = None) -> str | None:
    """Strip formatting from a parcel number.

    APNs are not globally unique — the same string can exist in two counties —
    so the county prefix is included when known.
    """
    if not apn:
        return None
    cleaned = re.sub(r"[^A-Za-z0-9]", "", str(apn)).upper()
    if not cleaned:
        return None
    return f"{county_fips}:{cleaned}" if county_fips else cleaned
