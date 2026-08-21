"""Configuration draft lifecycle: validate, diff, version, promote.

Two things here are load-bearing.

**Validation is server-side and authoritative.** The browser may run AJV against
the same schema for immediate feedback, but nothing is accepted on the strength
of a client verdict.

**Promotion is atomic or it does not happen.** The sequence writes to a temporary
file in the same directory, re-parses and re-validates *that file*, fsyncs,
renames, then re-reads and re-hashes. If any post-write check fails, the exact
prior bytes are restored. A half-promoted YAML file would be a policy value
nobody chose.
"""
from __future__ import annotations

import io
import json
import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..capabilities.models import Capability
from ..capabilities.service import get_capability_service
from ..engine_adapter.adapter import get_engine_adapter
from ..settings import get_settings
from ..shared.envelope import Resolution, utc_now_iso
from ..shared.problems import (
    PolicyBlockProblem,
    StaleVersionProblem,
    StateConflictProblem,
    ValidationProblem,
)
from .catalog import ConfigEntry, get_entry, read_state
from .drafts import Draft, get_draft_store

_VERSION_TAIL = re.compile(r"^(.*?)(\d+)$")


# --- YAML round-trip --------------------------------------------------------


def _yaml():
    """Round-trip YAML that preserves comments and key order.

    Canonical files carry explanatory comments that are part of how an operator
    understands the policy. Rewriting a whole file with default formatting
    because one number changed destroys that, and makes every diff unreadable.
    """
    from ruamel.yaml import YAML  # noqa: PLC0415

    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.width = 4096
    yaml.indent(mapping=2, sequence=4, offset=2)
    return yaml


def load_roundtrip(path: Path) -> Any:
    return _yaml().load(path.read_text(encoding="utf-8"))


def dump_roundtrip(document: Any) -> str:
    stream = io.StringIO()
    _yaml().dump(document, stream)
    return stream.getvalue()


def apply_values(document: Any, values: dict[str, Any]) -> Any:
    """Merge edited values into a round-trip document, preserving structure.

    Only keys present in ``values`` are touched. A key absent from the edit is
    left exactly as it was, comments included.
    """
    for key, value in values.items():
        if isinstance(value, dict) and key in document and hasattr(document[key], "keys"):
            apply_values(document[key], value)
        else:
            document[key] = value
    return document


# --- Diff -------------------------------------------------------------------


@dataclass(frozen=True)
class DiffEntry:
    path: str
    operation: str
    """added | removed | changed"""
    old: Any
    new: Any
    impact: str
    """ACTIVATION_INVALIDATING | POLICY | INFORMATIONAL"""

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "operation": self.operation,
            "old": self.old,
            "new": self.new,
            "impact": self.impact,
        }


def _walk(prefix: str, old: Any, new: Any, out: list[tuple[str, str, Any, Any]]) -> None:
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(set(old) | set(new)):
            child = f"{prefix}/{key}" if prefix else f"/{key}"
            if key not in old:
                out.append((child, "added", None, new[key]))
            elif key not in new:
                out.append((child, "removed", old[key], None))
            else:
                _walk(child, old[key], new[key], out)
        return
    if isinstance(old, list) and isinstance(new, list):
        for index in range(max(len(old), len(new))):
            child = f"{prefix}/{index}"
            if index >= len(old):
                out.append((child, "added", None, new[index]))
            elif index >= len(new):
                out.append((child, "removed", old[index], None))
            else:
                _walk(child, old[index], new[index], out)
        return
    if old != new:
        out.append((prefix or "/", "changed", old, new))


def compute_diff(entry: ConfigEntry, old: dict[str, Any] | None, new: dict[str, Any]) -> dict[str, Any]:
    raw: list[tuple[str, str, Any, Any]] = []
    _walk("", old or {}, new, raw)

    entries: list[DiffEntry] = []
    for path, operation, before, after in raw:
        if path in {"/version", "/status"}:
            impact = "INFORMATIONAL"
        elif entry.activation_dependency:
            impact = "ACTIVATION_INVALIDATING"
        else:
            impact = "POLICY"
        entries.append(DiffEntry(path=path, operation=operation, old=before, new=after, impact=impact))

    adapter = get_engine_adapter()
    invalidates = entry.activation_dependency and any(
        e.impact == "ACTIVATION_INVALIDATING" for e in entries
    )
    return {
        "config_key": entry.config_key,
        "canonical_path": entry.canonical_path,
        "base_sha256": adapter.sha256_of(old) if old is not None else None,
        "proposed_sha256": adapter.sha256_of(new),
        "changed": bool(entries),
        "change_count": len(entries),
        "entries": [e.to_dict() for e in entries],
        "impact": {
            "invalidates_market_activation": invalidates,
            "approval_class": entry.approval_class.value,
            "owner_role": entry.owner_role,
            "requires_reactivation": invalidates,
            "note": (
                "A change to an activation dependency invalidates the recorded activation "
                "hash. The market must be reactivated through its existing approval path."
                if invalidates
                else "This change does not invalidate the market activation hash."
            ),
        },
    }


