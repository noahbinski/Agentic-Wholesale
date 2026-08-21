"""Apply the canonical database schema to a local PostgreSQL instance.

Applies ``data_model/*.sql`` **unchanged and in documented order**. The
application does not own the domain schema: it does not generate it, migrate it,
or reinterpret it. If a file here needs to change, that is a business-system
change and it happens in ``data_model/``, not in this script.

The checksum of each file is recorded before and after so that a divergence
between what the repository declares and what a database actually has is
detectable rather than assumed.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_MODEL = ROOT / "data_model"
EVIDENCE = ROOT / "local_data" / "bootstrap"

# Documented order. Schema, then row-level security, then retention.
ORDER = ("schema.sql", "rls_policies.sql", "retention.sql")

DEFAULT_URL = "postgresql://wos_owner:development-only@127.0.0.1:5432/wos"


def checksum(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def apply(url: str, path: Path) -> None:
    print(f"  applying {path.name} ({checksum(path)[:12]})")
    result = subprocess.run(  # noqa: S603
        ["psql", url, "--single-transaction", "--set", "ON_ERROR_STOP=1", "--file", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        raise SystemExit(f"{path.name} failed to apply")


def main() -> int:
    url = os.getenv("DATABASE_URL") or DEFAULT_URL
    if "@" not in url:
        raise SystemExit("DATABASE_URL does not look like a connection string")

    missing = [name for name in ORDER if not (DATA_MODEL / name).exists()]
    if missing:
        raise SystemExit(f"canonical SQL files are missing: {missing}")

    print(f"bootstrapping {url.split('@')[-1]}")
    before = {name: checksum(DATA_MODEL / name) for name in ORDER}

    for name in ORDER:
        apply(url, DATA_MODEL / name)

    after = {name: checksum(DATA_MODEL / name) for name in ORDER}
    if before != after:
        # Would mean something rewrote a canonical file mid-run.
        raise SystemExit("a canonical SQL file changed during bootstrap; refusing to continue")

    EVIDENCE.mkdir(parents=True, exist_ok=True)
    evidence_path = EVIDENCE / "applied.json"
    evidence_path.write_text(
        json.dumps({"target": url.split("@")[-1], "checksums": after}, indent=2, sort_keys=True),
        encoding="utf-8",
    )

    print(f"\napplied {len(ORDER)} file(s); checksums recorded in {evidence_path}")
    print(
        "\nNo seed data was created. A market, a source approval, a buyer, a legal "
        "certification, and title evidence are all operator responsibilities, and this "
        "script will not fabricate any of them."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
