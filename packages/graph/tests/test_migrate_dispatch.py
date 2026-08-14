"""tracker migrate dispatch tests (Phase 4)."""
from pathlib import Path

from tracker.models.schema import SCHEMA_CURRENT
from tracker.parsers.frontmatter import format_entry, scan_entries
from tracker.services.migrator import TrackerMigrator


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks"):
        (td / sub).mkdir()
    return td


def _write_v1_entry(td, eid, type_, name, links="fix-commit=abc related-feature=002", body="v1 body"):
    folder = {"bug": "bugs", "feature": "features", "adr": "decisions", "task": "tasks"}.get(type_, "bugs")
    target_dir = td / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{eid}-{name.replace(' ', '-').lower()}.md"
    path.write_text(
        f"---\nID: {eid}\nTYPE: {type_}\nSTATUS: PROPOSED\nSUMMARY: legacy\nLINKS: {links}\n---\n\n# {name}\n\n{body}\n",
        encoding="utf-8",
    )
    return path


def _write_v2_entry(td, eid, type_, name, relations=None, body="v2 body"):
    folder = {"bug": "bugs", "feature": "features", "adr": "decisions", "task": "tasks"}.get(type_, "bugs")
    target_dir = td / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{eid}-{name.replace(' ', '-').lower()}.md"
    rels = ""
    if relations:
        rels_lines = "\n".join(f"  {k}:\n  - {v}" for k, v in relations.items())
        rels = f"RELATIONS:\n{rels_lines}\n"
    path.write_text(
        f"---\nSCHEMA: 2\nID: {eid}\nTYPE: {type_}\nSTATUS: PROPOSED\nLINKS: {{commits: ['abc']}}\n{rels}---\n\n# {name}\n\n{body}\n",
        encoding="utf-8",
    )
    return path


def test_dispatch_v1_to_v4_chained(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_v1_entry(td, "001", "bug", "v1 bug")
    _write_v1_entry(td, "002", "feature", "v1 feat")
    _write_v1_entry(td, "003", "task", "v1 task")
    TrackerMigrator(td).run(target=4)
    entries = scan_entries(td)
    ids = {e["metadata"]["ID"] for e in entries}
    ulid_ids = [eid for eid in ids if "-" in eid and len(eid.split("-", 1)[1]) == 26]
    assert len(ulid_ids) >= 1, f"expected ULID IDs after v1->v4 chain, got {ids}"


def test_dispatch_v2_to_v4_chained(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_v2_entry(td, "BUG-001", "bug", "v2 bug")
    _write_v2_entry(td, "FEAT-002", "feature", "v2 feat",
                    relations={"depends_on": "BUG-001"})
    TrackerMigrator(td).run(target=4)
    entries = scan_entries(td)
    ids = {e["metadata"]["ID"] for e in entries}
    ulid_ids = [eid for eid in ids if "-" in eid and len(eid.split("-", 1)[1]) == 26]
    assert len(ulid_ids) >= 2, f"expected ULID IDs after v2->v4 chain, got {ids}"
def test_dispatch_v3_to_v4_partial_state(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_v2_entry(td, "EPIC-001", "feature", "epic v2",
                    relations={"contains": "ADR-001"})
    _write_v2_entry(td, "ADR-001", "adr", "in container")
    TrackerMigrator(td).run(target=4)
    files_after_first = set(p.name for p in td.rglob("*.md"))

    entries_after_first = scan_entries(td)
    container_id = None
    for e in entries_after_first:
        meta = e["metadata"]
        rels = meta.get("RELATIONS") or {}
        if "contains" in rels and e["path"].parent.name == "features":
            container_id = meta["ID"]
            break
    assert container_id is not None, "container not found after first migrate"

    _write_v2_entry(td, "ADR-002", "adr", "refers to container",
                    relations={"epic": container_id})
    TrackerMigrator(td).run(target=4)
    files_after_second = set(p.name for p in td.rglob("*.md"))
    assert len(files_after_second) > len(files_after_first), "second run should have written new successors"


def test_dispatch_already_at_target(tmp_path):
    td = _mk_tracker(tmp_path)
    target_dir = td / "decisions"
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / "ADR-01ALREADYATSCHEMAV4.md"
    path.write_text(format_entry(
        {"SCHEMA": SCHEMA_CURRENT, "ID": "ADR-01ALREADYATSCHEMAV4", "TYPE": "adr", "STATUS": "PROPOSED"},
        "body",
    ), encoding="utf-8")
    m = TrackerMigrator(td)
    report = m.run(target=4)
    assert any("already at schema" in s for s in report["skipped"])
    assert report["migrated"] == []


def test_dispatch_dry_run_no_writes(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_v2_entry(td, "EPIC-001", "feature", "epic dry",
                    relations={"contains": "ADR-001"})
    _write_v2_entry(td, "ADR-001", "adr", "in container")
    files_before = sorted(p.name for p in td.rglob("*.md"))
    m = TrackerMigrator(td, dry_run=True)
    m.run(target=4)
    files_after = sorted(p.name for p in td.rglob("*.md"))
    assert files_before == files_after
    assert len(m.migrated) > 0, "dry-run should report planned migrations"


def test_dispatch_idempotent_chained(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_v1_entry(td, "001", "bug", "chained")
    _write_v1_entry(td, "002", "feature", "chained feat")
    TrackerMigrator(td).run(target=4)
    files_first = sorted(p.name for p in td.rglob("*.md"))
    TrackerMigrator(td).run(target=4)
    files_second = sorted(p.name for p in td.rglob("*.md"))
    assert files_first == files_second


def test_dispatch_default_target_is_current(tmp_path):
    td = _mk_tracker(tmp_path)
    target_dir = td / "decisions"
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / "ADR-01ATDEFAULTSCHEMAV4.md"
    path.write_text(format_entry(
        {"SCHEMA": SCHEMA_CURRENT, "ID": "ADR-01ATDEFAULTSCHEMAV4", "TYPE": "adr", "STATUS": "PROPOSED"},
        "body",
    ), encoding="utf-8")
    m = TrackerMigrator(td)
    report = m.run()
    assert any("already at schema" in s for s in report["skipped"])