# --- Versioning -------------------------------------------------------------


def next_version(current: str | None) -> str:
    """Increment the final numeric segment. Value-only changes, deterministically.

    Schema-shape changes are not supported through the UI, so a version scheme
    the Studio cannot express is a signal to edit the file deliberately and
    review it, not to guess at a bump.
    """
    if not current:
        return "1.0"
    match = _VERSION_TAIL.match(str(current).strip())
    if not match:
        raise ValidationProblem(
            f"version {current!r} does not end in a numeric segment; the Studio will not "
            "guess a version scheme it cannot express"
        )
    head, tail = match.group(1), match.group(2)
    return f"{head}{int(tail) + 1}"


# --- Validation -------------------------------------------------------------


@dataclass
class ValidationEvidence:
    valid: bool
    schema_errors: list[dict[str, Any]]
    semantic_errors: list[dict[str, Any]]
    warnings: list[str]
    schema_path: str | None
    engine_version: str
    validated_at: str
    doctor: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "schema_errors": self.schema_errors,
            "semantic_errors": self.semantic_errors,
            "warnings": self.warnings,
            "schema_path": self.schema_path,
            "engine_version": self.engine_version,
            "validated_at": self.validated_at,
            "doctor": self.doctor,
        }


def _jsonschema_errors(instance: dict[str, Any], schema_path: Path) -> list[dict[str, Any]]:
    import jsonschema  # noqa: PLC0415

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator_cls = jsonschema.validators.validator_for(schema)
    validator_cls.check_schema(schema)
    validator = validator_cls(schema)
    errors = []
    for error in sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path)):
        pointer = "/" + "/".join(str(p) for p in error.absolute_path)
        errors.append(
            {
                "path": pointer if pointer != "/" else "/",
                "message": error.message,
                "validator": error.validator,
                "schema_path": "/" + "/".join(str(p) for p in error.absolute_schema_path),
            }
        )
    return errors


