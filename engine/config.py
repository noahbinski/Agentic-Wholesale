"""Layer 3 configuration loading.

Configuration is data, never code. It is loaded once, cached, and never mutated
in place. A stage records the exact versions it consumed so a decision can be
replayed against the configuration that produced it.

Absent is never permissive: a missing required policy value is a block, not
"no restriction."
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
from typing import Any, Mapping

import yaml

from .errors import ConfigError, R


# --- Workspace root ---------------------------------------------------------

_ROOT_MARKERS = ("CLAUDE.md", "CONTEXT.md", "_config")


def _discover_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if all((candidate / marker).exists() for marker in _ROOT_MARKERS):
            return candidate
    raise ConfigError(
        R.POLICY_PACK_MISSING,
        "cannot locate the workspace root; expected CLAUDE.md, CONTEXT.md and _config/",
        searched_from=str(start),
    )


def workspace_root() -> Path:
    """Root of the workspace. Override with WHOLESALE_OS_ROOT for tests."""
    override = os.getenv("WHOLESALE_OS_ROOT")
    if override:
        root = Path(override).resolve()
        if not root.is_dir():
            raise ConfigError(R.POLICY_PACK_MISSING, f"WHOLESALE_OS_ROOT {root} is not a directory")
        return root
    return _discover_root(Path(__file__).resolve().parent)


# --- Loading ----------------------------------------------------------------

def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ConfigError(R.POLICY_PACK_MISSING, f"configuration file not found: {path}") from exc


@lru_cache(maxsize=64)
def load_yaml(relative_path: str) -> dict[str, Any]:
    """Load and cache a YAML configuration file relative to the workspace root."""
    path = workspace_root() / relative_path
    try:
        data = yaml.safe_load(_read(path))
    except yaml.YAMLError as exc:
        raise ConfigError(R.POLICY_PACK_MISSING, f"malformed YAML in {relative_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(R.POLICY_PACK_MISSING, f"{relative_path} must contain a mapping at the top level")
    return data


@lru_cache(maxsize=64)
def load_json(relative_path: str) -> dict[str, Any]:
    path = workspace_root() / relative_path
    try:
        return json.loads(_read(path))
    except json.JSONDecodeError as exc:
        raise ConfigError(R.POLICY_PACK_MISSING, f"malformed JSON in {relative_path}: {exc}") from exc


def clear_cache() -> None:
    """Drop cached configuration. Used by tests; never in a running stage."""
    load_yaml.cache_clear()
    load_json.cache_clear()
    config_version.cache_clear()


# --- Named accessors --------------------------------------------------------
# One function per canonical file, so a typo in a path fails in one place.

def target_market() -> dict[str, Any]:
    return load_yaml("_config/market/target_market.yaml")

def selection_criteria() -> dict[str, Any]:
    return load_yaml("_config/market/selection_criteria.yaml")

def actors() -> dict[str, Any]:
    return load_yaml("_config/apify/actors.yaml")

def runtime_policy() -> dict[str, Any]:
    return load_yaml("_config/apify/runtime_policy.yaml")

def source_risk_profiles() -> dict[str, Any]:
    return load_yaml("_config/apify/source_risk_profiles.yaml")

def source_registry() -> dict[str, Any]:
    return load_yaml("_config/data_sources/registry.yaml")

def comp_policy() -> dict[str, Any]:
    return load_yaml("_config/underwriting/comp_policy.yaml")

def repair_model() -> dict[str, Any]:
    return load_yaml("_config/underwriting/repair_model.yaml")

def exit_models() -> dict[str, Any]:
    return load_yaml("_config/underwriting/exit_models.yaml")

def offer_model() -> dict[str, Any]:
    return load_yaml("_config/underwriting/offer_model.yaml")

def transaction_costs() -> dict[str, Any]:
    return load_yaml("_config/underwriting/transaction_costs.yaml")

def deal_score_model() -> dict[str, Any]:
    return load_yaml("_config/scoring/deal_score_model.yaml")

def buyer_liquidity_model() -> dict[str, Any]:
    return load_yaml("_config/scoring/buyer_liquidity_model.yaml")

def signal_taxonomy() -> dict[str, Any]:
    return load_yaml("_config/signals/signal_taxonomy.yaml")

def buy_box_spec() -> dict[str, Any]:
    return load_yaml("_config/buyers/buy_box_spec.yaml")

def buyer_performance_scoring() -> dict[str, Any]:
    return load_yaml("_config/buyers/performance_scoring.yaml")

def contract_field_map() -> dict[str, Any]:
    return load_yaml("_config/contracts/field_map.yaml")

def deal_terms() -> dict[str, Any]:
    return load_yaml("_config/contracts/deal_terms.yaml")

def disclosure_matrix() -> dict[str, Any]:
    return load_yaml("_config/contracts/disclosure_matrix.yaml")

def property_types() -> dict[str, Any]:
    return load_yaml("shared/taxonomies/property_types.yaml")

def listing_status_map() -> dict[str, Any]:
    return load_yaml("shared/taxonomies/listing_status_map.yaml")

def tool_allowlist() -> dict[str, Any]:
    return load_yaml("orchestration/tool_allowlist.yaml")


@lru_cache(maxsize=64)
def config_version(relative_path: str) -> str:
    """`<path>@<version>` for recording in an artifact's version list."""
    data = load_yaml(relative_path)
    return f"{relative_path}@{data.get('version', 'UNVERSIONED')}"


