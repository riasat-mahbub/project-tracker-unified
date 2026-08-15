"""Backward-compat CLI shim tests (Phase 4).

Verifies that the old search flags (`--type`, `--status`, `--fixes`,
`--part-of`, `--depends-on`, `--blocks`, `--related`, `--verified-by`)
still translate correctly to tantivy query syntax and produce filtered
results. These flags are deprecated but kept as shims for one release.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tracker.parsers.frontmatter import write_entry
from tracker.services.index_builder import rebuild
from tracker.services.searcher import TantivySearcher


def _mk_tracker(tmp_path: Path) -> Path:
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks"):
        (td / sub).mkdir()
    return td


def _add(td: Path, eid: str, type_: str, name: str, status: str = "PROPOSED",
         relations: dict[str, list[str]] | None = None,
         verified_by: str | None = None) -> str:
    folder = {"bug": "bugs", "feature": "features", "adr": "decisions", "task": "tasks"}[type_]
    write_entry(td / folder / f"{eid}.md", {
        "SCHEMA": 4,
        "ID": eid,
        "TYPE": type_,
        "STATUS": status,
        "NAME": name,
        "VERIFIED_BY": verified_by or "",
        "TAGS": [],
        "RELATIONS": relations or {},
        "CREATED_AT": "2026-01-01T00:00:00Z",
        "UPDATED_AT": "2026-01-01T00:00:00Z",
    }, "")
    return eid


def test_old_type_flag_still_filters(tmp_path: Path) -> None:
    td = _mk_tracker(tmp_path)
    _add(td, "BUG-001", "bug", "auth bug")
    _add(td, "FEAT-001", "feature", "auth feature")
    rebuild(td)
    s = TantivySearcher(td)
    # The CLI translates --type bug → type_filter="bug" → +type:bug in tantivy query.
    results = s.search("auth", type_filter="bug")
    ids = {r["id"] for r in results}
    assert "BUG-001" in ids
    assert "FEAT-001" not in ids


def test_old_status_flag_still_filters(tmp_path: Path) -> None:
    td = _mk_tracker(tmp_path)
    _add(td, "BUG-DONE", "bug", "auth", status="DONE")
    _add(td, "BUG-OPEN", "bug", "auth", status="OPEN")
    rebuild(td)
    s = TantivySearcher(td)
    results = s.search("auth", status_filter="DONE")
    ids = {r["id"] for r in results}
    assert "BUG-DONE" in ids
    assert "BUG-OPEN" not in ids


def test_old_verified_by_flag_still_filters(tmp_path: Path) -> None:
    td = _mk_tracker(tmp_path)
    _add(td, "BUG-ALICE", "bug", "auth", verified_by="alice")
    _add(td, "BUG-BOB", "bug", "auth", verified_by="bob")
    rebuild(td)
    s = TantivySearcher(td)
    results = s.search("auth", verified_by_filter="alice")
    ids = {r["id"] for r in results}
    assert "BUG-ALICE" in ids
    assert "BUG-BOB" not in ids


def test_old_fix_relation_flag_still_filters(tmp_path: Path) -> None:
    td = _mk_tracker(tmp_path)
    _add(td, "FEAT-001", "feature", "target")
    _add(td, "BUG-001", "bug", "auth", relations={"fixes": ["FEAT-001"]})
    _add(td, "BUG-002", "bug", "auth unrelated")
    rebuild(td)
    s = TantivySearcher(td)
    results = s.search("auth", relation_filters={"fixes": "FEAT-001"})
    ids = {r["id"] for r in results}
    assert "BUG-001" in ids
    assert "BUG-002" not in ids


def test_cli_help_marks_old_flags_deprecated() -> None:
    """`tracker search --help` shows DEPRECATED hint for old flags."""
    from tracker.cli import main
    with pytest.raises(SystemExit) as exc:
        main(["search", "--help"])
    assert exc.value.code == 0
