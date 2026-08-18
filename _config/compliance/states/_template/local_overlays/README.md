# Local Overlays

State-level compliance does not establish county, municipal, MLS, or brokerage compliance. This folder records every local rule that differs from the state baseline in the activated footprint.

## One file per jurisdiction

```
local_overlays/
  county_<COUNTY>.md
  city_<CITY>.md
  mls_<MLS_NAME>.md
  brokerage_<NAME>.md
```

## What each file must resolve

**County**
- Recording requirements, fees, and turn time
- Transfer tax and any local excise
- Additional required disclosures or filings
- Foreclosure and tax-sale procedure differences
- Probate court practice affecting authority
- Assessor and recorder data terms of use

**City / municipality**
- Business license or solicitation permit for door-knocking, signage, or mail
- Rental registration, inspection, or certificate-of-occupancy requirements
- Point-of-sale inspection or escrow requirements
- Vacant-property registration and fees
- Code-enforcement liens and their transfer on sale
- Historic district or overlay review affecting rehab scope
- Sign ordinances affecting bandit signs and yard signs
- Rent control, just-cause eviction, or tenant-protection rules affecting occupied purchases
- Tenant right of first refusal or notice requirements on sale

**MLS / brokerage**
- Terms governing use, storage, and redisplay of MLS-originated data
- Photograph and remark copyright and licensing
- Restrictions on contacting listing agents or sellers of listed properties
- Rules on advertising a listed property or a contract on one
- Procuring-cause and commission implications of direct contact
- Consequences for the cooperating brokerage of an assignment

**Tenant protections** — where the footprint includes occupied properties, these often bind harder than state law and can invalidate an underwriting assumption about vacancy or timeline.

## Precedence

The **most protective** rule wins. A local rule is never relaxed by the state baseline; the state baseline is never relaxed by the federal baseline. Where two local rules conflict, escalate to counsel rather than choosing.

## Runtime effect

Overlays load with the market pack and bind at the geography level. A property in a ZIP or municipality with an unresolved overlay is out of scope until the overlay is completed — it does not silently fall back to the state baseline.

## Completion

Every county, city, and MLS in the activated footprint needs a file, or a written counsel determination that no overlay applies. `UNRESOLVED` blocks activation for that geography, not for the whole market — but a footprint with unresolved sub-geographies must exclude them in `target_market.yaml:market.excluded_areas`.