def _semantic_errors(entry: ConfigEntry, content: dict[str, Any]) -> list[dict[str, Any]]:
    """Cross-file and unresolved-value checks the schema cannot express.

    Every check here restates a rule the engine already enforces at run time; the
    point is to surface it at edit time rather than at the gate. None of them
    introduces a new threshold - they detect *absence*, which the operating
    system treats as a block rather than as permission.
    """
    problems: list[dict[str, Any]] = []

    def add(path: str, message: str, reason_code: str | None = None) -> None:
        problems.append({"path": path, "message": message, "reason_code": reason_code})

    if entry.config_key == "market.target_market":
        market = content.get("market") or {}
        if not (market.get("state_code") or "").strip():
            add(
                "/market/state_code",
                "A market must name its state.",
                "LICENSE_REGISTRATION.POLICY_PACK_MISSING",
            )
        if not any(market.get(k) for k in ("counties", "cities", "zip_codes")):
            add(
                "/market",
                "The approved footprint names no counties, cities, or ZIPs. An empty "
                "footprint includes nothing; it does not mean everywhere.",
                "SOURCE_RIGHTS.GEOGRAPHY_OUT_OF_SCOPE",
            )
        underwriting = content.get("underwriting") or {}
        if underwriting.get("market_regime") in (None, ""):
            add(
                "/underwriting/market_regime",
                "No approved market regime, so no discount factor can be selected. "
                "An unstated market is not a normal market.",
                "ECONOMICS.MARKET_REGIME_UNSET",
            )
        posture = content.get("operator_posture") or {}
        if posture.get("wholesaler_registration_required") is None:
            add(
                "/operator_posture/wholesaler_registration_required",
                "The registration requirement is unresolved. Absence of an answer is not an answer.",
                "LICENSE_REGISTRATION.POLICY_PACK_MISSING",
            )
        legal = content.get("legal_and_closing") or {}
        unresolved = legal.get("unresolved_questions") or []
        if unresolved:
            add(
                "/legal_and_closing/unresolved_questions",
                f"{len(unresolved)} unresolved legal question(s) block activation.",
                "LICENSE_REGISTRATION.COUNSEL_CERTIFICATION_MISSING",
            )
        strategy = content.get("strategy") or {}
        primary = strategy.get("primary_exit")
        if primary == "ASSIGNMENT" and legal.get("assignment_supported") is not True:
            add(
                "/legal_and_closing/assignment_supported",
                "Primary exit is ASSIGNMENT but assignment support is not confirmed by a closing partner.",
                "LICENSE_REGISTRATION.NO_TITLE_PARTNER",
            )
        if primary == "DOUBLE_CLOSE" and legal.get("double_close_supported") is not True:
            add(
                "/legal_and_closing/double_close_supported",
                "Primary exit is DOUBLE_CLOSE but double-close support is not confirmed.",
                "LICENSE_REGISTRATION.NO_TITLE_PARTNER",
            )

    if entry.config_key == "sources.registry":
        for index, source in enumerate(content.get("sources") or []):
            if source.get("enabled") and not (source.get("approved_by") or "").strip():
                add(
                    f"/sources/{index}/approved_by",
                    f"{source.get('source_id')} is enabled with no recorded approver.",
                    "SOURCE_RIGHTS.SOURCE_DISABLED",
                )
            if source.get("enabled") and str(source.get("risk_tier")) == "D":
                add(
                    f"/sources/{index}/enabled",
                    f"{source.get('source_id')} is Tier D and may not be enabled.",
                    "SOURCE_RIGHTS.TIER_D_BLOCKED",
                )
            if source.get("enabled") and str(source.get("canonical_actor_name")) == "UNRESOLVED":
                add(
                    f"/sources/{index}/enabled",
                    "An Actor whose identity is unresolved may not be enabled.",
                    "SOURCE_RIGHTS.ACTOR_UNRESOLVED",
                )

    if entry.config_key == "apify.actors":
        for index, actor in enumerate(content.get("actors") or []):
            if actor.get("production_enabled") and actor.get("canonical_name") == "UNRESOLVED":
                add(
                    f"/actors/{index}/production_enabled",
                    f"{actor.get('actor_id')} is unresolved but production-enabled.",
                    "SOURCE_RIGHTS.ACTOR_UNRESOLVED",
                )

    return problems


def validate_content(
    entry: ConfigEntry, content: dict[str, Any], *, run_doctor: bool = False
) -> ValidationEvidence:
    settings = get_settings()
    adapter = get_engine_adapter()
    schema_errors: list[dict[str, Any]] = []
    schema_path = None
    if entry.schema_path:
        candidate = settings.workspace_root / entry.schema_path
        if candidate.exists():
            schema_path = entry.schema_path
            schema_errors = _jsonschema_errors(content, candidate)

    semantic = _semantic_errors(entry, content)
    warnings: list[str] = []
    if not entry.schema_path:
        warnings.append(
            "No JSON Schema is registered for this file; only semantic checks and the "
            "engine's own loaders validate it."
        )

    doctor_payload = None
    if run_doctor:
        doctor_payload = adapter.doctor().to_dict()

    return ValidationEvidence(
        valid=not schema_errors and not semantic,
        schema_errors=schema_errors,
        semantic_errors=semantic,
        warnings=warnings,
        schema_path=schema_path,
        engine_version=adapter.engine_version(),
        validated_at=utc_now_iso(),
        doctor=doctor_payload,
    )


# --- Promotion --------------------------------------------------------------


@dataclass
class PromotionResult:
    promoted: bool
    config_key: str
    canonical_path: str
    previous_sha256: str | None
    new_sha256: str
    new_version: str | None
    backup_path: str
    doctor: dict[str, Any]
    requires_reactivation: bool
    promoted_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "promoted": self.promoted,
            "config_key": self.config_key,
            "canonical_path": self.canonical_path,
            "previous_sha256": self.previous_sha256,
            "new_sha256": self.new_sha256,
            "new_version": self.new_version,
            "backup_path": self.backup_path,
            "doctor": self.doctor,
            "requires_reactivation": self.requires_reactivation,
            "promoted_at": self.promoted_at,
            "pushed_to_remote": False,
            "note": (
                "Promotion writes locally only. Publishing to a remote repository is a "
                "deliberate human action outside this application."
            ),
        }


