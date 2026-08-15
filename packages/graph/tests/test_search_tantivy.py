"""Tantivy-specific searcher tests (Phase 2 + Phase 3 dirty integration)."""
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
        "all_flag": False,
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


def test_dirty_marker_triggers_inline_rebuild_small_tracker(tmp_path: Path, monkeypatch, capsys) -> None:
    """Tracker < 500 entries: search rebuilds inline, no stale warning."""
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-A", "bug", "auth")
    from tracker.services.index_builder import is_dirty, mark_dirty
    mark_dirty(td)
    assert is_dirty(td)
    monkeypatch.setattr("tracker.commands.search.find_tracker_root", lambda: td)
    cmd_search(_args(query="auth"))
    captured = capsys.readouterr()
    assert "index may be stale" not in captured.err
    assert not is_dirty(td)


def test_dirty_marker_triggers_warning_large_tracker(tmp_path: Path, monkeypatch, capsys) -> None:
    """Tracker >= 500 entries: search prints loud warning, no inline rebuild."""
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-A", "bug", "auth")
    rebuild(td)
    from tracker.services.index_builder import mark_dirty
    mark_dirty(td)
    # Bypass the real count by mocking.
    monkeypatch.setattr("tracker.services.index_builder.entry_count", lambda p: 600)
    monkeypatch.setattr("tracker.commands.search.find_tracker_root", lambda: td)
    cmd_search(_args(query="auth"))
    captured = capsys.readouterr()
    assert "index stale" in captured.err


def test_skip_auto_rebuild_env_var_small_tracker(tmp_path: Path, monkeypatch, capsys) -> None:
    """TRACKER_SKIP_AUTO_REBUILD=1 prevents inline rebuild and warns."""
    td = _mk_tracker(tmp_path)
    _add_entry(td, "BUG-A", "bug", "auth")
    rebuild(td)
    from tracker.services.index_builder import mark_dirty
    mark_dirty(td)
    monkeypatch.setenv("TRACKER_SKIP_AUTO_REBUILD", "1")
    monkeypatch.setattr("tracker.commands.search.find_tracker_root", lambda: td)
    cmd_search(_args(query="auth"))
    captured = capsys.readouterr()
    assert "TRACKER_SKIP_AUTO_REBUILD" in captured.err


def test_create_command_marks_dirty(tmp_path: Path, monkeypatch) -> None:
    """`tracker create` calls mark_dirty after successful write."""
    td = _mk_tracker(tmp_path)
    rebuild(td)
    from tracker.services.index_builder import clear_dirty, is_dirty
    clear_dirty(td)
    monkeypatch.setattr("tracker._utils.find_tracker_root", lambda: td)
    from tracker.commands.create import cmd_create
    args = type("A", (), {
        "type": "bug", "name": "phase3 dirty test",
        "summary": "x", "status": "PROPOSED",
        "tags": [], "priority": None, "severity": None, "effort": None,
        "owner": None, "description": "desc",
    })()
    cmd_create(args)
    assert is_dirty(td)


def test_init_calls_ensure_tantivy(tmp_path: Path, monkeypatch) -> None:
    """`tracker init` calls ensure_tantivy after rebuilding."""
    called = {"count": 0}

    def fake_ensure(verbose: bool = True) -> bool:
        called["count"] += 1
        return True

    monkeypatch.setattr(
        "tracker.services.tantivy_installer.ensure_tantivy", fake_ensure
    )
    monkeypatch.setattr("tracker.commands.rebuild.cmd_rebuild", lambda a: None)

    target = tmp_path / "tracker"
    target.mkdir()
    args = type("A", (), {"path": str(target), "tracker_dir": None})()

    from tracker.commands.init import cmd_init
    cmd_init(args)
    assert called["count"] == 1

# ---- Phase A regression: invalid field token does not crash tantivy ----


def test_tantivy_invalid_field_token_does_not_crash(tmp_path: Path) -> None:
    """`tag:auth` (singular) used to crash tantivy; now gracefully degrades."""
    td = _indexed_tracker(tmp_path)
    s = make_searcher(td)
    # Should NOT raise. The unknown `tag` field is stripped; remaining
    # terms still match.
    results = s.search("tag:auth schema")
    assert isinstance(results, list)


