"""Phase 3 migration tests."""
import argparse
from pathlib import Path

from tracker.commands.migrate import cmd_migrate
from tracker.parsers.frontmatter import scan_entries


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks"):
        (td / sub).mkdir()
    return td


def _make_args() -> argparse.Namespace:
    return argparse.Namespace()


def _hand_write_legacy_entry(td: Path, *, type_: str, eid: str, name: str,
                             relations: dict | None = None,
                             status: str = "PROPOSED") -> Path:
    folder = "features" if type_ == "epic" else ("tasks" if type_ == "doc" else "bugs")
    target_dir = td / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{eid}-{name.replace(' ', '-').lower()}.md"
    rels_block = "RELATIONS: {}"
    if relations:
        rels_lines = "\n".join(f"  {k}:\n  - {v}" for k, v in relations.items())
        rels_block = f"RELATIONS:\n{rels_lines}"
    text = f"""---
SCHEMA: 3
FORMAT: project-tracker
ID: {eid}
TYPE: {type_}
STATUS: {status}
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS: null
{rels_block}
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-01-01T00:00:00+00:00'
UPDATED_AT: '2026-01-01T00:00:00+00:00'
---

# {name}

body text
"""
    path.write_text(text, encoding="utf-8")
    return path


def test_migrate_converts_epic_to_feature_with_tag(tmp_path):
    td = _mk_tracker(tmp_path)
    _hand_write_legacy_entry(td, type_="epic", eid="EPIC-01LEGACYYYYYYYYYYYYYYY", name="legacy epic")
    cmd_migrate(_make_args(), tracker_dir=td)
    entries = scan_entries(td)
    features = [e for e in entries if (e["metadata"].get("TYPE") or "").lower() == "feature"]
    assert len(features) == 1
    new_meta = features[0]["metadata"]
    assert new_meta["RELATIONS"]["supersedes"] == ["EPIC-01LEGACYYYYYYYYYYYYYYY"]
    assert "epic" in (new_meta.get("TAGS") or [])


def test_migrate_converts_doc_to_task_with_tag(tmp_path):
    td = _mk_tracker(tmp_path)
    _hand_write_legacy_entry(td, type_="doc", eid="DOC-01LEGACYZZZZZZZZZZZZZZZ", name="legacy doc")
    cmd_migrate(_make_args(), tracker_dir=td)
    entries = scan_entries(td)
    tasks = [e for e in entries if (e["metadata"].get("TYPE") or "").lower() == "task"]
    assert len(tasks) == 1
    new_meta = tasks[0]["metadata"]
    assert new_meta["RELATIONS"]["supersedes"] == ["DOC-01LEGACYZZZZZZZZZZZZZZZ"]
    assert "doc" in (new_meta.get("TAGS") or [])


def test_migrate_rewrites_relations(tmp_path):
    td = _mk_tracker(tmp_path)
    _hand_write_legacy_entry(
        td, type_="epic", eid="EPIC-01LEGACYXXXXXXXXXXXXX1", name="r epic",
        relations={"epic": "EPIC-01LEGACYXXXXXXXXXXXXX2"},
    )
    _hand_write_legacy_entry(td, type_="epic", eid="EPIC-01LEGACYXXXXXXXXXXXXX2", name="r epic target")
    cmd_migrate(_make_args(), tracker_dir=td)
    entries = scan_entries(td)
    features = [e for e in entries if (e["metadata"].get("TYPE") or "").lower() == "feature"]
    target_ids = {f["metadata"]["RELATIONS"]["supersedes"][0] for f in features}
    assert "EPIC-01LEGACYXXXXXXXXXXXXX1" in target_ids
    src = next(f for f in features if f["metadata"]["RELATIONS"]["supersedes"] == ["EPIC-01LEGACYXXXXXXXXXXXXX1"])
    part_of = src["metadata"]["RELATIONS"].get("part_of", [])
    assert "FEAT-01LEGACYXXXXXXXXXXXXX2" in part_of


def test_migrate_is_idempotent(tmp_path):
    td = _mk_tracker(tmp_path)
    _hand_write_legacy_entry(td, type_="epic", eid="EPIC-01LEGACYIDEMPOTENTXXXX", name="idempotent")
    cmd_migrate(_make_args(), tracker_dir=td)
    before = len([p for p in td.rglob("*.md")])
    cmd_migrate(_make_args(), tracker_dir=td)
    after = len([p for p in td.rglob("*.md")])
    assert before == after, f"idempotent migration changed file count: {before} -> {after}"


def test_migrate_preserves_original(tmp_path):
    td = _mk_tracker(tmp_path)
    path = _hand_write_legacy_entry(td, type_="epic", eid="EPIC-01PRESERVEDXXXXXXXXX", name="preserved")
    body_before = path.read_text(encoding="utf-8")
    cmd_migrate(_make_args(), tracker_dir=td)
    body_after = path.read_text(encoding="utf-8")
    assert body_before == body_after, "migrate must not modify the original entry bytes"
