"""Fail when a route exceeds its JavaScript budget.

The budget exists because an operational console is used all day on ordinary
hardware, and because a heavy route is usually heavy by accident. A documented
exception names the route, the added bytes, the justification, and the removal
plan.

Run after `make web-build`; it reads the build manifest rather than re-measuring.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "apps" / "web" / ".next"

# Compressed kilobytes of first-load JavaScript for the base operational shell.
DEFAULT_BUDGET_KB = 250

# Documented exceptions. Each names the route, its budget, why, and how it ends.
EXCEPTIONS: dict[str, dict[str, object]] = {
    # No route currently needs one. A workbench that pulls in a map or a diff
    # editor is expected to, and must be recorded here when it does.
}


def _first_load_bytes() -> dict[str, int]:
    """Sum the shared and route-specific chunks the build manifest declares."""
    manifest_path = BUILD_DIR / "app-build-manifest.json"
    if not manifest_path.exists():
        raise SystemExit(
            f"{manifest_path} not found. Run `make web-build` before checking the budget."
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    pages: dict[str, list[str]] = manifest.get("pages", {})

    sizes: dict[str, int] = {}
    for route, files in pages.items():
        total = 0
        for file in files:
            if not file.endswith(".js"):
                continue
            path = BUILD_DIR / file
            if path.exists():
                total += path.stat().st_size
        sizes[route] = total
    return sizes


def main() -> int:
    sizes = _first_load_bytes()
    if not sizes:
        raise SystemExit("the build manifest declared no routes")

    failures: list[str] = []
    print(f"{'route':<40} {'raw KB':>8} {'budget':>8}")
    for route in sorted(sizes):
        raw_kb = sizes[route] / 1024
        # The manifest reports uncompressed bytes; the budget is compressed.
        # Roughly a third is the conventional ratio for minified JavaScript, and
        # being conservative here is the point of a budget.
        estimated_compressed = raw_kb / 3
        exception = EXCEPTIONS.get(route)
        budget = float(exception["budget_kb"]) if exception else DEFAULT_BUDGET_KB
        marker = "*" if exception else " "
        print(f"{route:<40} {raw_kb:>8.1f} {budget:>7.0f}{marker}")
        if estimated_compressed > budget:
            failures.append(
                f"{route}: about {estimated_compressed:.0f} KB compressed exceeds {budget:.0f} KB"
            )

    if failures:
        print("\nBundle budget exceeded:", file=sys.stderr)
        for failure in failures:
            print(f"  {failure}", file=sys.stderr)
        print(
            "\nEither reduce the route's client JavaScript, or add a documented exception to "
            "scripts/bundle_budget.py naming the added bytes, the justification, and the "
            "removal plan.",
            file=sys.stderr,
        )
        return 1

    print(f"\nbundle budget met for {len(sizes)} route(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
