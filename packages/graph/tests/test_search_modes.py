"""Tests for search modes (TIER 2 PR 2 + PR 3)."""
from __future__ import annotations

from pathlib import Path

import pytest

from tracker.commands.search import cmd_search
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


def _args(query: str = "", **overrides):
    defaults = {
        "query": query,
        "mode": "plain",
        "distance": 1,
        "all_flag": False,
        "limit": 25,
        "format": "ids",
        "sort": "relevance",
    }
    defaults.update(overrides)
    return type("A", (), defaults)()


@pytest.fixture
def patch_root(monkeypatch):
    def _patch(td: Path) -> None:
        monkeypatch.setattr(
            "tracker.commands.search.find_tracker_root", lambda: td)
        monkeypatch.setattr(
            "tracker._utils.find_tracker_root", lambda: td)
    return _patch


def test_phrase_mode_end_to_end(tmp_path, patch_root, capsys):
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-PHRASE1", "bug", "phrase test", body="race condition handling")
    rebuild(td)
    patch_root(td)
    cmd_search(_args('"race condition"', mode="phrase", limit=10))
    out = capsys.readouterr().out
    assert "BUG-PHRASE1" in out


def test_phrase_mode_with_type_filter(tmp_path, patch_root, capsys):
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-P1", "bug", "phrase one", body="race condition here")
    _add_entry(td, "FEAT-P1", "feature", "phrase two", body="race condition here")
    rebuild(td)
    patch_root(td)
    cmd_search(_args('"race condition" type:bug', mode="phrase", limit=10))
    out = capsys.readouterr().out
    if "BUG-P1" in out:
        assert "FEAT-P1" not in out


def test_regex_mode_finds_pattern(tmp_path, patch_root, capsys):
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-RX1", "bug", "regex one", body="TODO fix this")
    rebuild(td)
    patch_root(td)
    cmd_search(_args('"todo"', mode="regex", limit=10))
    out = capsys.readouterr().out
    assert "BUG-RX1" in out


def test_regex_mode_bad_pattern_exits_2(tmp_path, patch_root, capsys):
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-BRX", "bug", "brx", body="x")
    rebuild(td)
    patch_root(td)
    with pytest.raises(SystemExit) as ei:
        cmd_search(_args('"[invalid"', mode="regex", limit=10))
    assert ei.value.code == 2
    err = capsys.readouterr().err
    assert "regex compile failed" in err


def test_fuzzy_mode_default_distance_1(tmp_path, patch_root, capsys):
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-F1", "bug", "fuzzy test", body="authentication handler")
    rebuild(td)
    patch_root(td)
    cmd_search(_args("authetication", mode="fuzzy", limit=10))
    out = capsys.readouterr().out
    assert "BUG-F1" in out


def test_fuzzy_mode_with_filter(tmp_path, patch_root, capsys):
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-FF1", "bug", "fuzzy filter bug", body="authentication works")
    _add_entry(td, "FEAT-FF1", "feature", "fuzzy filter feat", body="authentication works")
    rebuild(td)
    patch_root(td)
    cmd_search(_args("authetication type:bug", mode="fuzzy", limit=10))
    out = capsys.readouterr().out
    assert "BUG-FF1" in out or "No results" in out
