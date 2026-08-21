"""Draft storage. Explicitly non-canonical until promotion.

A draft is a Layer 4 working artifact. It never competes with ``_config/``: while
a draft exists, the canonical file is unchanged and every gate still reads the
canonical value. Nothing in a draft has any effect on any decision.

Every revision is immutable and written atomically, so a crash mid-write leaves
the previous revision intact rather than a half-serialised one. Concurrency uses
the revision hash as an ETag: two operators editing the same draft get a 412 with
a field-level diff, never a silent last-write-wins.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ..engine_adapter.adapter import get_engine_adapter
from ..settings import get_settings
from ..shared.envelope import utc_now_iso
from ..shared.problems import (
    NotFoundProblem,
    StaleVersionProblem,
    StateConflictProblem,
    ValidationProblem,
)

DRAFT_ID_PATTERN = re.compile(r"^draft_[0-9a-f]{16}$")
LOCK_TTL_MINUTES = 30


def _new_draft_id() -> str:
    return f"draft_{secrets.token_hex(8)}"


def _new_revision_id() -> str:
    return f"rev_{secrets.token_hex(8)}"


def _atomic_write(path: Path, text: str) -> None:
    """Write, fsync, then rename. Never leave a partial file behind."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp-{secrets.token_hex(4)}")
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


@dataclass
class DraftLock:
    owner: str
    acquired_at: str
    expires_at: str

    @property
    def expired(self) -> bool:
        return datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")) < datetime.now(timezone.utc)

    def to_dict(self) -> dict[str, Any]:
        return {
            "owner": self.owner,
            "acquired_at": self.acquired_at,
            "expires_at": self.expires_at,
            "expired": self.expired,
        }


@dataclass
class Draft:
    draft_id: str
    config_key: str
    canonical_path: str
    base_version: str | None
    base_sha256: str | None
    proposed_version: str | None
    proposed_sha256: str | None
    owner: str
    created_at: str
    updated_at: str
    state: str
    """DRAFT | IN_REVIEW | WITHDRAWN | PROMOTED | ARCHIVED"""
    revision_id: str
    lock: DraftLock | None = None
    approval_refs: list[str] = field(default_factory=list)
    validation: dict[str, Any] | None = None
    notes: str = ""

    @property
    def etag(self) -> str:
        """Concurrency token. Bound to the revision, not to wall-clock time."""
        return self.revision_id

    def to_dict(self) -> dict[str, Any]:
        return {
            "draft_id": self.draft_id,
            "config_key": self.config_key,
            "canonical_path": self.canonical_path,
            "base_version": self.base_version,
            "base_sha256": self.base_sha256,
            "proposed_version": self.proposed_version,
            "proposed_sha256": self.proposed_sha256,
            "owner": self.owner,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "state": self.state,
            "revision_id": self.revision_id,
            "etag": self.etag,
            "lock": self.lock.to_dict() if self.lock else None,
            "approval_refs": list(self.approval_refs),
            "validation": self.validation,
            "notes": self.notes,
            "canonical": False,
            "canonical_note": (
                "A draft has no effect on any decision. Gates continue to read the "
                "canonical file until an approved draft is promoted."
            ),
        }