def test_tantivy_mixed_valid_and_invalid_fields(tmp_path: Path) -> None:
    """`tag:auth` is stripped but `type:bug` survives."""
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-MIXED1", "bug", "auth flow", status="OPEN")
    _add_entry(td, "FEAT-MIXED1", "feature", "auth flow", status="OPEN")
    rebuild(td)
    s = make_searcher(td)
    # `tag` is invalid (field is `tags`), but `type:bug` is valid and matches.
    results = s.search("tag:auth type:bug")
    ids = {r["id"] for r in results}
    assert "BUG-MIXED1" in ids
    assert "FEAT-MIXED1" not in ids


def test_tantivy_all_valid_field_scoping(tmp_path: Path) -> None:
    """All-valid field tokens: no stripping needed; normal scoring applies."""
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-DONE1", "bug", "schema migration", status="DONE")
    _add_entry(td, "BUG-OPEN1", "bug", "schema migration", status="OPEN")
    rebuild(td)
    s = make_searcher(td)
    results = s.search("+status:done +type:bug")
    ids = {r["id"] for r in results}
    assert "BUG-DONE1" in ids
    assert "BUG-OPEN1" not in ids


def test_tantivy_invalid_field_only_returns_clean_message(tmp_path: Path) -> None:
    """If user supplies only invalid field tokens, raise with a clean message."""
    td = _indexed_tracker(tmp_path)
    _add_entry(td, "BUG-X1", "bug", "schema", status="OPEN")
    rebuild(td)
    s = make_searcher(td)
    # After stripping `bogusfield:foo` we're left with `*` (match-all).
    # This must not raise even though the only token was invalid.
    results = s.search("bogusfield:foo")
    assert isinstance(results, list)


def test_strip_invalid_field_tokens_helper() -> None:
    """Unit test for the sanitizer function."""
    from tracker.services.searcher import _strip_invalid_field_tokens

    valid = {"title", "body", "tags", "status", "type"}

    # No invalid tokens → unchanged
    q, off = _strip_invalid_field_tokens("auth", valid)
    assert q == "auth"
    assert off == ""

    # Single invalid token is stripped; offending captured
    q, off = _strip_invalid_field_tokens("tag:auth schema", valid)
    assert "tag:auth" not in q
    assert off == "tag"
    assert "schema" in q

    # Valid tokens survive
    q, off = _strip_invalid_field_tokens("type:bug status:open", valid)
    assert q == "type:bug status:open"
    assert off == ""

    # Mixed: invalid stripped, valid survives
    q, off = _strip_invalid_field_tokens("bogus:x type:bug", valid)
    assert q == "type:bug"
    assert off == "bogus"

    # Quoted phrases preserved verbatim (not parsed as field tokens)
    q, off = _strip_invalid_field_tokens('"race condition"', valid)
    assert q == '"race condition"'
    assert off == ""


# ---- Phase D regression: default template uses SCHEMA_CURRENT ----


def test_init_default_template_uses_schema_current(tmp_path: Path, monkeypatch) -> None:
    """`tracker init` writes a _template.md with the current SCHEMA constant."""
    from tracker.models.schema import SCHEMA_CURRENT
    from tracker.commands.init import cmd_init

    td = tmp_path / "tracker"
    td.mkdir()
    args = type("A", (), {"path": str(td), "tracker_dir": None})()
    monkeypatch.setattr("tracker.commands.rebuild.cmd_rebuild", lambda a: None)
    cmd_init(args)
    template = (td / "_template.md").read_text(encoding="utf-8")
    assert f"SCHEMA: {SCHEMA_CURRENT}" in template
    assert "SCHEMA: 3" not in template


def test_init_default_template_assets_matches(tmp_path: Path) -> None:
    """Bundled assets/_template.md is aligned with SCHEMA_CURRENT."""
    from pathlib import Path
    from tracker.models.schema import SCHEMA_CURRENT

    assets_template = Path("assets/_template.md")
    if not assets_template.exists():
        pytest.skip("assets/_template.md not present in repo")
    content = assets_template.read_text(encoding="utf-8")
    assert f"SCHEMA: {SCHEMA_CURRENT}" in content

