import argparse
from pathlib import Path

from tracker.commands.new import create_entry
from tracker.parsers.frontmatter import scan_entries


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks", "epics", "docs"):
        (td / sub).mkdir()
    return td


def _get_head_id(entries):
    superseded = set()
    for e in entries:
        rels = e["metadata"].get("RELATIONS", {}) or {}
        for parent in rels.get("supersedes", []):
            superseded.add(parent)
    heads = [e["metadata"]["ID"] for e in entries if e["metadata"]["ID"] not in superseded]
    return heads


def test_create_entry_is_scanned(tmp_path):
    td = _mk_tracker(tmp_path)
    result = create_entry(td, "bug", "Test bug", description="something broken")
    entries = scan_entries(td)
    assert any(e["metadata"]["ID"] == result["id"] for e in entries)


def test_create_entry_schema3(tmp_path):
    td = _mk_tracker(tmp_path)
    result = create_entry(td, "bug", "Test schema", description="schema check")
    entries = scan_entries(td)
    entry = next(e for e in entries if e["metadata"]["ID"] == result["id"])
    assert entry["metadata"]["SCHEMA"] == 3
    assert entry["metadata"]["ID"].startswith("BUG-")
    assert len(entry["metadata"]["ID"].split("-")[1]) == 26

def test_update_creates_new_entry_with_supersedes(tmp_path):
    td = _mk_tracker(tmp_path)
    root = create_entry(td, "bug", "First version", description="initial")
    entries_before = scan_entries(td)
    parent_id = root["id"]

    updated = create_entry(td, "bug", "Updated version", supersedes=parent_id, status="IN_PROGRESS", note="now in progress")
    entries_after = scan_entries(td)
    assert len(entries_after) == len(entries_before) + 1

    new_entry = next(e for e in entries_after if e["metadata"]["ID"] == updated["id"])
    supersedes = new_entry["metadata"].get("RELATIONS", {}).get("supersedes", [])
    assert parent_id in supersedes

def test_chain_heads_in_graph(tmp_path):
    td = _mk_tracker(tmp_path)
    root = create_entry(td, "bug", "Chain test", description="first")
    v2 = create_entry(td, "bug", "Chain test v2", supersedes=root["id"], status="IN_PROGRESS", note="v2")
    create_entry(td, "bug", "Chain test v3", supersedes=v2["id"], status="DONE", note="v3")

    from tracker.services.graph_builder import GraphBuilder
    entries = scan_entries(td)
    graph = GraphBuilder(entries, tracker_dir=td).build()

    assert root["id"] in graph.chain_heads
    assert graph.chain_heads[root["id"]] != root["id"]


def test_validator_accepts_schema3(tmp_path):
    td = _mk_tracker(tmp_path)
    create_entry(td, "bug", "Valid schema 3", description="a valid entry")
    from tracker.services.validator import TrackerValidator
    report = TrackerValidator(td).validate()
    assert report["valid"]

def test_validator_warns_on_chain_fork(tmp_path):
    td = _mk_tracker(tmp_path)
    root = create_entry(td, "bug", "Forked", description="root")
    create_entry(td, "bug", "Branch A", supersedes=root["id"], status="IN_PROGRESS", note="a")
    create_entry(td, "bug", "Branch B", supersedes=root["id"], status="BLOCKED", note="b")

    from tracker.services.validator import TrackerValidator
    report = TrackerValidator(td).validate()
    fork_warnings = [w for w in report["warnings"] if "fork" in w.get("issue", "").lower()]
    assert len(fork_warnings) >= 1
