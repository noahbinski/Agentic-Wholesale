"""Zillow listing Actor — field vocabulary.

Zillow output nests most property detail under `hdpData.homeInfo`, with a smaller
set promoted to the top level. Both are listed because the Actor genuinely emits
both shapes depending on the search endpoint; order matters, and the flatter
top-level value wins when present.

`zpid` is the listing identity. It is not interchangeable with Redfin's
`propertyId` — the same physical property has a different ID at each source, and
reconciling them is Stage 02's job, not this module's.

**Unverified.** These paths have not been confirmed against an approved schema
snapshot, because this Actor is production-disabled and no bakeoff has run. They
are a starting point for the snapshot review, not an approved contract.
"""
from __future__ import annotations

ACTOR_ID = "X46xKaa20oUA1fRiP"
SOURCE_NAME = "zillow"

FIELD_PATHS: dict[str, tuple[str, ...]] = {
    "source_url": ("detailUrl", "hdpData.homeInfo.url"),
    "source_listing_id": ("zpid", "hdpData.homeInfo.zpid"),
    "source_status": ("homeStatus", "hdpData.homeInfo.homeStatus"),
    "source_price": ("price", "hdpData.homeInfo.price"),
    "address_line_1": ("addressStreet", "hdpData.homeInfo.streetAddress"),
    "city": ("addressCity", "hdpData.homeInfo.city"),
    "state_code": ("addressState", "hdpData.homeInfo.state"),
    "postal_code": ("addressZipcode", "hdpData.homeInfo.zipcode"),
    "latitude": ("latLong.latitude", "hdpData.homeInfo.latitude"),
    "longitude": ("latLong.longitude", "hdpData.homeInfo.longitude"),
    "bedrooms": ("beds", "hdpData.homeInfo.bedrooms"),
    "bathrooms": ("baths", "hdpData.homeInfo.bathrooms"),
    "living_area_sqft": ("area", "hdpData.homeInfo.livingArea"),
    "lot_area_sqft": ("hdpData.homeInfo.lotAreaValue",),
    "year_built": ("hdpData.homeInfo.yearBuilt",),
    "property_type_source": ("hdpData.homeInfo.homeType",),
    "listed_at": ("hdpData.homeInfo.datePriceChanged",),
    "sold_at": ("hdpData.homeInfo.dateSold",),
}
