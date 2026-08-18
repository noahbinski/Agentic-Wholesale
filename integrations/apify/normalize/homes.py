"""Homes.com listing Actor — field vocabulary.

**Unverified.** These paths have not been confirmed against an approved schema
snapshot, because this Actor is production-disabled and no bakeoff has run. They
are a starting point for the snapshot review, not an approved contract.

Kept deliberately narrow. An unverified vocabulary that guesses widely produces
confident-looking records from a source nobody has inspected, which is worse than
producing none: a missing field raises a warning an operator can see, and a wrong
field does not.
"""
from __future__ import annotations

ACTOR_ID = "xas1WwMuduwEYiZob"
SOURCE_NAME = "homes"

FIELD_PATHS: dict[str, tuple[str, ...]] = {
    "source_url": ("listingUrl", "url"),
    "source_listing_id": ("listingId",),
    "source_status": ("listingStatus",),
    "source_price": ("listPrice",),
    "address_line_1": ("address.addressLine1", "addressLine1"),
    "city": ("address.city",),
    "state_code": ("address.stateCode",),
    "postal_code": ("address.postalCode",),
    "latitude": ("coordinates.latitude",),
    "longitude": ("coordinates.longitude",),
    "bedrooms": ("propertyInfo.bedrooms",),
    "bathrooms": ("propertyInfo.bathrooms",),
    "living_area_sqft": ("propertyInfo.sqft",),
    "lot_area_sqft": ("propertyInfo.lotSizeValue",),
    "year_built": ("propertyInfo.yearBuilt",),
    "property_type_source": ("propertyInfo.propertyType",),
    "listed_at": ("listingDate",),
    "sold_at": ("dateSold",),
}