def promote(draft: Draft, *, actor: str) -> PromotionResult:
    """Promote a validated, reviewed draft into its canonical path.

    Follows the documented sequence. The ordering is the safety property: hash
    comparison before validation, validation before write, verification after
    write, restore on any post-write failure.
    """
    get_capability_service().require(Capability.CONFIG_PROMOTE_LOCAL)

    settings = get_settings()
    adapter = get_engine_adapter()
    store = get_draft_store()
    entry = get_entry(draft.config_key)
    target = settings.workspace_root / entry.canonical_path

    if draft.state != "IN_REVIEW":
        raise StateConflictProblem(
            f"draft {draft.draft_id} is {draft.state}; only a draft submitted for review "
            "may be promoted"
        )
    if not entry.editable:
        raise PolicyBlockProblem(
            f"{entry.canonical_path} is protected and is not promotable through the Studio.",
            resolution=[
                Resolution(
                    kind="HUMAN_REVIEW",
                    owner_role=entry.owner_role,
                    detail="Legal text and field maps change through counsel review, not a form.",
                )
            ],
        )

    # 1-3. Re-read the current file and compare against the draft's base hash.
    current_state = read_state(draft.config_key)
    if current_state.content_sha256 != draft.base_sha256:
        raise StaleVersionProblem(
            "the canonical file changed after this draft was created; re-base the draft "
            "and review the new diff",
            versions={"expected": draft.base_sha256, "actual": current_state.content_sha256},
        )

    content = store.content(draft.draft_id)

    # 4-5. Validate against the authoritative schema and the semantic checks.
    evidence = validate_content(entry, content, run_doctor=False)
    if not evidence.valid:
        raise ValidationProblem(
            "the draft does not validate; promotion refused",
            reason_codes=[
                e["reason_code"] for e in evidence.semantic_errors if e.get("reason_code")
            ],
        )

    # 9. Back up the exact prior bytes before touching anything.
    backup_dir = settings.local_data_root / "config_backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = utc_now_iso().replace(":", "").replace("-", "")
    backup = backup_dir / f"{entry.config_key}.{stamp}.{secrets.token_hex(3)}.yaml"
    prior_bytes = target.read_bytes()
    backup.write_bytes(prior_bytes)

    # 10. Write a temporary file in the same directory, preserving comments.
    document = load_roundtrip(target)
    apply_values(document, content)
    rendered = dump_roundtrip(document)
    tmp = target.with_suffix(target.suffix + f".promote-{secrets.token_hex(4)}")
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(rendered)
        handle.flush()
        os.fsync(handle.fileno())

    # Parse and validate the temporary file itself, not the in-memory value.
    try:
        import yaml as pyyaml  # noqa: PLC0415

        reparsed = pyyaml.safe_load(tmp.read_text(encoding="utf-8"))
        if not isinstance(reparsed, dict):
            raise ValidationProblem("the rendered file does not contain a mapping at the top level")
        tmp_evidence = validate_content(entry, reparsed, run_doctor=False)
        if not tmp_evidence.valid:
            raise ValidationProblem("the rendered file failed validation; promotion refused")
    except Exception:
        tmp.unlink(missing_ok=True)
        raise

    # 11. Atomic replace.
    os.replace(tmp, target)

    # 12-13. Clear the engine cache, then re-read, re-hash, and re-verify.
    try:
        adapter.clear_config_cache()
        verified = read_state(draft.config_key)
        if verified.parse_error or verified.content is None:
            raise ValidationProblem(f"the promoted file does not parse: {verified.parse_error}")
        doctor = adapter.doctor()
        if not doctor.ok:
            raise ValidationProblem(
                "doctor reports errors against the promoted configuration; restoring prior bytes"
            )
    except Exception:
        # Restore the exact prior bytes. A partially promoted policy file is a
        # value nobody chose, which is worse than a failed promotion.
        target.write_bytes(prior_bytes)
        adapter.clear_config_cache()
        raise

    store.set_state(draft.draft_id, "PROMOTED", actor=actor)

    return PromotionResult(
        promoted=True,
        config_key=entry.config_key,
        canonical_path=entry.canonical_path,
        previous_sha256=current_state.content_sha256,
        new_sha256=verified.content_sha256 or "",
        new_version=verified.version,
        backup_path=str(backup),
        doctor=doctor.to_dict(),
        requires_reactivation=entry.activation_dependency,
        promoted_at=utc_now_iso(),
    )
