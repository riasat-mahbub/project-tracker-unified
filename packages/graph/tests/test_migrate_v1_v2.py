"""v1 -> v2 migration tests."""
from pathlib import Path

from tracker.services.migrator import TrackerMigrator, V1_BODY_PLACEHOLDER


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks"):
        (td / sub).mkdir()
    return td


def _write_entry(td: Path, *, eid: str, type_: str, name: str,
                 schema=None, links: str = "", summary: str | None = None,
                 body: str = "real content") -> Path:
    folder = {"bug": "bugs", "feature": "features", "adr": "decisions", "task": "tasks"}.get(type_, "bugs")
    target_dir = td / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{eid}-{name.replace(' ', '-').lower()}.md"
    schema_line = f"SCHEMA: {schema}\n" if schema is not None else ""
    summary_line = f"SUMMARY: {summary}\n" if summary is not None else "SUMMARY: foo\n"
    text = f"""---
{schema_line}ID: {eid}
TYPE: {type_}
STATUS: PROPOSED
{summary_line}LINKS: {links}
---

# {name}

{body}
"""
    path.write_text(text, encoding="utf-8")
    return path


def test_v1_id_zero_padded(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="001", type_="bug", name="literal search")
    TrackerMigrator(td).v1_to_v2()
    moved = list((td / "bugs").glob("*.md"))
    assert any("BUG-001" in p.name for p in moved)


def test_v1_id_already_prefixed_unchanged(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="BUG-001", type_="bug", name="already")
    TrackerMigrator(td).v1_to_v2()
    moved = list((td / "bugs").glob("*.md"))
    assert any("BUG-001" in p.name for p in moved)


def test_v1_links_fix_commit_parsed(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="001", type_="bug", name="with commits", links="fix-commit=abc123")
    TrackerMigrator(td).v1_to_v2()
    moved = list((td / "bugs").glob("*.md"))
    target = next(p for p in moved if "BUG-001" in p.name)
    assert "commits:" in target.read_text()
    assert "abc123" in target.read_text()


def test_v1_links_related_feature_prefixed(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="001", type_="bug", name="ref feat", links="related-feature=002")
    TrackerMigrator(td).v1_to_v2()
    moved = list((td / "bugs").glob("*.md"))
    target = next(p for p in moved if "BUG-001" in p.name)
    text = target.read_text()
    assert "FEAT-002" in text
    assert "related:" in text


def test_v1_links_related_issue_prefixed(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="001", type_="bug", name="ref issue", links="related-issue=003")
    TrackerMigrator(td).v1_to_v2()
    moved = list((td / "bugs").glob("*.md"))
    target = next(p for p in moved if "BUG-001" in p.name)
    text = target.read_text()
    assert "TASK-003" in text


def test_v1_links_unknown_key_to_raw(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="001", type_="bug", name="weird", links="weird-key=val")
    m = TrackerMigrator(td)
    m.v1_to_v2()
    moved = list((td / "bugs").glob("*.md"))
    target = next(p for p in moved if "BUG-001" in p.name)
    text = target.read_text()
    assert "raw:" in text
    assert "weird-key=val" in text
    assert any("unknown link key" in w for w in m.warnings)


def test_v1_summary_dropped(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="001", type_="bug", name="with summary", summary="foo bar")
    TrackerMigrator(td).v1_to_v2()
    moved = list((td / "bugs").glob("*.md"))
    target = next(p for p in moved if "BUG-001" in p.name)
    assert "SUMMARY" not in target.read_text()


def test_v1_idempotent(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="001", type_="bug", name="idempotent")
    m1 = TrackerMigrator(td)
    m1.v1_to_v2()
    files_first = sorted(p.name for p in td.rglob("*.md"))
    m2 = TrackerMigrator(td)
    m2.v1_to_v2()
    files_second = sorted(p.name for p in td.rglob("*.md"))
    assert files_first == files_second


def test_v1_body_placeholder_rewritten(tmp_path):
    td = _mk_tracker(tmp_path)
    path = td / "bugs" / "001-placeholder.md"
    (td / "bugs").mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nID: 001\nTYPE: bug\nSTATUS: PROPOSED\n---\n\n{V1_BODY_PLACEHOLDER}\n",
        encoding="utf-8",
    )
    TrackerMigrator(td).v1_to_v2()
    moved = list((td / "bugs").glob("*.md"))
    target = next(p for p in moved if "BUG-001" in p.name)
    body = target.read_text()
    assert "## Background" in body
    assert V1_BODY_PLACEHOLDER not in body
