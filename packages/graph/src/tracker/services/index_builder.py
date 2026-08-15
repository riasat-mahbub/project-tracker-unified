"""Tantivy index builder for tracker entries.

Builds a persistent inverted index from .md entry files. Provides atomic write,
dirty marker, and entry-count helpers.
"""
from __future__ import annotations

import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tracker.parsers.frontmatter import scan_entries

try:
    import tantivy
except ImportError:
    tantivy = None  # type: ignore[assignment]


TANTIVY_INDEX_DIR = ".tantivy"
DIRTY_MARKER = ".dirty"

FIELD_BOOSTS = {
    "title": 5.0,
    "summary": 3.0,
    "tags": 2.0,
    "body": 1.0,
}
DEFAULT_FIELDS = ["title", "summary", "body", "tags"]
ENTRY_COUNT_AUTO_REBUILD_THRESHOLD = 500

TEXT_FIELDS = (
    "id", "title", "summary", "body", "tags", "status", "type", "owner",
    "fixes", "part_of", "depends_on", "blocks", "related", "verified_by",
)
INTEGER_FIELDS = ("updated_at", "created_at")


class BuiltIndex:
    """Wraps a tantivy.Index along with the temp dir it was built in.

    tantivy 0.26.0 doesn't expose its on-disk path; we track it ourselves so
    write_index_atomic() can move it into the tracker's .tantivy/ dir.
    """

    def __init__(self, index: "tantivy.Index", build_dir: Path) -> None:
        self.index = index
        self.build_dir = build_dir


def _parse_timestamp(value: Any) -> int:
    """Parse ISO timestamp string to Unix epoch (seconds). Returns 0 on failure."""
    if not value:
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return int(dt.replace(tzinfo=dt.tzinfo or timezone.utc).timestamp())
        except ValueError:
            return 0
    return 0


def _build_entry_doc(entry: dict[str, Any]) -> tantivy.Document:
    """Build a tantivy Document from a parsed entry."""
    meta = entry["metadata"]
    body = entry.get("body", "")
    doc = tantivy.Document()

    def _add_text(field: str, value: str | None) -> None:
        if value:
            doc.add_text(field, value)

    def _add_int(field: str, value: int) -> None:
        doc.add_integer(field, value)

    _add_text("id", str(meta.get("ID", "")))
    _add_text("title", str(meta.get("NAME", "")))
    _add_text("summary", str(meta.get("SUMMARY", "")))
    _add_text("body", body)
    _add_text("status", str(meta.get("STATUS", "")).lower())
    _add_text("type", str(meta.get("TYPE", "")).lower())
    _add_text("owner", str(meta.get("OWNER", "")))
    _add_text("verified_by", str(meta.get("VERIFIED_BY", "")))

    tags = meta.get("TAGS", [])
    if isinstance(tags, list):
        _add_text("tags", " ".join(str(t) for t in tags))

    relations = meta.get("RELATIONS", {}) or {}
    _add_text("fixes", " ".join(relations.get("fixes", []) or []))
    _add_text("part_of", " ".join(relations.get("part_of", []) or []))
    _add_text("depends_on", " ".join(relations.get("depends_on", []) or []))
    _add_text("blocks", " ".join(relations.get("blocks", []) or []))
    _add_text("related", " ".join(relations.get("related", []) or []))

    _add_int("updated_at", _parse_timestamp(meta.get("UPDATED_AT", "")))
    _add_int("created_at", _parse_timestamp(meta.get("CREATED_AT", "")))

    return doc


def build_schema() -> tantivy.Schema:
    """Build the tantivy schema."""
    sb = tantivy.SchemaBuilder()
    for f in TEXT_FIELDS:
        sb.add_text_field(f, stored=True)
    for f in INTEGER_FIELDS:
        sb.add_integer_field(f, stored=True, fast=True)
    return sb.build()


def build_index(tracker_dir: Path, entries: list[dict[str, Any]] | None = None) -> BuiltIndex:
    """Build a fresh tantivy index in a temp dir, fully populated from entries.

    Caller must call write_index_atomic() to persist.
    """
    if tantivy is None:
        raise RuntimeError("tantivy is not installed")

    if entries is None:
        entries = scan_entries(tracker_dir)

    schema = build_schema()

    tmp = tempfile.mkdtemp(prefix="tantivy-build-")
    index = tantivy.Index(schema, path=tmp)
    writer = index.writer(heap_size=15000000)

    for entry in entries:
        try:
            doc = _build_entry_doc(entry)
            writer.add_document(doc)
        except Exception as e:
            entry_id = entry.get("metadata", {}).get("ID", "<unknown>")
            print(f"warning: skipping {entry_id} from index: {e}")

    writer.commit()
    index.reload()
    return BuiltIndex(index=index, build_dir=Path(tmp))


def write_index_atomic(built: BuiltIndex, target_dir: Path) -> None:
    """Atomically move a built tantivy index to target_dir."""
    src = built.build_dir
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    tmp_target = target_dir.parent / (target_dir.name + ".tmp")
    if tmp_target.exists():
        shutil.rmtree(tmp_target)
    if target_dir.exists():
        shutil.rmtree(target_dir)
    shutil.move(str(src), str(tmp_target))
    os.replace(tmp_target, target_dir)


def rebuild(tracker_dir: Path) -> int:
    """Build the index fresh from disk and atomically replace the existing one.

    Returns the number of entries indexed.
    """
    if tantivy is None:
        raise RuntimeError("tantivy is not installed")

    entries = scan_entries(tracker_dir)
    built = build_index(tracker_dir, entries)
    target = tracker_dir / TANTIVY_INDEX_DIR
    write_index_atomic(built, target)
    return len(entries)


def open_index(tracker_dir: Path) -> tantivy.Index:
    """Open the tracker's persistent tantivy index."""
    if tantivy is None:
        raise RuntimeError("tantivy is not installed")
    target = tracker_dir / TANTIVY_INDEX_DIR
    return tantivy.Index.open(str(target))


def mark_dirty(tracker_dir: Path) -> None:
    """Mark the tracker as having unindexed changes (touch .tantivy/.dirty)."""
    index_dir = tracker_dir / TANTIVY_INDEX_DIR
    index_dir.mkdir(parents=True, exist_ok=True)
    (index_dir / DIRTY_MARKER).touch()


def clear_dirty(tracker_dir: Path) -> None:
    """Remove the dirty marker if present."""
    marker = tracker_dir / TANTIVY_INDEX_DIR / DIRTY_MARKER
    try:
        marker.unlink()
    except FileNotFoundError:
        pass


def is_dirty(tracker_dir: Path) -> bool:
    """Return True if a dirty marker is present."""
    marker = tracker_dir / TANTIVY_INDEX_DIR / DIRTY_MARKER
    return marker.exists()


def entry_count(tracker_dir: Path) -> int:
    """Count non-template .md entries in the tracker."""
    return len(scan_entries(tracker_dir))


def index_exists(tracker_dir: Path) -> bool:
    """Return True if a tantivy index exists on disk."""
    if tantivy is None:
        return False
    target = tracker_dir / TANTIVY_INDEX_DIR
    if not target.is_dir():
        return False
    if not any(target.iterdir()):
        return False
    return True
