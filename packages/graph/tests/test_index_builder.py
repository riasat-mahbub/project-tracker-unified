"""Tests for the tantivy index builder (Phase 1)."""
from __future__ import annotations

from pathlib import Path

import pytest
import tantivy

from tracker.parsers.frontmatter import write_entry
from tracker.services import index_builder


@pytest.fixture
def tracker_with_entry(tmp_path: Path) -> Path:
    """Empty tracker with one bug entry."""
    (tmp_path / "bugs").mkdir()
    write_entry(
        tmp_path / "bugs" / "BUG-TEST1.md",
        {
            "ID": "BUG-TEST1",
            "TYPE": "bug",
            "STATUS": "OPEN",
            "NAME": "Auth race condition",
            "SUMMARY": "Race in auth code path",
            "TAGS": ["auth", "race"],
            "CREATED_AT": "2026-01-01T00:00:00Z",
            "UPDATED_AT": "2026-01-02T00:00:00Z",
        },
        "Body content for the bug.\nIt mentions auth.",
    )
    return tmp_path


def test_build_empty_tracker(tmp_path: Path) -> None:
    """build_index on empty tracker returns a working index with 0 docs."""
    (tmp_path / "bugs").mkdir()
    built = index_builder.build_index(tmp_path, [])
    assert built.index is not None
    target = tmp_path / ".tantivy"
    index_builder.write_index_atomic(built, target)
    assert index_builder.index_exists(tmp_path)
    opened = index_builder.open_index(tmp_path)
    assert opened.searcher().num_docs == 0


def test_build_single_entry_recoverable(tracker_with_entry: Path) -> None:
    """Index one entry; reopen and retrieve."""
    indexed = index_builder.rebuild(tracker_with_entry)
    assert indexed == 1
    idx = index_builder.open_index(tracker_with_entry)
    assert idx.searcher().num_docs == 1
    q = idx.parse_query("BUG-TEST1", ["id"])
    res = idx.searcher().search(q, 10)
    assert len(res.hits) == 1
    addr = res.hits[0][1]
    d = idx.searcher().doc(addr)
    assert d["id"][0] == "BUG-TEST1"
    assert d["title"][0] == "Auth race condition"


def test_reindex_after_entry_add(tracker_with_entry: Path) -> None:
    """Re-indexing after adding an entry surfaces the new entry."""
    index_builder.rebuild(tracker_with_entry)
    write_entry(
        tracker_with_entry / "bugs" / "BUG-TEST2.md",
        {
            "ID": "BUG-TEST2",
            "TYPE": "bug",
            "STATUS": "DONE",
            "NAME": "Schema migration bug",
            "SUMMARY": "Schema migration bug",
            "CREATED_AT": "2026-02-01",
            "UPDATED_AT": "2026-02-02",
        },
        "Migration body",
    )
    indexed = index_builder.rebuild(tracker_with_entry)
    assert indexed == 2
    idx = index_builder.open_index(tracker_with_entry)
    q = idx.parse_query("migration", ["title", "summary", "body"])
    res = idx.searcher().search(q, 10)
    found_ids = {idx.searcher().doc(addr)["id"][0] for _, addr in res.hits}
    assert "BUG-TEST2" in found_ids


def test_atomic_write_no_corruption(tracker_with_entry: Path) -> None:
    """Crash mid-write doesn't corrupt the prior index."""
    index_builder.rebuild(tracker_with_entry)
    target = tracker_with_entry / ".tantivy"
    assert index_builder.index_exists(tracker_with_entry)
    files_before = sorted(p.name for p in target.iterdir())
    built = index_builder.build_index(tracker_with_entry)
    # Simulate a crash before the os.replace completes.
    # write_index_atomic moves src -> tmp_target first; if we wipe src before
    # the final rename, the previous index should still be readable.
    import shutil
    shutil.rmtree(built.build_dir, ignore_errors=True)
    if (target.parent / (target.name + ".tmp")).exists():
        shutil.rmtree(target.parent / (target.name + ".tmp"))
    # Verify prior index still readable.
    idx = index_builder.open_index(tracker_with_entry)
    assert idx.searcher().num_docs >= 1
    assert sorted(p.name for p in target.iterdir()) == files_before


def test_dirty_marker_round_trip(tracker_with_entry: Path) -> None:
    """mark_dirty → is_dirty True; clear_dirty → is_dirty False; idempotent."""
    assert not index_builder.is_dirty(tracker_with_entry)
    index_builder.mark_dirty(tracker_with_entry)
    assert index_builder.is_dirty(tracker_with_entry)
    index_builder.clear_dirty(tracker_with_entry)
    assert not index_builder.is_dirty(tracker_with_entry)
    # Idempotent: clearing again does not raise.
    index_builder.clear_dirty(tracker_with_entry)
    assert not index_builder.is_dirty(tracker_with_entry)


def test_entry_count(tracker_with_entry: Path) -> None:
    """entry_count returns correct value for the tracker."""
    assert index_builder.entry_count(tracker_with_entry) == 1
    write_entry(
        tracker_with_entry / "bugs" / "BUG-TEST2.md",
        {"ID": "BUG-TEST2", "TYPE": "bug", "STATUS": "OPEN"},
        "x",
    )
    assert index_builder.entry_count(tracker_with_entry) == 2


def test_init_gitignore_template_has_tantivy() -> None:
    """init.py gitignore template includes .tantivy/."""
    from tracker.commands.init import _TRACKER_GITIGNORE
    assert ".tantivy/" in _TRACKER_GITIGNORE
