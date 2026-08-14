"""v3 -> v4 migration tests including Bug A and Bug Y regressions."""
from pathlib import Path

from tracker.services.migrator import TrackerMigrator


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks"):
        (td / sub).mkdir()
    return td


def _write_legacy_entry(td: Path, *, type_: str, eid: str, name: str,
                        relations: dict | None = None,
                        status: str = "PROPOSED") -> Path:
    folder = {"bug": "bugs", "feature": "features", "adr": "decisions", "task": "tasks",
              "epic": "features", "doc": "tasks"}.get(type_, "bugs")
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


def _successor_for(entries, parent_id):
    for e in entries:
        if (e["metadata"].get("RELATIONS") or {}).get("supersedes") == [parent_id]:
            return e
    return None


def test_v3_v4_relation_rewrite_in_non_legacy_entry(tmp_path):
    """Bug A: ADR with legacy RELATIONS.epic gets a successor with part_of."""
    td = _mk_tracker(tmp_path)
    parent_path = _write_legacy_entry(
        td, type_="adr", eid="ADR-01LEGACZRZARARARARARARAA",
        name="refs legacy",
        relations={"epic": "EPIC-01LEGACZRZARARARARARARBB"},
    )
    parent_id = "ADR-01LEGACZRZARARARARARARAA"
    TrackerMigrator(td).v3_to_v4()
    from tracker.parsers.frontmatter import scan_entries
    entries = scan_entries(td)
    succ = _successor_for(entries, parent_id)
    assert succ is not None, "no successor for parent"
    tags = succ["metadata"].get("TAGS") or []
    assert "relations-migrated-v4" in tags
    rels = succ["metadata"]["RELATIONS"]
    assert "epic" not in rels
    assert "part_of" in rels


def test_v3_v4_target_follows_to_successor(tmp_path):
    """Bug Y: target reference follows to actual successor ULID, not original prefix-swap."""
    td = _mk_tracker(tmp_path)
    epic_path = _write_legacy_entry(
        td, type_="epic", eid="EPIC-01LEGACZRZARARARARARARBB",
        name="container",
    )
    TrackerMigrator(td).v3_to_v4()
    from tracker.parsers.frontmatter import scan_entries
    entries_after_type = scan_entries(td)
    epic_succ = _successor_for(entries_after_type, "EPIC-01LEGACZRZARARARARARARBB")
    assert epic_succ is not None
    actual_epic_succ_id = epic_succ["metadata"]["ID"]

    _write_legacy_entry(
        td, type_="adr",
        eid="ADR-01LEGACZRZARARARARARARCC",
        name="refs original",
        relations={"epic": "EPIC-01LEGACZRZARARARARARARBB"},
    )
    TrackerMigrator(td).v3_to_v4()
    entries = scan_entries(td)
    adr_succ = _successor_for(entries, "ADR-01LEGACZRZARARARARARARCC")
    assert adr_succ is not None
    part_of = adr_succ["metadata"]["RELATIONS"].get("part_of", [])
    assert actual_epic_succ_id in part_of, (
        f"expected successor id {actual_epic_succ_id} in part_of, got {part_of}"
    )


def test_v3_v4_contains_rewrite(tmp_path):
    td = _mk_tracker(tmp_path)
    parent_id = "EPIC-01LEGACZRZARARARARARARAB"
    _write_legacy_entry(
        td, type_="epic", eid=parent_id, name="c",
        relations={"contains": "ADR-01LEGACZRZARARARARARARAA"},
    )
    TrackerMigrator(td).v3_to_v4()
    from tracker.parsers.frontmatter import scan_entries
    entries = scan_entries(td)
    succ = _successor_for(entries, parent_id)
    assert "part_of" in succ["metadata"]["RELATIONS"]
    assert "contains" not in succ["metadata"]["RELATIONS"]


def test_v3_v4_parent_rewrite(tmp_path):
    td = _mk_tracker(tmp_path)
    parent_id = "EPIC-01LEGACZRZARARARARARARAC"
    _write_legacy_entry(
        td, type_="epic", eid=parent_id, name="p",
        relations={"parent": "FEAT-01LEGACZRZARARARARARARAA"},
    )
    TrackerMigrator(td).v3_to_v4()
    from tracker.parsers.frontmatter import scan_entries
    entries = scan_entries(td)
    succ = _successor_for(entries, parent_id)
    assert "part_of" in succ["metadata"]["RELATIONS"]
    assert "parent" not in succ["metadata"]["RELATIONS"]


def test_v3_v4_children_dropped(tmp_path):
    td = _mk_tracker(tmp_path)
    parent_id = "FEAT-01LEGACZRZARARARARARARAA"
    _write_legacy_entry(
        td, type_="feature", eid=parent_id, name="f",
        relations={"children": "BUG-01LEGACZRZARARARARARARAA"},
    )
    TrackerMigrator(td).v3_to_v4()
    from tracker.parsers.frontmatter import scan_entries
    entries = scan_entries(td)
    succ = _successor_for(entries, parent_id)
    rels = succ["metadata"]["RELATIONS"]
    assert "children" not in rels
    assert "part_of" not in rels


def test_v3_v4_idempotent_relations(tmp_path):
    td = _mk_tracker(tmp_path)
    parent_id = "EPIC-01LEGACZRZARARARARARARAD"
    _write_legacy_entry(
        td, type_="epic", eid=parent_id, name="idem",
        relations={"contains": "ADR-01LEGACZRZARARARARARARAA"},
    )
    TrackerMigrator(td).v3_to_v4()
    files_first = sorted(p.name for p in td.rglob("*.md"))
    TrackerMigrator(td).v3_to_v4()
    files_second = sorted(p.name for p in td.rglob("*.md"))
    assert files_first == files_second


def test_v3_v4_type_migration_idempotent(tmp_path):
    td = _mk_tracker(tmp_path)
    parent_id = "EPIC-01LEGACZRZARARARARARARAE"
    _write_legacy_entry(td, type_="epic", eid=parent_id, name="t")
    TrackerMigrator(td).v3_to_v4()
    files_first = sorted(p.name for p in td.rglob("*.md"))
    TrackerMigrator(td).v3_to_v4()
    files_second = sorted(p.name for p in td.rglob("*.md"))
    assert files_first == files_second


def test_v3_v4_already_v4_skipped(tmp_path):
    td = _mk_tracker(tmp_path)
    from tracker.parsers.frontmatter import format_entry
    target_dir = td / "decisions"
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / "ADR-01ALREADYV4SKIPPED00000.md"
    path.write_text(format_entry(
        {"SCHEMA": 4, "ID": "ADR-01ALREADYV4SKIPPED00000", "TYPE": "adr", "STATUS": "PROPOSED"},
        "body",
    ), encoding="utf-8")
    m = TrackerMigrator(td)
    m.v3_to_v4()
    assert m.migrated == []
