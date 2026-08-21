"""Fail the build when a protected path changed.

The operator application is additive. This guard is the early warning that it
stopped being additive - not a substitute for review, but a check that runs
before a human has to notice.

    python scripts/check_protected_boundaries.py --base <ref>

An owner-approved exception lives in ``docs/ui/BOUNDARY_EXCEPTIONS.json`` and must
name the exact path, the reason, an approval reference, the before and after
hashes, and the tests that cover it. Changes to hard-gate, schema, and workflow
files are refused even with an exception, because a UI change has no business
touching them at all.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCEPTIONS_FILE = ROOT / "docs" / "ui" / "BOUNDARY_EXCEPTIONS.json"

PROTECTED = (
    "CLAUDE.md",
    "CONTEXT.md",
    "WORKSPACE_MANIFEST.json",
    "engine/**",
    "stages/**",
    "orchestration/**",
    "data_model/schema.sql",
    "data_model/rls_policies.sql",
    "data_model/retention.sql",
    "shared/schemas/**",
    "shared/prompts/agent_system_contract.md",
    "shared/taxonomies/**",
    "shared/runbooks/**",
    "_config/**",
    "setup/market_selection/deep_research_prompt.md",
    "tests/**",
    "app/README.md",
    "app/SURFACES.md",
)

# No exception can cover these. A UI change that touches a gate, a schema, or a
# workflow contract is not a UI change.
NEVER_EXCEPTABLE = (
    "engine/policy/**",
    "shared/schemas/**",
    "orchestration/**",
    "data_model/schema.sql",
    "data_model/rls_policies.sql",
)

PERMITTED_EDITS = (
    ".gitignore",
    "README.md",
)


def matches(path: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatch(path, pattern) for pattern in patterns)


def changed_files(base: str) -> list[str]:
    result = subprocess.run(  # noqa: S603
        ["git", "diff", "--name-only", f"{base}...HEAD"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        # Fall back to the working tree when the ref is unavailable, so the check
        # is still useful locally.
        result = subprocess.run(  # noqa: S603
            ["git", "status", "--porcelain"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        return [line[3:].strip() for line in result.stdout.splitlines() if line.strip()]
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def load_exceptions() -> dict[str, dict]:
    if not EXCEPTIONS_FILE.exists():
        return {}
    payload = json.loads(EXCEPTIONS_FILE.read_text(encoding="utf-8"))
    required = {"path", "reason", "approval_reference", "sha256_before", "sha256_after", "tests"}
    out: dict[str, dict] = {}
    for entry in payload.get("exceptions", []):
        missing = required - set(entry)
        if missing:
            raise SystemExit(
                f"boundary exception for {entry.get('path')!r} is incomplete: missing {sorted(missing)}"
            )
        out[entry["path"]] = entry
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main", help="ref to diff against")
    args = parser.parse_args()

    files = [f.replace("\\", "/") for f in changed_files(args.base)]
    exceptions = load_exceptions()

    violations: list[str] = []
    allowed_by_exception: list[str] = []

    for path in files:
        if not matches(path, PROTECTED):
            continue
        if path in PERMITTED_EDITS:
            continue
        if matches(path, NEVER_EXCEPTABLE):
            violations.append(f"{path} (no exception may cover this path)")
            continue
        if path in exceptions:
            allowed_by_exception.append(path)
            continue
        violations.append(path)

    for path in allowed_by_exception:
        entry = exceptions[path]
        print(f"exception allowed: {path} — {entry['reason']} ({entry['approval_reference']})")

    if violations:
        print("\nProtected paths changed:", file=sys.stderr)
        for path in violations:
            print(f"  {path}", file=sys.stderr)
        print(
            "\nThe operator application is additive. Business logic, stage contracts, "
            "canonical schemas, taxonomies, and configuration are read, never edited by "
            "the build.\n"
            "If a change here is genuinely required, record it in "
            "docs/ui/IMPLEMENTATION_DECISIONS.md and add an owner-approved entry to "
            "docs/ui/BOUNDARY_EXCEPTIONS.json.",
            file=sys.stderr,
        )
        return 1

    print(f"protected boundaries intact ({len(files)} changed file(s) checked)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
