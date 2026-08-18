"""Market activation gate.

Nothing runs against an unapproved, expired, or hash-mismatched market. This is
the first check in every stage from 01 onward, and there is no configuration
that skips it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any, Mapping, Sequence

from .. import config
from ..errors import R


@dataclass(frozen=True)
class MarketGateResult:
    passed: bool
    reason_codes: tuple[str, ...] = ()
    detail: tuple[str, ...] = ()
    configuration_hash: str | None = None
    checked_at: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "reason_codes": list(self.reason_codes),
            "detail": list(self.detail),
            "configuration_hash": self.configuration_hash,
            "checked_at": self.checked_at,
        }


@dataclass
class _Accumulator:
    codes: list[str] = field(default_factory=list)
    detail: list[str] = field(default_factory=list)

    def fail(self, code: str, message: str) -> None:
        self.codes.append(code)
        self.detail.append(message)


def check_market(
    market: Mapping[str, Any] | None = None,
    *,
    activation_configuration_hash: str | None = None,
    required_purpose: str | None = None,
    property_geography: Mapping[str, Any] | None = None,
    as_of: date | None = None,
) -> MarketGateResult:
    """Validate that the activated market permits the requested work.

    `activation_configuration_hash` is the hash recorded in the signed activation
    record. When supplied, the live configuration must hash to the same value —
    an edited configuration file does not silently take effect.
    """
    as_of = as_of or datetime.now(timezone.utc).date()
    market = market if market is not None else config.target_market()
    acc = _Accumulator()

    # --- Status -------------------------------------------------------------
    status = market.get("status")
    if status != "APPROVED":
        acc.fail(R.MARKET_NOT_ACTIVATED, f"market status is {status!r}, not APPROVED")

    # --- Configuration hash -------------------------------------------------
    live_hash = config.sha256_of(market)
    if activation_configuration_hash and live_hash != activation_configuration_hash:
        acc.fail(
            R.CONFIGURATION_HASH_MISMATCH,
            "live configuration hash does not match the activation record",
        )

    # --- Legal and closing dependencies ------------------------------------
    legal = market.get("legal_and_closing") or {}
    unresolved = legal.get("unresolved_questions") or []
    if unresolved:
        acc.fail(
            R.COUNSEL_CERTIFICATION_MISSING,
            f"{len(unresolved)} unresolved legal question(s): {', '.join(map(str, unresolved[:3]))}",
        )
    if legal.get("counsel_required_before_activation") and not legal.get("counsel_certification_id"):
        acc.fail(R.COUNSEL_CERTIFICATION_MISSING, "counsel certification is required and absent")
    if legal.get("title_or_closing_partner_required") and not legal.get("title_partner_id"):
        acc.fail(R.NO_TITLE_PARTNER, "a title or closing partner is required and absent")

    # A market cannot run on an exit its closing partner has not confirmed.
    strategy = market.get("strategy") or {}
    primary_exit = strategy.get("primary_exit")
    if primary_exit == "ASSIGNMENT" and legal.get("assignment_supported") is not True:
        acc.fail(R.NO_TITLE_PARTNER, "primary exit is ASSIGNMENT but assignment support is not confirmed")
    if primary_exit == "DOUBLE_CLOSE" and legal.get("double_close_supported") is not True:
        acc.fail(R.NO_TITLE_PARTNER, "primary exit is DOUBLE_CLOSE but double-close support is not confirmed")

    # --- Operator credentials ----------------------------------------------
    posture = market.get("operator_posture") or {}
    if posture.get("wholesaler_registration_required") is True:
        if posture.get("wholesaler_registration_status") != "ACTIVE":
            acc.fail(
                R.CREDENTIAL_MISSING,
                f"registration required; status is {posture.get('wholesaler_registration_status')!r}",
            )
    elif posture.get("wholesaler_registration_required") is None:
        # Unresolved is a block. Absence of an answer is not an answer.
        acc.fail(R.POLICY_PACK_MISSING, "registration requirement is unresolved")

    # --- Source terms freshness --------------------------------------------
    sources = market.get("sources") or {}
    review_days = sources.get("source_terms_review_days")
    research_as_of = market.get("research_as_of")
    if review_days and research_as_of:
        freshness = config.check_review_date(research_as_of)
        if freshness.review_by and (as_of - freshness.review_by).days > int(review_days):
            acc.fail(R.TERMS_REVIEW_EXPIRED, "source terms review is older than the configured window")

    # --- Purpose scope ------------------------------------------------------
    if required_purpose:
        enabled_actors = [a for a in (sources.get("actors") or []) if a.get("enabled")]
        if not enabled_actors:
            acc.fail(R.PURPOSE_NOT_APPROVED, f"no enabled source supports purpose {required_purpose!r}")

    # --- Geography ----------------------------------------------------------
    if property_geography is not None:
        geo_codes = _check_geography(market, property_geography)
        for code, message in geo_codes:
            acc.fail(code, message)

    return MarketGateResult(
        passed=not acc.codes,
        reason_codes=tuple(acc.codes),
        detail=tuple(acc.detail),
        configuration_hash=live_hash,
        checked_at=datetime.now(timezone.utc).isoformat(),
    )


def _check_geography(
    market: Mapping[str, Any], geography: Mapping[str, Any]
) -> list[tuple[str, str]]:
    """Containment check against the approved footprint.

    Exclusions are evaluated before inclusions: an excluded area inside an
    included county is still excluded.
    """
    failures: list[tuple[str, str]] = []
    scope = market.get("market") or {}

    state = (geography.get("state_code") or "").upper()
    county = (geography.get("county") or "").strip().lower()
    city = (geography.get("city") or "").strip().lower()
    postal = (geography.get("postal_code") or "").strip()

    approved_state = (scope.get("state_code") or "").upper()
    if approved_state:
        if not state:
            # City and county names are not unique across states — there is a
            # Springfield in roughly thirty of them. Skipping this check when the
            # state is missing let an out-of-market property match the footprint on
            # a colliding city name alone.
            failures.append((
                R.GEOGRAPHY_OUT_OF_SCOPE,
                f"property declares no state; containment in {approved_state} cannot be established",
            ))
        elif state != approved_state:
            failures.append((
                R.GEOGRAPHY_OUT_OF_SCOPE,
                f"state {state} is outside the approved market {approved_state}",
            ))

    excluded = {str(x).strip().lower() for x in (scope.get("excluded_areas") or [])}
    for label, value in (("county", county), ("city", city), ("zip", postal.lower())):
        if value and value in excluded:
            failures.append((R.GEOGRAPHY_OUT_OF_SCOPE, f"{label} {value!r} is explicitly excluded"))

    zips = {str(z).strip() for z in (scope.get("zip_codes") or [])}
    counties = {str(c).strip().lower() for c in (scope.get("counties") or [])}
    cities = {str(c).strip().lower() for c in (scope.get("cities") or [])}

    # A footprint that names nothing includes nothing. Empty is not "everywhere".
    if not (zips or counties or cities):
        failures.append((R.GEOGRAPHY_OUT_OF_SCOPE, "the approved footprint names no counties, cities, or ZIPs"))
        return failures

    inside = (
        (postal and postal in zips)
        or (county and county in counties)
        or (city and city in cities)
    )
    if not inside:
        failures.append((
            R.GEOGRAPHY_OUT_OF_SCOPE,
            f"property ({city or '?'}, {county or '?'}, {postal or '?'}) is not inside the approved footprint",
        ))
    return failures


def check_asset_scope(
    property_type: str | None,
    *,
    market: Mapping[str, Any] | None = None,
    price: float | None = None,
) -> MarketGateResult:
    """Validate a property against the market's asset scope."""
    market = market if market is not None else config.target_market()
    scope = market.get("asset_scope") or {}
    acc = _Accumulator()

    excluded = set(scope.get("excluded_property_types") or [])
    allowed = set(scope.get("allowed_property_types") or [])

    if property_type is None or property_type == "UNKNOWN":
        acc.fail(R.PROPERTY_TYPE_EXCLUDED, "property type is unknown; unknown is never in scope")
    else:
        if property_type in excluded:
            acc.fail(R.PROPERTY_TYPE_EXCLUDED, f"{property_type} is explicitly excluded")
        elif allowed and property_type not in allowed:
            acc.fail(R.PROPERTY_TYPE_EXCLUDED, f"{property_type} is not in the allowed property types")
        elif not allowed:
            acc.fail(R.PROPERTY_TYPE_EXCLUDED, "the market configuration names no allowed property types")

    if price is not None:
        strategy = market.get("strategy") or {}
        low = strategy.get("target_contract_price_min")
        high = strategy.get("target_contract_price_max")
        if low is not None and price < float(low):
            acc.fail(R.PROPERTY_TYPE_EXCLUDED, f"price {price} is below the target band minimum {low}")
        if high is not None and price > float(high):
            acc.fail(R.PROPERTY_TYPE_EXCLUDED, f"price {price} is above the target band maximum {high}")

    return MarketGateResult(
        passed=not acc.codes,
        reason_codes=tuple(acc.codes),
        detail=tuple(acc.detail),
        checked_at=datetime.now(timezone.utc).isoformat(),
    )


def blocking_summary(*results: MarketGateResult) -> Sequence[str]:
    """Every reason code across several gate results, in order."""
    codes: list[str] = []
    for result in results:
        codes.extend(result.reason_codes)
    return tuple(codes)
