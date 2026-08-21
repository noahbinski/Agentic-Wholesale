"""Runtime settings for the application API.

The runtime mode is a server fact. It is read once at startup, never negotiated
by a request header, and never toggled from the browser. Production refuses to
start with development conveniences enabled - a degraded production process is
worse than one that will not boot.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from enum import StrEnum
from functools import lru_cache
from pathlib import Path

_ROOT_MARKERS = ("CLAUDE.md", "CONTEXT.md", "_config")


class RuntimeMode(StrEnum):
    DEMO = "DEMO"
    LOCAL_CONNECTED = "LOCAL_CONNECTED"
    PRODUCTION = "PRODUCTION"


class AppEnv(StrEnum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class AuthMode(StrEnum):
    LOCAL_DEV = "local-dev"
    OIDC = "oidc"


class SecretBackend(StrEnum):
    ENVIRONMENT = "environment"
    ENCRYPTED_FILE = "encrypted-file"
    EXTERNAL = "external"


class StartupRefused(RuntimeError):
    """Raised when a configuration combination is unsafe to run.

    Never caught in order to fall back to a weaker mode.
    """


def discover_workspace_root(start: Path | None = None) -> Path:
    """Locate the operating-system workspace root.

    Uses the same markers as ``engine.config``, so the API and a stage can never
    disagree about which workspace they are reading.
    """
    override = os.getenv("WHOLESALE_OS_ROOT")
    if override:
        root = Path(override).resolve()
        if not root.is_dir():
            raise StartupRefused(f"WHOLESALE_OS_ROOT {root} is not a directory")
        return root
    origin = (start or Path(__file__).resolve()).resolve()
    for candidate in (origin, *origin.parents):
        if all((candidate / marker).exists() for marker in _ROOT_MARKERS):
            return candidate
    raise StartupRefused(
        "cannot locate the workspace root; expected CLAUDE.md, CONTEXT.md and _config/ "
        "above the application service, or WHOLESALE_OS_ROOT set explicitly"
    )


def _flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_env: AppEnv
    runtime_mode: RuntimeMode
    auth_mode: AuthMode
    secret_backend: SecretBackend
    workspace_root: Path
    local_data_root: Path
    api_version: str = "v1"
    app_version: str = "0.1.0"
    deployment_name: str = "local"
    organization_display_name: str = ""
    allowed_origins: tuple[str, ...] = ("http://localhost:3000",)
    database_url: str | None = None
    pii_database_url: str | None = None
    audit_database_url: str | None = None
    object_store_endpoint: str | None = None
    object_store_bucket: str | None = None
    workflow_endpoint: str | None = None
    workflow_namespace: str | None = None
    model_gateway_url: str | None = None
    oidc_issuer: str | None = None
    telemetry_enabled: bool = False
    warnings: tuple[str, ...] = field(default_factory=tuple)

    @property
    def is_demo(self) -> bool:
        return self.runtime_mode is RuntimeMode.DEMO

    @property
    def is_production(self) -> bool:
        return self.runtime_mode is RuntimeMode.PRODUCTION

    @property
    def allows_local_dev_identity(self) -> bool:
        return self.app_env is AppEnv.DEVELOPMENT and self.auth_mode is AuthMode.LOCAL_DEV


def _enum(cls, name: str, default: str):
    raw = (os.getenv(name) or default).strip()
    try:
        return cls(raw)
    except ValueError as exc:
        allowed = ", ".join(m.value for m in cls)
        raise StartupRefused(f"{name}={raw!r} is not one of: {allowed}") from exc


def build_settings() -> Settings:
    """Read settings from the environment and refuse unsafe combinations."""
    app_env = _enum(AppEnv, "APP_ENV", AppEnv.DEVELOPMENT.value)
    runtime_mode = _enum(RuntimeMode, "APP_RUNTIME_MODE", RuntimeMode.DEMO.value)
    auth_mode = _enum(AuthMode, "AUTH_MODE", AuthMode.LOCAL_DEV.value)
    secret_backend = _enum(SecretBackend, "SECRET_BACKEND", SecretBackend.ENVIRONMENT.value)
    root = discover_workspace_root()

    warnings: list[str] = []

    # Refusals. Each of these is a boot failure, never a downgrade.
    if runtime_mode is RuntimeMode.PRODUCTION:
        if app_env is not AppEnv.PRODUCTION:
            raise StartupRefused(
                "APP_RUNTIME_MODE=PRODUCTION requires APP_ENV=production; "
                f"got APP_ENV={app_env.value}"
            )
        if auth_mode is AuthMode.LOCAL_DEV:
            raise StartupRefused(
                "production refuses the local development identity; set AUTH_MODE=oidc "
                "and configure an OIDC issuer"
            )
        if secret_backend is not SecretBackend.EXTERNAL:
            raise StartupRefused(
                "production requires SECRET_BACKEND=external; the environment and "
                "encrypted-file stores are single-node local conveniences"
            )
        if not os.getenv("OIDC_ISSUER"):
            raise StartupRefused("production requires OIDC_ISSUER")
        if not os.getenv("DATABASE_URL"):
            raise StartupRefused("production requires DATABASE_URL")
    if app_env is AppEnv.PRODUCTION and auth_mode is AuthMode.LOCAL_DEV:
        raise StartupRefused("AUTH_MODE=local-dev is refused when APP_ENV=production")

    if runtime_mode is RuntimeMode.DEMO:
        ignored = [
            name
            for name in ("APIFY_TOKEN", "MODEL_GATEWAY_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY")
            if os.getenv(name)
        ]
        if ignored:
            warnings.append(
                "demo mode ignores connector credentials present in the environment: "
                + ", ".join(sorted(ignored))
            )

    origins = tuple(
        o.strip()
        for o in (os.getenv("APP_ALLOWED_ORIGINS") or "http://localhost:3000").split(",")
        if o.strip()
    )
    local_data = Path(os.getenv("APP_LOCAL_DATA_ROOT") or (root / "local_data")).resolve()

    def _unless_demo(name: str) -> str | None:
        if runtime_mode is RuntimeMode.DEMO:
            return None
        return os.getenv(name) or None

    return Settings(
        app_env=app_env,
        runtime_mode=runtime_mode,
        auth_mode=auth_mode,
        secret_backend=secret_backend,
        workspace_root=root,
        local_data_root=local_data,
        deployment_name=os.getenv("APP_DEPLOYMENT_NAME") or "local",
        organization_display_name=os.getenv("APP_ORGANIZATION_NAME") or "",
        allowed_origins=origins,
        database_url=_unless_demo("DATABASE_URL"),
        pii_database_url=_unless_demo("PII_DATABASE_URL"),
        audit_database_url=_unless_demo("AUDIT_DATABASE_URL"),
        object_store_endpoint=_unless_demo("OBJECT_STORE_ENDPOINT"),
        object_store_bucket=_unless_demo("OBJECT_STORE_BUCKET"),
        workflow_endpoint=_unless_demo("WORKFLOW_ENDPOINT"),
        workflow_namespace=_unless_demo("WORKFLOW_NAMESPACE"),
        model_gateway_url=_unless_demo("MODEL_GATEWAY_URL"),
        oidc_issuer=_unless_demo("OIDC_ISSUER"),
        telemetry_enabled=_flag("APP_TELEMETRY_ENABLED", False),
        warnings=tuple(warnings),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = build_settings()
    _ensure_engine_importable(settings.workspace_root)
    return settings


def _ensure_engine_importable(root: Path) -> None:
    """Put the workspace root on the path so ``engine`` resolves to the canonical one.

    The application never vendors, copies, or re-implements the engine. It imports
    the same modules a stage imports.
    """
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def reset_settings_cache() -> None:
    """Test-only. A running process never changes its runtime mode."""
    get_settings.cache_clear()
