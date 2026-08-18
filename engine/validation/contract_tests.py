"""Actor contract tests.

Establishes what an Actor's output must look like, then fails the whole batch
when it changes. A field disappearance, type change, nested-path change, or
material enum expansion quarantines — the raw dataset is still archived, but
nothing silently passes into underwriting.

Partial promotion is not offered. Half a batch that survived a schema change is
half a batch of unknown provenance.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Any, Iterable, Mapping, Sequence

from .. import config
from ..errors import R

CONTRACT_TEST_VERSION = "contract-tests@1.0.0"


def schema_fingerprint(items: Iterable[Mapping[str, Any]], *, sample_limit: int = 5) -> str:
    """Hash of the recursively observed field paths and value kinds.

    Matches integrations/apify/actor_adapter.py:schema_fingerprint so the two
    agree on what "the same schema" means.
    """
    observed: set[tuple[str, str]] = set()

    def walk(value: Any, path: str) -> None:
        if isinstance(value, Mapping):
            observed.add((path or "$", "object"))
            for key, child in value.items():
                walk(child, f"{path}.{key}" if path else str(key))
        elif isinstance(value, list):
            observed.add((path or "$", "array"))
            for child in value[:sample_limit]:
                walk(child, f"{path}[]")
        else:
            observed.add((path or "$", type(value).__name__))

    for item in items:
        walk(item, "")
    return sha256(json.dumps(sorted(observed), separators=(",", ":")).encode()).hexdigest()


def observed_paths(items: Iterable[Mapping[str, Any]]) -> dict[str, set[str]]:
    """Path → set of observed Python type names."""
    paths: dict[str, set[str]] = {}

    def walk(value: Any, path: str) -> None:
        if isinstance(value, Mapping):
            for key, child in value.items():
                walk(child, f"{path}.{key}" if path else str(key))
        elif isinstance(value, list):
            paths.setdefault(path or "$", set()).add("array")
            for child in value[:5]:
                walk(child, f"{path}[]")
        else:
            paths.setdefault(path or "$", set()).add(type(value).__name__)

    for item in items:
        walk(item, "")
    return paths


@dataclass
class TestOutcome:
    test_id: str
    passed: bool
    reason_code: str | None = None
    detail: str | None = None
    observed: Any = None
    expected: Any = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "test_id": self.test_id,
            "passed": self.passed,
            "reason_code": self.reason_code,
            "detail": self.detail,
            "observed": self.observed,
            "expected": self.expected,
        }


@dataclass
class ContractTestReport:
    actor_id: str
    run_id: str
    passed: bool
    quarantined: bool
    outcomes: list[TestOutcome]
    observed_fingerprint: str
    approved_fingerprint: str | None
    item_count: int
    version: str = CONTRACT_TEST_VERSION
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def reason_codes(self) -> list[str]:
        return sorted({o.reason_code for o in self.outcomes if o.reason_code})

    def to_dict(self) -> dict[str, Any]:
        return {
            "actor_id": self.actor_id,
            "run_id": self.run_id,
            "passed": self.passed,
            "quarantined": self.quarantined,
            "status": "PASS" if self.passed else "QUARANTINED",
            "observed_fingerprint": self.observed_fingerprint,
            "approved_fingerprint": self.approved_fingerprint,
            "item_count": self.item_count,
            "outcomes": [o.to_dict() for o in self.outcomes],
            "reason_codes": self.reason_codes,
            "version": self.version,
            "created_at": self.created_at,
        }


@dataclass
class FieldContract:
    """The approved shape of one Actor's output."""

    required_paths: dict[str, set[str]] = field(default_factory=dict)  # path -> allowed type names
    optional_paths: dict[str, set[str]] = field(default_factory=dict)
    max_null_rate: dict[str, float] = field(default_factory=dict)
    max_duplicate_rate: float = 0.15
    max_out_of_market_rate: float = 0.10
    max_parse_error_rate: float = 0.05
    forbidden_paths: set[str] = field(default_factory=set)
    enum_values: dict[str, set[str]] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "FieldContract":
        return cls(
            required_paths={k: set(v) for k, v in (data.get("required_paths") or {}).items()},
            optional_paths={k: set(v) for k, v in (data.get("optional_paths") or {}).items()},
            max_null_rate={k: float(v) for k, v in (data.get("max_null_rate") or {}).items()},
            max_duplicate_rate=float(data.get("max_duplicate_rate", 0.15)),
            max_out_of_market_rate=float(data.get("max_out_of_market_rate", 0.10)),
            max_parse_error_rate=float(data.get("max_parse_error_rate", 0.05)),
            forbidden_paths=set(data.get("forbidden_paths") or ()),
            enum_values={k: set(v) for k, v in (data.get("enum_values") or {}).items()},
        )


