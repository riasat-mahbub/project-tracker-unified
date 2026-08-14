from pathlib import Path

from tracker.commands.new import create_entry


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks", "epics", "docs"):
        (td / sub).mkdir()
    return td


def test_stats_dedup_chain_heads(tmp_path):
    td = _mk_tracker(tmp_path)
    root = create_entry(td, "bug", "Bug A", description="a")
    v2 = create_entry(td, "bug", "Bug A v2", supersedes=root["id"], status="IN_PROGRESS", note="v2")
    create_entry(td, "bug", "Bug A done", supersedes=v2["id"], status="DONE", note="done")
    create_entry(td, "feature", "Feature standalone", description="f")

    from tracker import Tracker
    t = Tracker(tmp_path)
    stats = t.stats()
    assert "active" in stats
    active_bugs = stats["active"]["by_type"].get("bug", 0)
    active_features = stats["active"]["by_type"].get("feature", 0)
    assert active_bugs == 1
    assert active_features == 1
    assert stats["active_total"] == 2


def test_stats_no_chain_single_entry(tmp_path):
    td = _mk_tracker(tmp_path)
    create_entry(td, "bug", "Single bug", description="lone")
    from tracker import Tracker
    t = Tracker(tmp_path)
    stats = t.stats()
    assert stats["active"]["by_type"].get("bug", 0) == 1
    assert stats["active_total"] == 1
