from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))


@pytest.fixture(scope="session", autouse=True)
def _demo_environment():
    """Tests run in demo mode by default: no credentials, no external calls."""
    os.environ.setdefault("APP_ENV", "development")
    os.environ.setdefault("APP_RUNTIME_MODE", "DEMO")
    os.environ.setdefault("AUTH_MODE", "local-dev")
    os.environ.setdefault("SECRET_BACKEND", "environment")
    yield


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)


@pytest.fixture()
def workspace_root() -> Path:
    from app.settings import get_settings

    return get_settings().workspace_root
