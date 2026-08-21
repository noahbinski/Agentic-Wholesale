"""Fail when a credential shape appears in a tracked file.

Complements the secret-store tests, which prove no secret leaves the API. This
proves none was committed in the first place.

The scan reads git's index rather than the working tree, so an ignored local
file with a real token in it does not fail the build - and a tracked one does.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PATTERNS: tuple[tuple[str, re.Pattern[str]], None | str] = ()

RULES: list[tuple[str, re.Pattern[str]]] = [
    ("Apify token", re.compile(r"apify_api_[A-Za-z0-9]{20,}")),
    ("OpenAI key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("Anthropic key", re.compile(r"\bsk-ant-[A-Za-z0-9\-_]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("Private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("JSON web token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    (
        "Database URL with a password",
        re.compile(r"postgres(?:ql)?://[^\s:@/]+:(?!\[redacted\])[^\s:@/]{3,}@"),
    ),
]

# Files whose job is to describe these shapes.
ALLOWLIST = {
    "scripts/secret_scan.py",
    "services/application_api/tests/test_secrets.py",
    "apps/web/tests/never-available.test.ts",
    "services/application_api/app/secrets/store.py",
    ".env.application.example",
}

BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".ico", ".woff", ".woff2", ".zip"}


def tracked_files() -> list[str]:
    result = subprocess.run(  # noqa: S603
        ["git", "ls-files"], cwd=str(ROOT), capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        raise SystemExit("git ls-files failed; run this inside the repository")
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def main() -> int:
    findings: list[str] = []
    for relative in tracked_files():
        if relative in ALLOWLIST:
            continue
        path = ROOT / relative
        if path.suffix.lower() in BINARY_SUFFIXES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for label, pattern in RULES:
            for match in pattern.finditer(text):
                line = text[: match.start()].count("\n") + 1
                findings.append(f"{relative}:{line}: {label}")

    if findings:
        print("Credential shapes found in tracked files:", file=sys.stderr)
        for finding in findings:
            print(f"  {finding}", file=sys.stderr)
        print(
            "\nRemove the value, rotate it, and rewrite history if it was pushed. "
            "Credentials belong in the deployment environment or a secret manager.",
            file=sys.stderr,
        )
        return 1

    print("secret scan clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
