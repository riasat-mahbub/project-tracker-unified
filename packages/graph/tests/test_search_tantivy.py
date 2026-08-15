"""Tantivy-specific searcher tests (Phase 2)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tracker.commands.search import cmd_search
from tracker.parsers.frontmatter import write_entry
from tracker.services.index_builder import rebuild
from tracker.services.searcher import BM25FSearcher, TantivySearcher, make_searcher


def _mk_tracker(tmp_path: Path) -> Path:
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks"):
        (td / sub).mkdir()
    return td


def _add_entry(td: Path, eid: str, type_: str, name: str, status: str = "PROPOSED",
               tags: list[str] | None = None,
               relations: dict[str, list[str]] | None = None,
               body: str = "",
               updated_at: str = "2026-01-01T00:00:00Z") -> str:
    metadata = {
        "SCHEMA": 4,
        "ID": eid,
        "TYPE": type_,
        "STATUS": status,
        "NAME": name,
        "TAGS": tags or [],
        "RELATIONS": relations or {},
        "CREATED_AT": "2026-01-01T00:00:00Z",
        "UPDATED_AT": updated_at,
    }
    folder = {"bug": "bugs", "feature": "features", "adr": "decisions", "task": "tasks"}[type_]
    write_entry(td / folder / f"{eid}.md", metadata, body)
    return eid


def _indexed_tracker(tmp_path: Path) -> Path:
    td = _mk_tracker(tmp_path)
    rebuild(td)
    return td


def _args(query: str = "auth", **overrides) -> object:
    defaults = {
        "query": query,
        "type_filter": None,
        "status_filter": None,
        "verified_by": None,
        "all": False,
        "limit": 25,
        "format": "table",
        "sort": "relevance",
        "fixes": None,
        "part_of": None,
        "depends_on": None,
        "blocks": None,
        "related": None,
    }
    defaults.update(overrides)
    return type("A", (), defaults)()


def test_make_searcher_returns_tantivy_when_available(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    s = make_searcher(td)
    assert isinstance(s, TantivySearcher)
    assert not isinstance(s, BM25FSearcher)


def test_tantivy_multi_word_match(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-001", "bug", "Auth race condition",
               body="authentication tokens expire mid-session")
    _add_entry(td, "BUG-002", "bug", "Login crash", body="login redirect loop")
    rebuild(td)
    s = TantivySearcher(td)
    ids = [r["id"] for r in s.search("auth race")]
    assert "BUG-001" in ids


def test_tantivy_no_results(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-001", "bug", "Auth bug")
    rebuild(td)
    s = TantivySearcher(td)
    assert s.search("nonexistentwordzzz") == []


def test_tantivy_id_prefix_lookup(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-01J5QABCDEFGHJKMNPQRSTVWX", "bug", "Long ID bug")
    rebuild(td)
    s = TantivySearcher(td)
    results = s.search("BUG-01J5Q")
    assert len(results) == 1
    assert results[0]["id"] == "BUG-01J5QABCDEFGHJKMNPQRSTVWX"


def test_tantivy_id_prefix_ignored_on_multi_word_query(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-01J5QABCDEFGHJKMNPQRSTVWX", "bug", "Auth race")
    rebuild(td)
    s = TantivySearcher(td)
    ids = [r["id"] for r in s.search("BUG-01J5Q auth")]
    assert "BUG-01J5QABCDEFGHJKMNPQRSTVWX" in ids


def test_tantivy_id_prefix_ambiguous(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-01J5QAAAA00000000000000A", "bug", "first")
    _add_entry(td, "BUG-01J5QAAAA00000000000000B", "bug", "second")
    rebuild(td)
    s = TantivySearcher(td)
    with pytest.raises(ValueError):
        s.search("BUG-01J5QAAAA00000000000000")


def test_tantivy_chain_head_excludes_superseded(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-A", "bug", "first")
    _add_entry(td, "BUG-B", "bug", "second", relations={"supersedes": ["BUG-A"]})
    rebuild(td)
    s = TantivySearcher(td)
    ids = [r["id"] for r in s.search("first second", chain_heads_only=True)]
    assert "BUG-B" in ids
    assert "BUG-A" not in ids


def test_tantivy_all_includes_superseded(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-A", "bug", "common term")
    _add_entry(td, "BUG-B", "bug", "common term", relations={"supersedes": ["BUG-A"]})
    rebuild(td)
    s = TantivySearcher(td)
    ids = {r["id"] for r in s.search("common", chain_heads_only=False)}
    assert {"BUG-A", "BUG-B"}.issubset(ids)


def test_tantivy_chain_fork_two_successors(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-ORIG", "bug", "original")
    _add_entry(td, "BUG-FORK-A", "bug", "fork A", relations={"supersedes": ["BUG-ORIG"]})
    _add_entry(td, "BUG-FORK-B", "bug", "fork B", relations={"supersedes": ["BUG-ORIG"]})
    rebuild(td)
    s = TantivySearcher(td)
    ids = {r["id"] for r in s.search("fork", chain_heads_only=True)}
    assert {"BUG-FORK-A", "BUG-FORK-B"}.issubset(ids)
    assert "BUG-ORIG" not in ids


def test_tantivy_limit_truncates(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    for i in range(10):
        _add_entry(td, f"BUG-{i:03d}", "bug", f"auth bug {i}", body="auth code")
    rebuild(td)
    s = TantivySearcher(td)
    assert len(s.search("auth", limit=3)) == 3


def test_tantivy_filter_by_type_via_query(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-001", "bug", "auth")
    _add_entry(td, "FEAT-001", "feature", "auth")
    rebuild(td)
    s = TantivySearcher(td)
    ids = {r["id"] for r in s.search("auth", type_filter="bug")}
    assert "BUG-001" in ids
    assert "FEAT-001" not in ids


def test_tantivy_filter_by_status_via_query(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-DONE", "bug", "auth", status="DONE")
    _add_entry(td, "BUG-OPEN", "bug", "auth", status="OPEN")
    rebuild(td)
    s = TantivySearcher(td)
    ids = {r["id"] for r in s.search("auth", status_filter="DONE")}
    assert "BUG-DONE" in ids
    assert "BUG-OPEN" not in ids


def test_tantivy_sort_date_descending(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-OLD", "bug", "auth", updated_at="2026-01-01T00:00:00Z")
    _add_entry(td, "BUG-NEW", "bug", "auth", updated_at="2026-06-01T00:00:00Z")
    _add_entry(td, "BUG-MID", "bug", "auth", updated_at="2026-03-01T00:00:00Z")
    rebuild(td)
    s = TantivySearcher(td)
    ids = [r["id"] for r in s.search("auth", sort="date")]
    assert ids.index("BUG-NEW") < ids.index("BUG-MID") < ids.index("BUG-OLD")


def test_tantivy_sort_relevance_default(tmp_path: Path) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-X", "bug", "auth auth auth", body="many mentions")
    _add_entry(td, "BUG-Y", "bug", "auth")
    rebuild(td)
    s = TantivySearcher(td)
    ids = [r["id"] for r in s.search("auth", sort="relevance")]
    assert ids[0] == "BUG-X"


def test_cmd_search_prints_fallback_warning_when_no_tantivy(tmp_path: Path, monkeypatch, capsys) -> None:
    td = _indexed_tracker(tmp_path)
    import tracker.services.searcher as searcher_mod
    monkeypatch.setattr(searcher_mod, "tantivy", None)
    monkeypatch.setattr("tracker.commands.search.find_tracker_root", lambda: td)
    cmd_search(_args(query="auth"))
    captured = capsys.readouterr()
    assert "BM25F fallback mode" in captured.err


def test_cmd_search_json_format(tmp_path: Path, monkeypatch, capsys) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-JSON", "bug", "json test")
    rebuild(td)
    monkeypatch.setattr("tracker.commands.search.find_tracker_root", lambda: td)
    cmd_search(_args(query="json", format="json"))
    captured = capsys.readouterr()
    lines = [ln for ln in captured.out.splitlines() if ln.strip()]
    assert lines
    parsed = [json.loads(ln) for ln in lines]
    assert all("id" in p and "type" in p and "status" in p for p in parsed)


def test_cmd_search_ids_format(tmp_path: Path, monkeypatch, capsys) -> None:
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-IDSONLY", "bug", "ids test")
    rebuild(td)
    monkeypatch.setattr("tracker.commands.search.find_tracker_root", lambda: td)
    cmd_search(_args(query="ids", format="ids"))
    captured = capsys.readouterr()
    assert "BUG-IDSONLY" in captured.out
