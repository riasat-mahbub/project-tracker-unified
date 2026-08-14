import pytest
from pathlib import Path

from tracker.models.idgen import generate_id, resolve_id_prefix, find_entry_path
from tracker.commands.new import create_entry


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks", "epics", "docs"):
        (td / sub).mkdir()
    return td


def test_generate_id_prefix():
    eid = generate_id("bug")
    assert eid.startswith("BUG-")
    assert len(eid) == 30


def test_generate_id_features():
    eid = generate_id("feature")
    assert eid.startswith("FEAT-")


def test_generate_id_adr():
    eid = generate_id("adr")
    assert eid.startswith("ADR-")


def test_generate_id_uniqueness():
    ids = {generate_id("bug") for _ in range(100)}
    assert len(ids) == 100


def test_generate_ids_sortable():
    import time
    ids = [generate_id("bug") for _ in range(5)]
    time.sleep(0.002)
    ids2 = [generate_id("bug") for _ in range(5)]
    all_ids = ids + ids2
    sorted_ids = sorted(all_ids)
    assert sorted_ids[:5] == ids
    assert sorted_ids[5:] == ids2


def test_resolve_id_prefix_exact(tmp_path):
    td = _mk_tracker(tmp_path)
    create_entry(td, "bug", "Test bug", description="x")

    from tracker.parsers.frontmatter import scan_entries
    entries = scan_entries(td)
    eid = entries[0]["metadata"]["ID"]

    resolved = resolve_id_prefix(td, eid)
    assert resolved == eid

    resolved_short = resolve_id_prefix(td, eid[:12])
    assert resolved_short == eid


def test_resolve_id_prefix_ambiguous(tmp_path):
    td = _mk_tracker(tmp_path)
    create_entry(td, "bug", "Test A", description="a")
    create_entry(td, "bug", "Test B", description="b")

    from tracker.parsers.frontmatter import scan_entries
    entries = scan_entries(td)
    common = entries[0]["metadata"]["ID"][:5]
    assert common == entries[1]["metadata"]["ID"][:5]

    with pytest.raises(ValueError, match="Ambiguous prefix"):
        resolve_id_prefix(td, common)


def test_resolve_id_prefix_not_found(tmp_path):
    td = _mk_tracker(tmp_path)
    with pytest.raises(ValueError, match="No entry matches prefix"):
        resolve_id_prefix(td, "NONEXIST-000")


def test_find_entry_path(tmp_path):
    td = _mk_tracker(tmp_path)
    result = create_entry(td, "bug", "Find me", description="look here")
    found = find_entry_path(td, result["id"])
    assert found is not None
    assert found.name.startswith(result["id"])
