"""The only path from the application to the deterministic engine.

Rules this module exists to enforce:

* Every value the UI shows comes from ``engine/``. Nothing here recomputes,
  rounds differently, substitutes a default, or reinterprets a reason code.
* ``doctor`` runs the real CLI as a subprocess rather than re-implementing its
  checks, so the application and ``python -m engine.cli doctor`` can never give
  different answers.
* Gates are called directly and their ``as_dict()`` output is passed through
  untouched, with presentation metadata added *alongside* rather than merged in.

``tests/test_engine_parity.py`` asserts adapter output equals direct engine
output for every operation exposed here. If this module ever starts deciding
something, that test fails.
"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..settings import Settings, get_settings
from ..shared.envelope import utc_now_iso
from ..shared.problems import MalformedRequestProblem, ProblemError, ValidationProblem

DOCTOR_TIMEOUT_SECONDS = 120


class EngineUnavailable(ProblemError):
    problem_type = "engine-unavailable"
    title = "Deterministic engine unavailable"
    status = 503


def _engine():
    """Import the canonical engine package lazily.

    Lazy because ``get_settings()`` is what puts the workspace root on the path,
    and settings must be resolvable before any engine symbol is bound.
    """
    get_settings()
    try:
        import engine  # noqa: PLC0415

        return engine
    except ImportError as exc:  # pragma: no cover - environment failure path
        raise EngineUnavailable(
            f"the deterministic engine could not be imported from the workspace root: {exc}"
        ) from exc


@dataclass(frozen=True)
class DoctorResult:
    ok: bool
    engine_version: str
    workspace_root: str
    schema_count: int
    findings: tuple[dict[str, Any], ...]
    exit_code: int
    ran_at: str
    duration_ms: int

    @property
    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.get("severity") == "ERROR")

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.get("severity") == "WARN")

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "engine_version": self.engine_version,
            "workspace_root": self.workspace_root,
            "schema_count": self.schema_count,
            "findings": list(self.findings),
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "exit_code": self.exit_code,
            "ran_at": self.ran_at,
            "duration_ms": self.duration_ms,
        }


class EngineAdapter:
    """Adapter, not a second engine."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    # --- Versions -----------------------------------------------------------

    def engine_version(self) -> str:
        return str(_engine().__version__)

    def calculation_version(self) -> str:
        return str(_engine().CALCULATION_VERSION)

    def git_commit(self) -> str | None:
        return _git_commit(self.settings.workspace_root)

    def git_dirty(self) -> bool | None:
        return _git_dirty(self.settings.workspace_root)

    # --- Doctor -------------------------------------------------------------

    def doctor(self) -> DoctorResult:
        """Run ``python -m engine.cli doctor`` and return its verbatim result.

        A subprocess rather than an in-process call: the CLI is the published
        contract, and re-implementing its assembly here is exactly the drift the
        architecture forbids.
        """
        started = utc_now_iso()
        import time  # noqa: PLC0415

        t0 = time.monotonic()
        try:
            completed = subprocess.run(  # noqa: S603 - fixed argv, no shell
                [sys.executable, "-m", "engine.cli", "doctor"],
                cwd=str(self.settings.workspace_root),
                capture_output=True,
                text=True,
                timeout=DOCTOR_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise EngineUnavailable(
                f"doctor did not finish within {DOCTOR_TIMEOUT_SECONDS}s"
            ) from exc
        duration_ms = int((time.monotonic() - t0) * 1000)

        try:
            payload = json.loads(completed.stdout or "{}")
        except json.JSONDecodeError as exc:
            raise EngineUnavailable(
                "doctor produced output the adapter could not parse; "
                "the engine CLI contract may have changed"
            ) from exc

        return DoctorResult(
            ok=bool(payload.get("ok")),
            engine_version=str(payload.get("engine_version") or ""),
            workspace_root=str(payload.get("workspace_root") or ""),
            schema_count=int(payload.get("schema_count") or 0),
            findings=tuple(payload.get("findings") or ()),
            exit_code=completed.returncode,
            ran_at=started,
            duration_ms=duration_ms,
        )

    # --- Gates --------------------------------------------------------------

    def check_market(
        self,
        *,
        activation_configuration_hash: str | None = None,
        required_purpose: str | None = None,
        property_geography: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Market activation gate, verbatim."""
        _engine()
        from engine.policy import market_gate  # noqa: PLC0415

        result = market_gate.check_market(
            activation_configuration_hash=activation_configuration_hash,
            required_purpose=required_purpose,
            property_geography=property_geography,
        )
        return result.as_dict()

    def check_asset_scope(self, property_type: str | None, price: float | None = None) -> dict[str, Any]:
        _engine()
        from engine.policy import market_gate  # noqa: PLC0415

        return market_gate.check_asset_scope(property_type, price=price).as_dict()

    def check_source_run(
        self,
        source_id: str,
        *,
        purpose: str,
        requested_fields: tuple[str, ...] = (),
        intends_contact_use: bool = False,
        intends_public_display: bool = False,
    ) -> dict[str, Any]:
        """Source authorization gate, verbatim.

        Availability is never permission; this is the module that says so.
        """
        _engine()
        from engine.policy import source_gate  # noqa: PLC0415

        result = source_gate.check_source_run(
            source_id,
            purpose=purpose,
            requested_fields=requested_fields,
            intends_contact_use=intends_contact_use,
            intends_public_display=intends_public_display,
        )
        return result.as_dict()

    def check_tool(self, tool: str, stage: str) -> dict[str, Any]:
        _engine()
        from engine.policy import tool_allowlist  # noqa: PLC0415

        return tool_allowlist.check_tool(tool, stage).as_dict()

    # --- Schemas and validation --------------------------------------------

    def list_schemas(self) -> list[str]:
        _engine()
        from engine.validation import schema_validator  # noqa: PLC0415

        return list(schema_validator.list_schemas())

    def validate_artifact(self, artifact: Any, schema_name: str) -> dict[str, Any]:
        """Validate against a canonical schema and return the engine's verdict.

        Also returns the artifact hash, so an approval can bind to the exact bytes
        that were validated rather than to a re-serialisation of them.
        """
        _engine()
        from engine.validation import schema_validator  # noqa: PLC0415

        if schema_name not in schema_validator.list_schemas():
            raise MalformedRequestProblem(f"unknown schema {schema_name!r}")
        result = schema_validator.validate_artifact(artifact, schema_name)
        payload = result.to_dict()
        payload["invalid_reason_codes"] = list(schema_validator.validate_reason_codes(artifact))
        payload["artifact_sha256"] = schema_validator.artifact_hash(artifact)
        return payload

    # --- Configuration ------------------------------------------------------

    def config_load(self, relative_path: str) -> dict[str, Any]:
        _engine()
        from engine import config as engine_config  # noqa: PLC0415
        from engine.errors import EngineError  # noqa: PLC0415

        try:
            return engine_config.load_yaml(relative_path)
        except EngineError as exc:
            raise ValidationProblem(
                str(getattr(exc, "message", exc)),
                reason_codes=[getattr(exc, "reason_code", "")] if getattr(exc, "reason_code", None) else [],
            ) from exc

    def configuration_hash(self, relative_path: str) -> str:
        """Hash of parsed content, not bytes.

        Reformatting a file must not invalidate an activation; changing a value
        must. That decision belongs to the engine and is reused here as-is.
        """
        _engine()
        from engine import config as engine_config  # noqa: PLC0415

        return engine_config.configuration_hash(relative_path)

    def sha256_of(self, value: Any) -> str:
        _engine()
        from engine import config as engine_config  # noqa: PLC0415

        return engine_config.sha256_of(value)

    def canonical_json(self, value: Any) -> str:
        _engine()
        from engine import config as engine_config  # noqa: PLC0415

        return engine_config.canonical_json(value)

    def config_version(self, relative_path: str) -> str:
        _engine()
        from engine import config as engine_config  # noqa: PLC0415

        return engine_config.config_version(relative_path)

    def check_review_date(self, value: Any) -> dict[str, Any]:
        """Freshness of a review date. A blank date is a block, never a pass."""
        _engine()
        from engine import config as engine_config  # noqa: PLC0415

        freshness = engine_config.check_review_date(value)
        return {
            "fresh": freshness.fresh,
            "missing": freshness.missing,
            "blocked": freshness.blocked,
            "review_by": freshness.review_by.isoformat() if freshness.review_by else None,
            "days_remaining": freshness.days_remaining,
        }

    def clear_config_cache(self) -> None:
        """Drop the engine's configuration cache after a promotion.

        Called only by the promotion path; a request never clears the cache.
        """
        _engine()
        from engine import config as engine_config  # noqa: PLC0415

        engine_config.clear_cache()


@lru_cache(maxsize=1)
def get_engine_adapter() -> EngineAdapter:
    return EngineAdapter()


@lru_cache(maxsize=4)
def _git_commit(root: Path) -> str | None:
    try:
        completed = subprocess.run(  # noqa: S603
            ["git", "rev-parse", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return completed.stdout.strip() or None if completed.returncode == 0 else None


def _git_dirty(root: Path) -> bool | None:
    try:
        completed = subprocess.run(  # noqa: S603
            ["git", "status", "--porcelain"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    return bool(completed.stdout.strip())
