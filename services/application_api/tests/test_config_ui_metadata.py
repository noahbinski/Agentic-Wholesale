"""Presentation metadata must point at things that exist.

``packages/config-ui-metadata`` describes how a configuration field is labelled
and grouped. It must contain no defaults, constraints, enums, or formulas - those
live in the canonical schema and the canonical file.

These tests enforce both halves: every pointer resolves, and no canonical value
has been copied into the metadata.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from app.config_studio.catalog import get_entry, read_state
from app.settings import get_settings

METADATA = Path(__file__).resolve().parents[3] / "packages" / "config-ui-metadata" / "src" / "index.ts"

_FIELD_BLOCK = re.compile(r"\{(?P<body>[^{}]*?json_pointer:[^{}]*?)\}", re.DOTALL)
_ENTRY = re.compile(r"(\w+):\s*\"([^\"]*)\"")


def _fields() -> list[dict[str, str]]:
    text = METADATA.read_text(encoding="utf-8")
    out: list[dict[str, str]] = []
    for match in _FIELD_BLOCK.finditer(text):
        entry = dict(_ENTRY.findall(match.group("body")))
        if "json_pointer" in entry and "canonical_path" in entry:
            out.append(entry)
    return out


def _resolve(document: object, pointer: str) -> object:
    """RFC 6901 resolution. Raises KeyError when a segment is absent."""
    current = document
    for raw in pointer.lstrip("/").split("/"):
        segment = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict):
            if segment not in current:
                raise KeyError(segment)
            current = current[segment]
        elif isinstance(current, list):
            current = current[int(segment)]
        else:
            raise KeyError(segment)
    return current


def test_metadata_file_exists_and_declares_fields():
    assert METADATA.exists(), f"{METADATA} is missing"
    assert len(_fields()) >= 10


@pytest.mark.parametrize("field", _fields(), ids=lambda f: f"{f['canonical_path']}{f['json_pointer']}")
def test_every_pointer_resolves_against_its_canonical_file(field):
    """A renamed canonical key must fail here, not produce a blank form field."""
    state = read_state(field["canonical_path"])
    assert state.content is not None, f"{field['canonical_path']} did not parse"
    try:
        _resolve(state.content, field["json_pointer"])
    except (KeyError, IndexError, ValueError) as exc:
        pytest.fail(
            f"{field['json_pointer']} does not resolve in {state.entry.canonical_path}: {exc}"
        )


@pytest.mark.parametrize("field", _fields(), ids=lambda f: f["json_pointer"])
def test_every_field_names_a_registered_config_key(field):
    entry = get_entry(field["canonical_path"])
    assert entry.config_key == field["canonical_path"]


@pytest.mark.parametrize("field", _fields(), ids=lambda f: f["json_pointer"])
def test_help_source_paths_exist(field):
    root = get_settings().workspace_root
    help_path = field.get("long_help_source_path")
    assert help_path, f"{field['json_pointer']} declares no help source"
    assert (root / help_path).exists(), f"{help_path} does not exist in the workspace"


def _code_only(text: str) -> str:
    """Strip comments so a scan matches code, not the prose describing the rule.

    The metadata file explains what must not appear in it; that explanation
    naturally contains the very words being forbidden.
    """
    text = re.sub(r"/\*[\s\S]*?\*/", " ", text)
    return re.sub(r"(?m)^\s*//.*$", " ", text)


def test_metadata_contains_no_business_defaults_or_constraints():
    """The negative half of the contract."""
    text = _code_only(METADATA.read_text(encoding="utf-8"))
    forbidden = {
        "default:": "a default value belongs in the canonical file",
        "minimum:": "a numeric constraint belongs in the JSON Schema",
        "maximum:": "a numeric constraint belongs in the JSON Schema",
        "enum:": "an enumeration belongs in the JSON Schema",
        "formula": "a formula belongs in the engine",
        "reason_code:": "reason-code behaviour belongs in the taxonomy",
    }
    for token, why in forbidden.items():
        assert token not in text, f"{token!r} appears in the metadata: {why}"


def test_metadata_contains_no_numeric_policy_values():
    """Catches a threshold pasted into a label or description."""
    text = _code_only(METADATA.read_text(encoding="utf-8"))
    # Percentages, money, and multi-digit thresholds have no business here.
    offenders = re.findall(r"(?<![\w-])(0\.\d{2,}|\d{4,})(?![\w-])", text)
    assert not offenders, f"numeric policy values in presentation metadata: {offenders}"


def test_protected_display_only_entries_point_at_real_files():
    root = get_settings().workspace_root
    text = METADATA.read_text(encoding="utf-8")
    block = text.split("PROTECTED_DISPLAY_ONLY", 1)[1].split("export const TARGET_MARKET_FIELDS", 1)[0]
    paths = re.findall(r"source_path:\s*\"([^\"]+)\"", block)
    assert len(paths) >= 10
    missing = [path for path in paths if not (root / path).exists()]
    assert not missing, f"protected-behaviour entries name missing files: {missing}"


def test_registered_schema_paths_exist_and_are_valid_json():
    root = get_settings().workspace_root
    from app.config_studio.catalog import entries  # noqa: PLC0415

    for entry in entries():
        if not entry.schema_path:
            continue
        path = root / entry.schema_path
        assert path.exists(), f"{entry.schema_path} is missing"
        json.loads(path.read_text(encoding="utf-8"))
