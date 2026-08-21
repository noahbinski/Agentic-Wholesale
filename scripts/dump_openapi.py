"""Write the application API's OpenAPI document to disk.

Generated artifact. Do not hand-edit the output; regenerate with
``pnpm generate:api``. CI re-runs this and fails on any diff, so the committed
client can never drift from the service that produced it.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parents[1] / "services" / "application_api"
DEFAULT_OUT = Path(__file__).resolve().parents[1] / "packages" / "api-client" / "src" / "generated" / "openapi.json"


def main(argv: list[str]) -> int:
    out = Path(argv[1]) if len(argv) > 1 else DEFAULT_OUT
    sys.path.insert(0, str(SERVICE_ROOT))
    # Generation must not depend on what happens to be configured locally.
    os.environ.setdefault("APP_ENV", "development")
    os.environ.setdefault("APP_RUNTIME_MODE", "DEMO")

    from app.main import app  # noqa: PLC0415

    document = app.openapi()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out} ({len(document.get('paths', {}))} paths)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
