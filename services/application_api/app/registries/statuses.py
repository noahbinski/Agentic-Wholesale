"""Deal statuses and reason-code families, parsed from the canonical taxonomy.

``shared/taxonomies/statuses.md`` is itself deliberately a mirror: it names
``core.deal_status`` in ``data_model/schema.sql`` as the control. The application
therefore reads the taxonomy, and, when a database is connected, verifies the
enum matches rather than assuming it. Until then the taxonomy is the best
available truth and is labelled as such.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any

from ..settings import get_settings

TAXONOMY_PATH = "shared/taxonomies/statuses.md"
STATE_MACHINE_PATH = "shared/taxonomies/deal_state_machine.md"

_FORWARD = re.compile(r"\*\*Forward path\*\*\s*[-—]\s*(.+?)\.", re.DOTALL)
_TERMINAL = re.compile(r"\*\*Terminal and side states\*\*\s*[-—]\s*(.+?)\.", re.DOTALL)
_FAMILIES_SECTION = re.compile(
    r"##\s+Minimum reason-code families\s*\n+(.+?)(?:\n##|\Z)", re.DOTALL
)


def _split(blob: str) -> tuple[str, ...]:
    """Split a comma-separated list of identifiers.

    Trailing sentence punctuation is stripped before matching: the taxonomy
    writes these as prose, so the final entry ends with a full stop and would
    otherwise be silently dropped.
    """
    tokens = []
    for raw in re.split(r"[,\n]", blob):
        token = raw.strip().rstrip(".").strip()
        if token and re.fullmatch(r"[A-Z][A-Z0-9_]*", token):
            tokens.append(token)
    return tuple(tokens)


@dataclass(frozen=True)
class StatusRegistry:
    forward_path: tuple[str, ...]
    terminal_and_side: tuple[str, ...]
    reason_families: tuple[str, ...]
    canonical_enum_source: str
    source_path: str
    content_sha256: str
    verified_against_database: bool = False

    @property
    def all_statuses(self) -> tuple[str, ...]:
        return self.forward_path + self.terminal_and_side

    def to_dict(self) -> dict[str, Any]:
        return {
            "forward_path": list(self.forward_path),
            "terminal_and_side": list(self.terminal_and_side),
            "reason_families": list(self.reason_families),
            "canonical_enum_source": self.canonical_enum_source,
            "source_path": self.source_path,
            "content_sha256": self.content_sha256,
            "verified_against_database": self.verified_against_database,
            "state_machine_path": STATE_MACHINE_PATH,
        }


def parse(markdown: str) -> StatusRegistry:
    forward = _FORWARD.search(markdown)
    terminal = _TERMINAL.search(markdown)
    families = _FAMILIES_SECTION.search(markdown)
    return StatusRegistry(
        forward_path=_split(forward.group(1)) if forward else (),
        terminal_and_side=_split(terminal.group(1)) if terminal else (),
        reason_families=_split(families.group(1)) if families else (),
        canonical_enum_source="data_model/schema.sql:core.deal_status",
        source_path=TAXONOMY_PATH,
        content_sha256=sha256(markdown.encode("utf-8")).hexdigest(),
        verified_against_database=False,
    )


_cache: dict[str, StatusRegistry] = {}


def load_registry(root: Path | None = None) -> StatusRegistry:
    root = root or get_settings().workspace_root
    text = (root / TAXONOMY_PATH).read_text(encoding="utf-8")
    key = sha256(text.encode("utf-8")).hexdigest()
    cached = _cache.get(key)
    if cached is None:
        cached = parse(text)
        _cache.clear()
        _cache[key] = cached
    return cached
