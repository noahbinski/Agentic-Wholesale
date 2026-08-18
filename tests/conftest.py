"""Shared test fixtures.

Tests run against the real workspace configuration, not a mock. A test that
passes against a fabricated config proves nothing about the system that ships.
Where a test needs different values it overrides them explicitly.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine import config  # noqa: E402


@pytest.fixture(scope="session")
def workspace_root() -> Path:
    return ROOT


@pytest.fixture(autouse=True)
def _clear_config_cache():
    """Configuration is cached for speed; tests must not leak state between cases."""
    config.clear_cache()
    yield
    config.clear_cache()


@pytest.fixture
def today() -> date:
    return date(2026, 8, 15)


@pytest.fixture
def now() -> datetime:
    return datetime(2026, 8, 15, 14, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="session")
def golden_deals() -> dict:
    """The counsel-review scenario set from the blueprint's evaluation section."""
    path = ROOT / "tests" / "fixtures" / "golden_deals" / "scenarios.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def approved_market() -> dict:
    """A minimal market configuration that passes the activation gate.

    Deliberately constructed here rather than shipped in _config, because the
    shipped target_market.yaml must stay unactivated.
    """
    return {
        "version": "1.0",
        "status": "APPROVED",
        "research_as_of": "2026-08-01",
        "market": {
            "country": "US",
            "state_code": "TX",
            "state_name": "Texas",
            "metro_name": "Test Metro",
            "counties": ["Dallas"],
            "cities": ["Dallas"],
            "zip_codes": ["75201", "75202"],
            "excluded_areas": ["75999"],
            "timezone": "America/Chicago",
        },
        "operator_posture": {
            "acts_as_principal_buyer": True,
            "real_estate_license_status": "UNLICENSED",
            "wholesaler_registration_required": False,
            "wholesaler_registration_status": "NOT_REQUIRED",
        },
        "asset_scope": {
            "residential_property_class": "1-4 unit residential",
            "allowed_property_types": ["SFR_DETACHED", "SFR_ATTACHED"],
            "excluded_property_types": ["COOP", "MANUFACTURED_CHATTEL"],
            "occupancy_profiles": ["VACANT"],
            "condition_profiles": ["COSMETIC", "MODERATE", "HEAVY"],
        },
        "strategy": {
            "acquisition_lane": "ON_MARKET",
            "primary_exit": "ASSIGNMENT",
            "fallback_exit": "DOUBLE_CLOSE",
            "buyer_archetypes": ["FLIP"],
            "target_contract_price_min": 80000,
            "target_contract_price_max": 300000,
        },
        "underwriting": {},
        "buyer_liquidity": {},
        "sources": {
            "production_run_mode": "ASYNC_API_WITH_WEBHOOK_OR_POLL",
            "operator_discovery_mode": "SCOPED_APIFY_MCP",
            "actors": [{"actor_id": "4jJYDiYfxmj89iQh2", "role": "ACTIVE_DISCOVERY",
                        "source_risk_tier": "C", "enabled": True}],
            "schema_drift_policy": "QUARANTINE_AND_REVIEW",
            "source_terms_review_days": 30,
        },
        "legal_and_closing": {
            "counsel_required_before_activation": True,
            "counsel_certification_id": "cert_001",
            "title_or_closing_partner_required": True,
            "title_partner_id": "title_001",
            "assignment_supported": True,
            "double_close_supported": True,
            "unresolved_questions": [],
        },
        "outreach": {},
        "operations": {},
        "pilot": {"duration_days": 30, "success_criteria": ["x"], "kill_criteria": ["y"]},
        "expansion": {},
    }