class LocalDraftStore:
    """Default implementation, under ``local_data/config_drafts/`` and gitignored."""

    def __init__(self, root: Path | None = None) -> None:
        settings = get_settings()
        self.root = root or (settings.local_data_root / "config_drafts")

    # --- Paths --------------------------------------------------------------

    def _draft_dir(self, draft_id: str) -> Path:
        if not DRAFT_ID_PATTERN.match(draft_id):
            # Defends the filesystem from a crafted identifier before it is joined.
            raise NotFoundProblem(f"{draft_id!r} is not a draft identifier")
        return self.root / draft_id

    def _manifest_path(self, draft_id: str) -> Path:
        return self._draft_dir(draft_id) / "manifest.json"

    def _revision_dir(self, draft_id: str, revision_id: str) -> Path:
        return self._draft_dir(draft_id) / "revisions" / revision_id

    # --- Reads --------------------------------------------------------------

    def list(self, *, config_key: str | None = None) -> list[Draft]:
        if not self.root.exists():
            return []
        drafts: list[Draft] = []
        for child in sorted(self.root.iterdir()):
            if not child.is_dir() or not DRAFT_ID_PATTERN.match(child.name):
                continue
            try:
                draft = self.get(child.name)
            except NotFoundProblem:
                continue
            if config_key and draft.config_key != config_key:
                continue
            drafts.append(draft)
        return sorted(drafts, key=lambda d: d.updated_at, reverse=True)

    def get(self, draft_id: str) -> Draft:
        path = self._manifest_path(draft_id)
        if not path.exists():
            raise NotFoundProblem(f"draft {draft_id} does not exist")
        raw = json.loads(path.read_text(encoding="utf-8"))
        lock = DraftLock(**raw["lock"]) if raw.get("lock") else None
        return Draft(
            draft_id=raw["draft_id"],
            config_key=raw["config_key"],
            canonical_path=raw["canonical_path"],
            base_version=raw.get("base_version"),
            base_sha256=raw.get("base_sha256"),
            proposed_version=raw.get("proposed_version"),
            proposed_sha256=raw.get("proposed_sha256"),
            owner=raw["owner"],
            created_at=raw["created_at"],
            updated_at=raw["updated_at"],
            state=raw["state"],
            revision_id=raw["revision_id"],
            lock=lock,
            approval_refs=list(raw.get("approval_refs") or []),
            validation=raw.get("validation"),
            notes=raw.get("notes") or "",
        )

    def content(self, draft_id: str, revision_id: str | None = None) -> dict[str, Any]:
        draft = self.get(draft_id)
        revision = revision_id or draft.revision_id
        path = self._revision_dir(draft_id, revision) / "canonical.json"
        if not path.exists():
            raise NotFoundProblem(f"revision {revision} of draft {draft_id} has no stored content")
        return json.loads(path.read_text(encoding="utf-8"))

    def revisions(self, draft_id: str) -> list[dict[str, Any]]:
        directory = self._draft_dir(draft_id) / "revisions"
        if not directory.exists():
            return []
        out: list[dict[str, Any]] = []
        for child in sorted(directory.iterdir()):
            meta = child / "meta.json"
            if meta.exists():
                out.append(json.loads(meta.read_text(encoding="utf-8")))
        return sorted(out, key=lambda r: r.get("created_at", ""), reverse=True)

    def artifact(self, draft_id: str, revision_id: str, name: str) -> dict[str, Any] | None:
        if name not in {"validation", "doctor", "diff"}:
            raise ValidationProblem(f"unknown draft artifact {name!r}")
        path = self._revision_dir(draft_id, revision_id) / f"{name}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    # --- Writes -------------------------------------------------------------

    def create(
        self,
        *,
        config_key: str,
        canonical_path: str,
        base_content: dict[str, Any] | None,
        base_version: str | None,
        base_sha256: str | None,
        content: dict[str, Any],
        owner: str,
        notes: str = "",
    ) -> Draft:
        draft_id = _new_draft_id()
        revision_id = _new_revision_id()
        now = utc_now_iso()
        adapter = get_engine_adapter()

        draft = Draft(
            draft_id=draft_id,
            config_key=config_key,
            canonical_path=canonical_path,
            base_version=base_version,
            base_sha256=base_sha256,
            proposed_version=str(content.get("version")) if content.get("version") else None,
            proposed_sha256=adapter.sha256_of(content),
            owner=owner,
            created_at=now,
            updated_at=now,
            state="DRAFT",
            revision_id=revision_id,
            lock=self._fresh_lock(owner),
            notes=notes,
        )
        self._write_revision(draft, content, base_content, reason="created")
        self._write_manifest(draft)
        return draft

    def update(
        self,
        draft_id: str,
        *,
        content: dict[str, Any],
        actor: str,
        if_match: str,
        notes: str | None = None,
    ) -> Draft:
        draft = self.get(draft_id)
        if draft.state not in {"DRAFT", "IN_REVIEW"}:
            raise StateConflictProblem(
                f"draft {draft_id} is {draft.state} and can no longer be edited"
            )
        if if_match != draft.etag:
            raise StaleVersionProblem(
                "the draft changed since it was loaded",
                versions={
                    "expected": if_match,
                    "actual": draft.etag,
                    "updated_at": draft.updated_at,
                    "updated_by": draft.owner,
                },
            )
        if draft.lock and not draft.lock.expired and draft.lock.owner != actor:
            raise StateConflictProblem(
                f"draft {draft_id} is locked by {draft.lock.owner} until {draft.lock.expires_at}"
            )

        adapter = get_engine_adapter()
        previous = self.content(draft_id)
        draft.revision_id = _new_revision_id()
        draft.updated_at = utc_now_iso()
        draft.proposed_sha256 = adapter.sha256_of(content)
        draft.proposed_version = str(content.get("version")) if content.get("version") else None
        draft.lock = self._fresh_lock(actor)
        # Editing invalidates any review already gathered. Approval binds to a
        # hash; a changed hash is a different thing to approve.
        if draft.state == "IN_REVIEW":
            draft.state = "DRAFT"
            draft.approval_refs = []
        draft.validation = None
        if notes is not None:
            draft.notes = notes
        self._write_revision(draft, content, previous, reason=f"edited by {actor}")
        self._write_manifest(draft)
        return draft

    def record_validation(
        self,
        draft_id: str,
        *,
        validation: dict[str, Any],
        doctor: dict[str, Any] | None = None,
        diff: dict[str, Any] | None = None,
    ) -> Draft:
        draft = self.get(draft_id)
        revision_dir = self._revision_dir(draft_id, draft.revision_id)
        _atomic_write(revision_dir / "validation.json", json.dumps(validation, indent=2, sort_keys=True))
        if doctor is not None:
            _atomic_write(revision_dir / "doctor.json", json.dumps(doctor, indent=2, sort_keys=True))
        if diff is not None:
            _atomic_write(revision_dir / "diff.json", json.dumps(diff, indent=2, sort_keys=True))
        draft.validation = validation
        draft.updated_at = utc_now_iso()
        self._write_manifest(draft)
        return draft

    def set_state(self, draft_id: str, state: str, *, actor: str) -> Draft:
        allowed = {"DRAFT", "IN_REVIEW", "WITHDRAWN", "PROMOTED", "ARCHIVED"}
        if state not in allowed:
            raise ValidationProblem(f"{state!r} is not a draft state")
        draft = self.get(draft_id)
        draft.state = state
        draft.updated_at = utc_now_iso()
        if state in {"WITHDRAWN", "PROMOTED", "ARCHIVED"}:
            draft.lock = None
        self._write_manifest(draft)
        return draft

    def archive(self, draft_id: str, actor: str) -> None:
        self.set_state(draft_id, "ARCHIVED", actor=actor)

    def delete(self, draft_id: str) -> None:
        """Test and reset support only. Archived drafts remain traceable."""
        directory = self._draft_dir(draft_id)
        if directory.exists():
            shutil.rmtree(directory)

    # --- Internals ----------------------------------------------------------

    def _fresh_lock(self, owner: str) -> DraftLock:
        now = datetime.now(timezone.utc)
        return DraftLock(
            owner=owner,
            acquired_at=now.isoformat().replace("+00:00", "Z"),
            expires_at=(now + timedelta(minutes=LOCK_TTL_MINUTES)).isoformat().replace("+00:00", "Z"),
        )

    def _write_revision(
        self,
        draft: Draft,
        content: dict[str, Any],
        previous: dict[str, Any] | None,
        *,
        reason: str,
    ) -> None:
        adapter = get_engine_adapter()
        directory = self._revision_dir(draft.draft_id, draft.revision_id)
        canonical = adapter.canonical_json(content)
        _atomic_write(directory / "canonical.json", json.dumps(content, indent=2, sort_keys=True))
        _atomic_write(directory / "content.sha256", adapter.sha256_of(content))
        _atomic_write(
            directory / "meta.json",
            json.dumps(
                {
                    "revision_id": draft.revision_id,
                    "draft_id": draft.draft_id,
                    "created_at": draft.updated_at,
                    "reason": reason,
                    "content_sha256": adapter.sha256_of(content),
                    "canonical_bytes": len(canonical.encode("utf-8")),
                    "previous_sha256": adapter.sha256_of(previous) if previous is not None else None,
                },
                indent=2,
                sort_keys=True,
            ),
        )

    def _write_manifest(self, draft: Draft) -> None:
        payload = draft.to_dict()
        payload.pop("canonical", None)
        payload.pop("canonical_note", None)
        payload.pop("etag", None)
        if draft.lock:
            payload["lock"] = {
                "owner": draft.lock.owner,
                "acquired_at": draft.lock.acquired_at,
                "expires_at": draft.lock.expires_at,
            }
        _atomic_write(
            self._manifest_path(draft.draft_id), json.dumps(payload, indent=2, sort_keys=True)
        )


_store: LocalDraftStore | None = None


def get_draft_store() -> LocalDraftStore:
    global _store
    if _store is None:
        _store = LocalDraftStore()
    return _store


def reset_draft_store() -> None:
    """Test-only."""
    global _store
    _store = None