def run_contract_tests(
    actor_id: str,
    run_id: str,
    items: Sequence[Mapping[str, Any]],
    contract: FieldContract,
    *,
    approved_fingerprint: str | None = None,
    provider_item_count: int | None = None,
    snapshot_item_count: int | None = None,
    snapshot_sha256: str | None = None,
    expected_sha256: str | None = None,
    out_of_market_count: int = 0,
    parse_error_count: int = 0,
) -> ContractTestReport:
    """Run the full suite. Any failure quarantines the entire batch."""
    outcomes: list[TestOutcome] = []
    observed = observed_paths(items)
    fingerprint = schema_fingerprint(items)
    count = len(items)

    # --- 1. Reconciliation --------------------------------------------------
    counts = [c for c in (provider_item_count, snapshot_item_count, count) if c is not None]
    if len(set(counts)) > 1:
        outcomes.append(TestOutcome(
            test_id="COUNT_RECONCILIATION", passed=False, reason_code=R.COUNT_MISMATCH,
            detail=f"provider={provider_item_count} snapshot={snapshot_item_count} parsed={count}",
        ))
    else:
        outcomes.append(TestOutcome(test_id="COUNT_RECONCILIATION", passed=True, observed=count))

    # --- 2. Snapshot integrity ---------------------------------------------
    if expected_sha256 is not None:
        matched = snapshot_sha256 == expected_sha256
        outcomes.append(TestOutcome(
            test_id="SNAPSHOT_HASH", passed=matched,
            reason_code=None if matched else R.HASH_VERIFICATION_FAILED,
            detail=None if matched else "raw snapshot hash does not verify",
        ))

    # --- 3. Fingerprint -----------------------------------------------------
    if approved_fingerprint is not None:
        matched = fingerprint == approved_fingerprint
        outcomes.append(TestOutcome(
            test_id="SCHEMA_FINGERPRINT", passed=matched,
            reason_code=None if matched else R.SCHEMA_DRIFT,
            detail=None if matched else "observed schema differs from the approved snapshot",
            observed=fingerprint, expected=approved_fingerprint,
        ))

    # --- 4. Required paths present, with expected types --------------------
    for path, allowed_types in sorted(contract.required_paths.items()):
        if path not in observed:
            outcomes.append(TestOutcome(
                test_id=f"REQUIRED_PATH:{path}", passed=False,
                reason_code=R.REQUIRED_FIELD_MISSING,
                detail=f"required path {path} is absent from every item",
            ))
            continue
        seen = observed[path] - {"NoneType"}
        unexpected = seen - allowed_types
        if unexpected:
            outcomes.append(TestOutcome(
                test_id=f"TYPE:{path}", passed=False, reason_code=R.TYPE_CHANGED,
                detail=f"{path} observed as {sorted(unexpected)}",
                observed=sorted(seen), expected=sorted(allowed_types),
            ))
        else:
            outcomes.append(TestOutcome(test_id=f"REQUIRED_PATH:{path}", passed=True))

    # --- 5. Forbidden paths absent -----------------------------------------
    for path in sorted(contract.forbidden_paths):
        present = path in observed
        outcomes.append(TestOutcome(
            test_id=f"FORBIDDEN_PATH:{path}", passed=not present,
            reason_code=None if not present else R.FIELD_NOT_ALLOWED,
            detail=None if not present else f"{path} must be dropped before canonical promotion",
        ))

    # --- 6. Null rates ------------------------------------------------------
    if count:
        for path, limit in sorted(contract.max_null_rate.items()):
            nulls = sum(1 for item in items if _resolve(item, path) in (None, "", [], {}))
            rate = nulls / count
            passed = rate <= limit
            outcomes.append(TestOutcome(
                test_id=f"NULL_RATE:{path}", passed=passed,
                reason_code=None if passed else R.NULL_RATE_EXCEEDED,
                detail=None if passed else f"{path} null rate {rate:.3f} exceeds {limit}",
                observed=round(rate, 4), expected=limit,
            ))

    # --- 7. Enum drift ------------------------------------------------------
    for path, allowed in sorted(contract.enum_values.items()):
        seen_values = {
            str(_resolve(item, path)) for item in items if _resolve(item, path) is not None
        }
        unexpected = seen_values - allowed
        passed = not unexpected
        outcomes.append(TestOutcome(
            test_id=f"ENUM:{path}", passed=passed,
            reason_code=None if passed else R.SCHEMA_DRIFT,
            detail=None if passed else f"{path} has unmapped values {sorted(unexpected)}",
            observed=sorted(unexpected), expected=sorted(allowed),
        ))

    # --- 8. Duplicates ------------------------------------------------------
    if count:
        keys = [_identity_key(item) for item in items]
        distinct = len({k for k in keys if k})
        duplicate_rate = 1 - (distinct / count) if count else 0.0
        passed = duplicate_rate <= contract.max_duplicate_rate
        outcomes.append(TestOutcome(
            test_id="DUPLICATE_RATE", passed=passed,
            reason_code=None if passed else R.DUPLICATE_RATE_EXCEEDED,
            detail=None if passed else f"duplicate rate {duplicate_rate:.3f} exceeds {contract.max_duplicate_rate}",
            observed=round(duplicate_rate, 4), expected=contract.max_duplicate_rate,
        ))

        leak_rate = out_of_market_count / count
        passed = leak_rate <= contract.max_out_of_market_rate
        outcomes.append(TestOutcome(
            test_id="OUT_OF_MARKET_RATE", passed=passed,
            reason_code=None if passed else R.OUT_OF_MARKET_LEAKAGE,
            detail=None if passed else f"out-of-market rate {leak_rate:.3f} exceeds {contract.max_out_of_market_rate}",
            observed=round(leak_rate, 4), expected=contract.max_out_of_market_rate,
        ))

        error_rate = parse_error_count / count
        passed = error_rate <= contract.max_parse_error_rate
        outcomes.append(TestOutcome(
            test_id="PARSE_ERROR_RATE", passed=passed,
            reason_code=None if passed else R.REQUIRED_FIELD_MISSING,
            detail=None if passed else f"parse error rate {error_rate:.3f} exceeds {contract.max_parse_error_rate}",
            observed=round(error_rate, 4), expected=contract.max_parse_error_rate,
        ))

    # --- 9. Non-empty -------------------------------------------------------
    if count == 0:
        outcomes.append(TestOutcome(
            test_id="NON_EMPTY", passed=False, reason_code=R.REQUIRED_FIELD_MISSING,
            detail="the run produced no items",
        ))

    passed = all(o.passed for o in outcomes)
    return ContractTestReport(
        actor_id=actor_id,
        run_id=run_id,
        passed=passed,
        quarantined=not passed,
        outcomes=outcomes,
        observed_fingerprint=fingerprint,
        approved_fingerprint=approved_fingerprint,
        item_count=count,
    )