def versions(*relative_paths: str) -> list[str]:
    """Version strings for every configuration a stage consumed."""
    return [config_version(p) for p in relative_paths]


# --- Hashing ----------------------------------------------------------------

def canonical_json(value: Any) -> str:
    """Deterministic JSON. Same input, same bytes, on every platform."""
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_of(value: Any) -> str:
    if isinstance(value, (bytes, bytearray)):
        return sha256(bytes(value)).hexdigest()
    if isinstance(value, str):
        return sha256(value.encode("utf-8")).hexdigest()
    return sha256(canonical_json(value).encode("utf-8")).hexdigest()


def configuration_hash(relative_path: str) -> str:
    """Hash of a configuration file's parsed content, not its bytes.

    Reformatting or re-commenting a file does not invalidate an activation;
    changing a value does.
    """
    return sha256_of(load_yaml(relative_path))


# --- Freshness --------------------------------------------------------------

def _as_date(value: Any) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


@dataclass(frozen=True)
class Freshness:
    """Result of a review-date check. `missing` is a block, not a pass."""

    fresh: bool
    missing: bool
    review_by: date | None
    days_remaining: int | None

    @property
    def blocked(self) -> bool:
        return self.missing or not self.fresh


def check_review_date(value: Any, *, as_of: date | None = None) -> Freshness:
    """A blank or unparseable review date blocks. Absence is never permission."""
    as_of = as_of or datetime.now(timezone.utc).date()
    review_by = _as_date(value)
    if review_by is None:
        return Freshness(fresh=False, missing=True, review_by=None, days_remaining=None)
    remaining = (review_by - as_of).days
    return Freshness(fresh=remaining >= 0, missing=False, review_by=review_by, days_remaining=remaining)


# --- Safe lookup ------------------------------------------------------------

_MISSING = object()


def require(mapping: Mapping[str, Any], path: str, *, source: str) -> Any:
    """Fetch a dotted path, raising ConfigError when absent or null.

    Used for values whose absence must stop the stage rather than default.
    """
    current: Any = mapping
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            raise ConfigError(
                R.POLICY_PACK_MISSING,
                f"required configuration {path!r} is missing from {source}",
                path=path, source=source,
            )
        current = current[part]
    if current is None:
        raise ConfigError(
            R.POLICY_PACK_MISSING,
            f"required configuration {path!r} is null in {source}; absent is not permissive",
            path=path, source=source,
        )
    return current


def optional(mapping: Mapping[str, Any], path: str, default: Any = None) -> Any:
    current: Any = mapping
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return default
        current = current[part]
    return default if current is None else current
