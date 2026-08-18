"""Redfin listing Actor — field vocabulary.

Derived from the approved schema snapshot and the sample in
`tests/fixtures/apify/redfin_active/`. Paths this Actor does not emit are absent
on purpose: a path listed here that never resolves is dead weight, and a path
borrowed from another vendor is a silent mis-map waiting to happen.

Address arrives nested under `address`. Price may be null on off-market items,
which the contract's `max_null_rate` bounds rather than forbids.
"""
from __future__ import annotations

ACTOR_ID = "4jJYDiYfxmj89iQh2"
SOURCE_NAME = "redfin"

FIELD_PATHS: dict[str, tuple[str, ...]] = {
    "source_url": ("url",),
    "source_listing_id": ("propertyId",),
    "source_status": ("status",),
    "source_price": ("price",),
    "address_line_1": ("address.streetAddress",),
    "city": ("address.city",),
    "state_code": ("address.state",),
    "postal_code": ("address.zipcode",),
    "latitude": ("latitude",),
    "longitude": ("longitude",),
    "bedrooms": ("beds",),
    "bathrooms": ("baths",),
    "living_area_sqft": ("sqft",),
    "lot_area_sqft": ("lotSize",),
    "year_built": ("yearBuilt",),
    "property_type_source": ("propertyType",),
    "listed_at": ("listedDate",),
    "sold_at": ("soldDate",),
}
