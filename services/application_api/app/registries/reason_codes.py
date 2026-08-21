"""Reason-code registry, parsed from the canonical taxonomy.

``shared/taxonomies/reason_codes.md`` is the enumerated set. This module reads
it; it does not restate it. A handwritten second list in TypeScript or Python is
the failure mode this exists to prevent - the two drift, and the UI starts
explaining a code the engine no longer emits.

The cache key is the file's content hash, so editing the taxonomy takes effect
without a restart and without a stale explanation surviving the edit.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any

from ..settings import get_settings

TAXONOMY_PATH = "shared/taxonomies/reason_codes.md"

_FAMILY_HEADING = re.compile(r"^##\s+([A-Z][A-Z0-9_]*)\s*$")
_TABLE_ROW = re.compile(r"^\|\s*`([A-Z][A-Z0-9_]*\.[A-Z0-9_]+)`\s*\|\s*(.+?)\s*\|\s*$")
_INLINE_CODE = re.compile(r"`([^`]+)`")

# Families whose codes stop an action outright rather than annotate one. Derived
# from how the taxonomy and the gates use them, and asserted against the taxonomy
# in tests. Presentation only: severity here never changes an engine decision, it
# only decides whether the UI renders a stop or a note.
_HARD_FAMILIES = frozenset(
    {
        "SOURCE_RIGHTS",
        "LICENSE_REGISTRATION",
        "DNC_CONSENT",
        "DISCLOSURE",
        "CONTRACT",
        "FRAUD_SECURITY",
    }
)
_HUMAN_FAMILIES = frozenset({"HUMAN_REVIEW"})


@dataclass(frozen=True)
class ReasonCode:
    code: str
    family: str
    specific: str
    meaning: str
    severity: str
    """HARD | SOFT | HUMAN. Presentation classification only."""
    references: tuple[str, ...]
    """Canonical paths the meaning cites, rendered as links in the drawer."""
    source_path: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "family": self.family,
            "specific": self.specific,
            "meaning": self.meaning,
            "severity": self.severity,
            "references": list(self.references),
            "source_path": self.source_path,
        }


@dataclass(frozen=True)
class ReasonCodeRegistry:
    codes: dict[str, ReasonCode]
    families: tuple[str, ...]
    source_path: str
    content_sha256: str

    def get(self, code: str) -> ReasonCode | None:
        return self.codes.get(code)

    def by_family(self, family: str) -> tuple[ReasonCode, ...]:
        return tuple(c for c in self.codes.values() if c.family == family)

    def unknown(self, codes: list[str]) -> list[str]:
        """Codes the taxonomy does not define.

        A stage emitting one of these fails validation upstream; surfacing it here
        keeps the UI from silently inventing an explanation.
        """
        return [c for c in codes if c not in self.codes]

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_path": self.source_path,
            "content_sha256": self.content_sha256,
            "families": list(self.families),
            "count": len(self.codes),
            "codes": [c.to_dict() for c in self.codes.values()],
        }


def _severity(family: str) -> str:
    if family in _HUMAN_FAMILIES:
        return "HUMAN"
    if family in _HARD_FAMILIES:
        return "HARD"
    return "SOFT"


def parse(markdown: str, *, source_path: str = TAXONOMY_PATH) -> ReasonCodeRegistry:
    codes: dict[str, ReasonCode] = {}
    families: list[str] = []
    current: str | None = None

    for line in markdown.splitlines():
        heading = _FAMILY_HEADING.match(line)
        if heading:
            current = heading.group(1)
            if current not in families:
                families.append(current)
            continue
        row = _TABLE_ROW.match(line)
        if not row or current is None:
            continue
        code, meaning = row.group(1), row.group(2)
        family, _, specific = code.partition(".")
        if family != current:
            # A row filed under the wrong heading is a taxonomy defect, not
            # something to normalise away. Trust the code, record the family
            # it declares, and let the consistency test report the mismatch.
            pass
        references = tuple(
            match
            for match in _INLINE_CODE.findall(meaning)
            if "/" in match or match.endswith((".yaml", ".json", ".md", ".sql"))
        )
        clean_meaning = _INLINE_CODE.sub(r"\1", meaning).strip()
        codes[code] = ReasonCode(
            code=code,
            family=family,
            specific=specific,
            meaning=clean_meaning,
            severity=_severity(family),
            references=references,
            source_path=source_path,
        )

    return ReasonCodeRegistry(
        codes=codes,
        families=tuple(families),
        source_path=source_path,
        content_sha256=sha256(markdown.encode("utf-8")).hexdigest(),
    )


_cache: dict[str, ReasonCodeRegistry] = {}


def load_registry(root: Path | None = None) -> ReasonCodeRegistry:
    root = root or get_settings().workspace_root
    path = root / TAXONOMY_PATH
    text = path.read_text(encoding="utf-8")
    key = sha256(text.encode("utf-8")).hexdigest()
    cached = _cache.get(key)
    if cached is None:
        cached = parse(text)
        _cache.clear()
        _cache[key] = cached
    return cached
