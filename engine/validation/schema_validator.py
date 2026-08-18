"""JSON Schema validation for stage artifacts.

An artifact that fails its schema is a stage failure, not a warning. Validation
runs before an artifact is written, so a malformed output never reaches the next
stage or the canonical store.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .. import config
from ..errors import SchemaViolation

SCHEMA_DIR = "shared/schemas"


@dataclass
class ValidationResult:
    valid: bool
    schema_id: str
    errors: list[dict[str, Any]] = field(default_factory=list)

    def raise_for_status(self) -> None:
        if not self.valid:
            first = self.errors[0] if self.errors else {}
            raise SchemaViolation(
                "DATA_QUALITY.REQUIRED_FIELD_MISSING",
                f"{self.schema_id}: {first.get('message', 'validation failed')}",
                path=first.get("path"),
                error_count=len(self.errors),
            )

    def to_dict(self) -> dict[str, Any]:
        return {"valid": self.valid, "schema_id": self.schema_id, "errors": self.errors}


def schema_dir() -> Path:
    return config.workspace_root() / SCHEMA_DIR


def list_schemas() -> list[str]:
    return sorted(p.name for p in schema_dir().glob("*.schema.json"))


@lru_cache(maxsize=64)
def load_schema(schema_id: str) -> dict[str, Any]:
    path = schema_dir() / schema_id
    if not path.exists():
        raise SchemaViolation(
            "DATA_QUALITY.REQUIRED_FIELD_MISSING",
            f"schema {schema_id} not found in {SCHEMA_DIR}",
        )
    return json.loads(path.read_text(encoding="utf-8"))


def _validator(schema_id: str):
    """Build a validator with local `$ref` resolution.

    Cross-file refs use plain relative filenames within shared/schemas.
    """
    from jsonschema import Draft202012Validator

    try:
        from referencing import Registry, Resource
        from referencing.jsonschema import DRAFT202012
    except ImportError:  # pragma: no cover - only without the referencing extra
        return Draft202012Validator(load_schema(schema_id))

    # Register every schema twice: under its bare filename (how cross-file $ref
    # is written here) and under its declared $id.
    resources = []
    for name in list_schemas():
        document = load_schema(name)
        resource = Resource(contents=document, specification=DRAFT202012)
        resources.append((name, resource))
        declared = document.get("$id")
        if declared:
            resources.append((declared, resource))

    registry = Registry().with_resources(resources)
    return Draft202012Validator(load_schema(schema_id), registry=registry)


def validate_artifact(artifact: Mapping[str, Any], schema_id: str) -> ValidationResult:
    """Validate one artifact. Collects every error, not just the first."""
    validator = _validator(schema_id)
    errors = []
    for error in sorted(validator.iter_errors(dict(artifact)), key=lambda e: list(e.path)):
        errors.append({
            "path": "/".join(str(p) for p in error.path) or "<root>",
            "message": error.message,
            "validator": error.validator,
            "schema_path": "/".join(str(p) for p in error.schema_path),
        })
    return ValidationResult(valid=not errors, schema_id=schema_id, errors=errors)


def validate_all_schemas() -> list[dict[str, Any]]:
    """Verify every schema is itself a valid JSON Schema. Run in CI."""
    from jsonschema import Draft202012Validator

    problems: list[dict[str, Any]] = []
    for name in list_schemas():
        try:
            document = load_schema(name)
            Draft202012Validator.check_schema(document)
        except Exception as exc:  # noqa: BLE001 - report, do not mask
            problems.append({"schema": name, "error": str(exc)})
    return problems


def assert_no_additional_properties() -> list[str]:
    """Every object schema should close its shape, or say why it does not.

    An unexpected key is a defect; extending a schema is a versioned change.
    Reports schemas that simply omit `additionalProperties`. An explicit
    `additionalProperties: true` is a deliberate choice (the Actor registry
    carries source-specific extras) and is not flagged.
    """
    offenders: list[str] = []
    for name in list_schemas():
        document = load_schema(name)
        if document.get("type") != "object":
            continue
        if "additionalProperties" not in document:
            offenders.append(name)
    return offenders


def artifact_hash(artifact: Mapping[str, Any]) -> str:
    """Content hash used to bind an approval to an exact artifact."""
    return config.sha256_of(dict(artifact))


def validate_reason_codes(artifact: Mapping[str, Any]) -> list[str]:
    """Check every reason code in an artifact against the documented families."""
    from ..errors import is_valid_reason_code

    invalid: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, Mapping):
            for key, value in node.items():
                if key in ("reason_codes", "block_reason_codes", "stop_reason_codes",
                           "contributing_reason_codes", "ineligible_reason_codes"):
                    if isinstance(value, Iterable) and not isinstance(value, (str, bytes)):
                        invalid.extend(c for c in value if isinstance(c, str) and not is_valid_reason_code(c))
                elif key in ("reason_code", "primary_reason_code", "exclusion_reason_code",
                             "null_reason", "flag_reason_code"):
                    if isinstance(value, str) and value and not is_valid_reason_code(value):
                        invalid.append(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(artifact)
    return sorted(set(invalid))
