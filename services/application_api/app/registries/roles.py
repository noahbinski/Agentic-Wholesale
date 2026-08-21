"""Roles, the permission matrix, and separation-of-duties pairs.

Parsed from ``shared/taxonomies/roles_and_permissions.md``. The plan is explicit
that role names are used verbatim and that no bypass role is invented: there is
no ADMIN here because there is no ADMIN there.

The matrix cells use the taxonomy's own vocabulary - A approve, X execute,
R read, and an em dash for no access - and are exposed unchanged so the access
screen shows what the document says rather than a re-derivation of it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any

from ..settings import get_settings

TAXONOMY_PATH = "shared/taxonomies/roles_and_permissions.md"

_ROLE_ROW = re.compile(r"^\|\s*`([A-Z][A-Z0-9_]*)`\s*\|\s*(.+?)\s*\|\s*$")
_MATRIX_HEADER = re.compile(r"^\|\s*Action\s*\|(.+)\|\s*$")
_SOD_BULLET = re.compile(r"^\s*[-*]\s+(.+?)\.?\s*$")

_ACCESS_MEANING = {
    "A": "APPROVE",
    "X": "EXECUTE",
    "R": "READ",
    "—": "NONE",
    "-": "NONE",
}

# Column abbreviations in the matrix header, mapped to the role identifiers in
# the roles table. The document abbreviates for width; the API does not.
_COLUMN_TO_ROLE = {
    "PRINCIPAL": "PRINCIPAL_OPERATOR",
    "LEGAL": "LEGAL_COMPLIANCE_OWNER",
    "ACQ_LEAD": "ACQUISITIONS_LEAD",
    "ACQ_OP": "ACQUISITIONS_OPERATOR",
    "DISPO": "DISPOSITION_LEAD",
    "TC": "TRANSACTION_COORDINATOR",
    "SOURCE": "SOURCE_OWNER",
    "DATA": "DATA_ENGINEER",
    "FINANCE": "FINANCE_OWNER",
    "SECURITY": "SECURITY_OWNER",
    "COUNSEL": "EXTERNAL_COUNSEL",
    "TITLE": "EXTERNAL_TITLE_PARTNER",
    "AUDITOR": "READ_ONLY_AUDITOR",
}


@dataclass(frozen=True)
class Role:
    role_id: str
    owns: str


@dataclass(frozen=True)
class PermissionRow:
    action: str
    grants: dict[str, str]
    """role_id -> APPROVE | EXECUTE | READ | NONE"""


@dataclass(frozen=True)
class RoleRegistry:
    roles: tuple[Role, ...]
    matrix: tuple[PermissionRow, ...]
    separation_of_duties: tuple[str, ...]
    never_held_by_model: tuple[str, ...]
    source_path: str
    content_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_path": self.source_path,
            "content_sha256": self.content_sha256,
            "roles": [{"role_id": r.role_id, "owns": r.owns} for r in self.roles],
            "matrix": [{"action": r.action, "grants": r.grants} for r in self.matrix],
            "separation_of_duties": list(self.separation_of_duties),
            "never_held_by_model": list(self.never_held_by_model),
        }


def parse(markdown: str) -> RoleRegistry:
    lines = markdown.splitlines()
    roles: list[Role] = []
    matrix: list[PermissionRow] = []
    sod: list[str] = []
    columns: list[str] = []

    section = ""
    for line in lines:
        if line.startswith("## "):
            section = line[3:].strip()
            continue

        if section == "Roles":
            row = _ROLE_ROW.match(line)
            if row:
                roles.append(Role(role_id=row.group(1), owns=row.group(2).strip()))
            continue

        if section == "Permission matrix":
            header = _MATRIX_HEADER.match(line)
            if header:
                columns = [c.strip() for c in header.group(1).split("|") if c.strip()]
                continue
            if not columns or not line.startswith("|") or set(line) <= set("|- "):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) != len(columns) + 1:
                continue
            action = cells[0].strip()
            if not action or action == "Action":
                continue
            grants: dict[str, str] = {}
            for column, cell in zip(columns, cells[1:], strict=False):
                role_id = _COLUMN_TO_ROLE.get(column, column)
                grants[role_id] = _ACCESS_MEANING.get(cell, "NONE")
            matrix.append(PermissionRow(action=action, grants=grants))
            continue

        if section == "Separation of duties":
            bullet = _SOD_BULLET.match(line)
            if bullet and not bullet.group(1).startswith("See "):
                sod.append(bullet.group(1).strip())

    return RoleRegistry(
        roles=tuple(roles),
        matrix=tuple(matrix),
        separation_of_duties=tuple(sod),
        # Stated in the taxonomy's "Agent permissions" section. Reproduced as a
        # structured list because the UI must never render a control for any of
        # them, and a list the code can iterate is checkable.
        never_held_by_model=(
            "market activation",
            "source enablement",
            "eligibility override",
            "send",
            "signature",
            "amendment",
            "buyer selection",
            "settlement approval",
            "wire",
            "credential",
            "policy change",
        ),
        source_path=TAXONOMY_PATH,
        content_sha256=sha256(markdown.encode("utf-8")).hexdigest(),
    )


_cache: dict[str, RoleRegistry] = {}


def load_registry(root: Path | None = None) -> RoleRegistry:
    root = root or get_settings().workspace_root
    text = (root / TAXONOMY_PATH).read_text(encoding="utf-8")
    key = sha256(text.encode("utf-8")).hexdigest()
    cached = _cache.get(key)
    if cached is None:
        cached = parse(text)
        _cache.clear()
        _cache[key] = cached
    return cached
