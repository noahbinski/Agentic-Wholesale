"""Static guard against a second canonical home for a business value.

The application may format, sort, and label. It may not carry a discount factor,
a fee floor, a comp radius, a repair multiplier, a scoring weight, a buyer depth
threshold, an earnest-money figure, or a reason-code definition of its own.

The check is deliberately blunt: it scans application source for numeric literals
and vocabulary in business-shaped contexts. Presentation values - spacing, page
size, timeouts, HTTP status codes - are allowed and enumerated.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

SERVICE_ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = SERVICE_ROOT / "app"
WEB_ROOT = SERVICE_ROOT.parents[1] / "apps" / "web"

# Names that would indicate a business constant living in application code.
FORBIDDEN_NAME_PATTERN = re.compile(
    r"\b("
    r"discount_factor|DISCOUNT_FACTOR|"
    r"minimum_fee|MINIMUM_FEE|fee_floor|FEE_FLOOR|"
    r"comp_radius|COMP_RADIUS|comp_sale_window|COMP_SALE_WINDOW|"
    r"repair_multiplier|REPAIR_MULTIPLIER|cost_per_sqft|COST_PER_SQFT|"
    r"score_weight|SCORE_WEIGHT|scoring_weights|SCORING_WEIGHTS|"
    r"buyer_depth|BUYER_DEPTH|min_verified_buyers|MIN_VERIFIED_BUYERS|"
    r"earnest_money_max|EARNEST_MONEY_MAX|deposit_percent|DEPOSIT_PERCENT|"
    r"max_adjustment|MAX_ADJUSTMENT|dispersion_ceiling|DISPERSION_CEILING"
    r")\b"
)

# Presentation and protocol constants that are legitimately application-owned.
ALLOWED_CONTEXT = re.compile(
    r"(timeout|TIMEOUT|_MINUTES|_SECONDS|status_code|maxsize|limit|ge=|le=|"
    r"min_length|max_age|port|PORT|indent|width|sha256|len\(|\[:|\[0\]|version)",
)


def _sources(root: Path, suffixes: tuple[str, ...]) -> list[Path]:
    """Application source only.

    Test files are excluded deliberately: a guard that lists the forbidden names
    in order to search for them would otherwise report itself.
    """
    if not root.exists():
        return []
    excluded = {"node_modules", ".next", "__pycache__", "tests", "test"}
    return [
        path
        for path in root.rglob("*")
        if path.suffix in suffixes and not excluded.intersection(path.parts)
    ]


def test_no_business_constant_names_in_application_python():
    offenders: list[str] = []
    for path in _sources(APP_ROOT, (".py",)):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if FORBIDDEN_NAME_PATTERN.search(line):
                offenders.append(f"{path.relative_to(SERVICE_ROOT)}:{number}: {line.strip()}")
    assert not offenders, "business constants must come from canonical config:\n" + "\n".join(offenders)


def test_no_business_constant_names_in_web_source():
    offenders: list[str] = []
    for path in _sources(WEB_ROOT, (".ts", ".tsx")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if FORBIDDEN_NAME_PATTERN.search(line):
                offenders.append(f"{path}:{number}: {line.strip()}")
    assert not offenders, "business constants must come from the API:\n" + "\n".join(offenders)


def test_reason_codes_are_not_hardcoded_as_a_list_in_the_web_app():
    """A handwritten frontend reason-code list is the drift this forbids."""
    pattern = re.compile(r"['\"][A-Z][A-Z0-9_]+\.[A-Z0-9_]+['\"]")
    offenders: list[str] = []
    for path in _sources(WEB_ROOT, (".ts", ".tsx")):
        text = path.read_text(encoding="utf-8")
        matches = pattern.findall(text)
        # A handful of codes named in a test fixture or a comment is fine; a
        # transcribed registry is not.
        if len(set(matches)) > 6:
            offenders.append(f"{path}: {len(set(matches))} reason codes literal in source")
    assert not offenders, "\n".join(offenders)


def test_percentage_and_currency_literals_are_absent_from_web_source():
    """Catches a pasted threshold like 0.7 * arv or 70_000 in a component."""
    suspicious = re.compile(r"=\s*0\.\d{2,}\s*[;,)]|\b\d{5,}\s*[;,)]")
    offenders: list[str] = []
    for path in _sources(WEB_ROOT, (".ts", ".tsx")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if suspicious.search(line) and not ALLOWED_CONTEXT.search(line):
                offenders.append(f"{path}:{number}: {line.strip()}")
    assert not offenders, "possible business constant in presentation code:\n" + "\n".join(offenders)


@pytest.mark.parametrize(
    "forbidden",
    [
        "def calculate_offer",
        "def compute_arv",
        "def score_deal",
        "def estimate_repairs",
    ],
)
def test_application_defines_no_calculation_functions(forbidden):
    for path in _sources(APP_ROOT, (".py",)):
        text = path.read_text(encoding="utf-8")
        assert forbidden not in text, f"{path} defines a calculation the engine owns"
