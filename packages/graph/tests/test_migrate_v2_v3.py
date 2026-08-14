"""v2 -> v3 migration tests."""
from pathlib import Path

from tracker.services.migrator import TrackerMigrator


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks"):
        (td / sub).mkdir()
    return td


def _write_entry(td: Path, *, eid: str, type_: str, name: str,
                 schema: int = 2, relations: dict | None = None,
                 computed: dict | None = None,
                 summary: str | None = None,
                 body: str = "test body") -> Path:
    folder = {"bug": "bugs", "feature": "features", "adr": "decisions", "task": "tasks"}.get(type_, "bugs")
    target_dir = td / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{eid}-{name.replace(' ', '-').lower()}.md"
    rels_block = "RELATIONS: {}"
    if relations:
        rels_lines = "\n".join(f"  {k}:\n  - {v}" for k, v in relations.items())
        rels_block = f"RELATIONS:\n{rels_lines}"
    comp_block = ""
    if computed:
        comp_lines = "\n".join(f"  {k}:\n  - {v}" for k, v in computed.items())
        comp_block = f"COMPUTED:\n{comp_lines}\n"
    summary_line = f"SUMMARY: {summary}\n" if summary is not None else "SUMMARY: foo\n"
    text = f"""---
SCHEMA: {schema}
ID: {eid}
TYPE: {type_}
STATUS: PROPOSED
{summary_line}{rels_block}
{comp_block}---

# {name}

{body}
"""
    path.write_text(text, encoding="utf-8")
    return path


def test_v2_id_to_ulid(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="BUG-001", type_="bug", name="v2id")
    TrackerMigrator(td).v2_to_v3()
    moved = list((td / "bugs").glob("*.md"))
    target = next(p for p in moved if "BUG-001" not in p.name)
    text = target.read_text()
    assert "SCHEMA: 3" in text
    assert "BUG-" in text
    eid_line = next(l for l in text.split("\n") if l.startswith("ID: "))
    new_id = eid_line.split(": ", 1)[1].strip()
    assert new_id.startswith("BUG-")
    assert len(new_id.split("-", 1)[1]) == 26


def test_v2_cross_reference_updated(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="BUG-001", type_="bug", name="target")
    _write_entry(td, eid="BUG-002", type_="bug", name="referrer", relations={"depends_on": "BUG-001"})
    TrackerMigrator(td).v2_to_v3()
    files = list((td / "bugs").glob("*.md"))
    new_bug_001_id = None
    referrer = None
    for f in files:
        text = f.read_text()
        if "depends_on" in text:
            referrer = f
        else:
            for line in text.split("\n"):
                if line.startswith("ID: "):
                    candidate = line.split(": ", 1)[1].strip()
                    if candidate.startswith("BUG-") and "001" not in candidate and "002" not in candidate:
                        new_bug_001_id = candidate
                    break
    assert new_bug_001_id is not None, "no BUG-001 successor found"
    ref_text = referrer.read_text()
    assert new_bug_001_id in ref_text


def test_v2_computed_dropped(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="BUG-001", type_="bug", name="with computed", computed={"referenced_by": "BUG-002"})
    TrackerMigrator(td).v2_to_v3()
    moved = list((td / "bugs").glob("*.md"))
    target = next(p for p in moved if "BUG-001" not in p.name)
    assert "COMPUTED" not in target.read_text()


def test_v2_summary_dropped(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="BUG-001", type_="bug", name="with summary", summary="legacy summary")
    TrackerMigrator(td).v2_to_v3()
    moved = list((td / "bugs").glob("*.md"))
    target = next(p for p in moved if "BUG-001" not in p.name)
    assert "SUMMARY" not in target.read_text()


def test_v2_relations_preserved(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="EPIC-001", type_="feature", name="container")
    _write_entry(td, eid="BUG-001", type_="bug", name="contained", relations={"epic": "EPIC-001"})
    TrackerMigrator(td).v2_to_v3()
    files = list(td.rglob("*.md"))
    referrer = None
    for f in files:
        text = f.read_text()
        if "epic:" in text and "EPIC-001" not in text.split("ID: ", 1)[1].split("\n", 1)[0]:
            referrer = f
            break
    assert referrer is not None
    text = referrer.read_text()
    assert "epic:" in text
    for line in text.split("\n"):
        if line.strip().startswith("- "):
            assert "EPIC-" in line
            assert "EPIC-001" not in line

def test_v2_idempotent(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="BUG-001", type_="bug", name="idempotent")
    TrackerMigrator(td).v2_to_v3()
    files_first = sorted(p.name for p in td.rglob("*.md"))
    TrackerMigrator(td).v2_to_v3()
    files_second = sorted(p.name for p in td.rglob("*.md"))
    assert files_first == files_second


def test_v2_already_v3_skipped(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_entry(td, eid="BUG-01ABCDEFGHIJKLMNOPQRSTUV", type_="bug", name="already v3")
    m = TrackerMigrator(td)
    m.v2_to_v3()
    assert m.migrated == []