def _resolve(item: Mapping[str, Any], path: str) -> Any:
    current: Any = item
    for part in path.split("."):
        if part.endswith("[]"):
            part = part[:-2]
            if not isinstance(current, Mapping) or part not in current:
                return None
            current = current[part]
            if not isinstance(current, list) or not current:
                return None
            current = current[0]
            continue
        if not isinstance(current, Mapping) or part not in current:
            return None
        current = current[part]
    return current


def _identity_key(item: Mapping[str, Any]) -> str | None:
    for path in ("zpid", "id", "listingId", "propertyId", "mlsId", "url", "detailUrl", "propertyUrl"):
        value = _resolve(item, path)
        if value not in (None, ""):
            return f"{path}:{value}"
    return None


def build_contract_from_sample(
    items: Sequence[Mapping[str, Any]],
    *,
    required_paths: Sequence[str],
    forbidden_paths: Sequence[str] = (),
    max_null_rate: Mapping[str, float] | None = None,
) -> FieldContract:
    """Derive a contract from an approved sample, for the bakeoff workflow.

    The output is a *proposal*. A human source owner reviews and approves it
    before it governs production.
    """
    observed = observed_paths(items)
    required = {
        path: (observed.get(path, set()) - {"NoneType"}) or {"str"}
        for path in required_paths
    }
    optional = {p: t for p, t in observed.items() if p not in required}
    return FieldContract(
        required_paths=required,
        optional_paths=optional,
        max_null_rate=dict(max_null_rate or {}),
        forbidden_paths=set(forbidden_paths),
    )
