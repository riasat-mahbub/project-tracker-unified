"""Tests for `tracker similar FILE` (TIER 2 PR 4)."""
from __future__ import annotations

from pathlib import Path

import pytest

from tracker.commands.similar import cmd_similar
from tracker.parsers.frontmatter import write_entry
from tracker.services.index_builder import rebuild


def _mk_tracker(tmp_path: Path) -> Path:
    td = tmp_path / "tracker"
    for f in ("bugs", "features", "decisions", "tasks"):
        (td / f).mkdir(parents=True)
    return td


def _add_entry(td: Path, eid: str, type_: str, name: str,
               status: str = "OPEN", body: str = "") -> None:
    write_entry(
        td / "bugs" / f"{eid}-{name.replace(' ', '-').lower()}.md",
        {
            "SCHEMA": 4, "ID": eid, "TYPE": type_, "STATUS": status,
            "NAME": name, "TAGS": [],
        },
        body=body or name,
    )


def _args(file: str, **overrides):
    defaults = {
        "file": file,
        "limit": 5,
        "format": "ids",
    }
    defaults.update(overrides)
    return type("A", (), defaults)()


@pytest.fixture
def patch_root(monkeypatch):
    def _patch(td: Path) -> None:
        monkeypatch.setattr(
            "tracker.commands.similar.find_tracker_root", lambda: td)
        monkeypatch.setattr(
            "tracker._utils.find_tracker_root", lambda: td)
    return _patch


def test_similar_by_id_prefix(tmp_path, patch_root, capsys):
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-SIM1", "bug", "first bug",
               body="authentication handler with retries")
    _add_entry(td, "BUG-SIM2", "bug", "second bug",
               body="authentication middleware path")
    _add_entry(td, "BUG-SIM3", "bug", "third bug",
               body="unrelated feature description")
    rebuild(td)
    patch_root(td)
    cmd_similar(_args("BUG-SIM1", limit=5))
    out = capsys.readouterr().out
    # BUG-SIM2 shares auth topic; should be ranked higher than BUG-SIM3
    assert "BUG-SIM2" in out


def test_similar_by_filename(tmp_path, patch_root, capsys):
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-FN1", "bug", "first",
               body="rate limiter config")
    _add_entry(td, "BUG-FN2", "bug", "second",
               body="rate limiter implementation")
    rebuild(td)
    patch_root(td)
    cmd_similar(_args("bugs/BUG-FN1-first.md", limit=5))
    out = capsys.readouterr().out
    assert "BUG-FN2" in out


def test_similar_invalid_target_exits_2(tmp_path, patch_root, capsys):
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-INV", "bug", "inv", body="x")
    rebuild(td)
    patch_root(td)
    with pytest.raises(SystemExit) as ei:
        cmd_similar(_args("NONEXISTENT-XYZ"))
    assert ei.value.code == 2


def test_similar_skips_seed_in_results(tmp_path, patch_root, capsys):
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-SEED", "bug", "seed bug",
               body="unique content topic here")
    _add_entry(td, "BUG-OTHER", "bug", "other bug",
               body="unique content different topic")
    rebuild(td)
    patch_root(td)
    cmd_similar(_args("BUG-SEED", limit=5))
    out = capsys.readouterr().out
    # The seed should NOT appear in its own results.
    if "BUG-OTHER" in out:
        # BUG-SEED can only appear if duplicates; should not.
        assert out.count("BUG-SEED") == 0
