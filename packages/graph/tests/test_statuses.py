"""Phase 1 status-vocabulary tests.

VALID_STATUSES expanded to 9 (added WONTFIX, ABANDONED; removed TESTING).
cmd_update requires --note for terminal transitions to WONTFIX, CANCELLED, ABANDONED.
"""
import argparse
from pathlib import Path

import pytest

from tracker.commands.new import create_entry
from tracker.commands.update import cmd_update
from tracker.parsers.frontmatter import scan_entries
from tracker.models.schema import VALID_STATUSES


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks"):
        (td / sub).mkdir()
    return td


def _make_args(**overrides) -> argparse.Namespace:
    base = {
        "id": "BUG-X",
        "status": None,
        "name": None,
        "tags": "",
        "priority": None,
        "severity": None,
        "effort": None,
        "owner": None,
        "note": "",
        "description": "",
    }
    base.update(overrides)
    return argparse.Namespace(**base)


def _root_with_entry(tmp_path: Path, name: str = "Status test") -> str:
    td = _mk_tracker(tmp_path)
    result = create_entry(td, "bug", name, description="initial entry")
    return result["id"], td


def test_valid_statuses_count_is_nine():
    assert len(VALID_STATUSES) == 9
    assert "TESTING" not in VALID_STATUSES
    assert "WONTFIX" in VALID_STATUSES
    assert "ABANDONED" in VALID_STATUSES


def test_update_wontfix_requires_note(tmp_path, monkeypatch):
    parent_id, td = _root_with_entry(tmp_path, "wontfix test")
    monkeypatch.chdir(td.parent)
    args = _make_args(id=parent_id, status="WONTFIX", note="")
    with pytest.raises(SystemExit, match="Cannot set status 'WONTFIX' without a note"):
        cmd_update(args)


def test_update_abandoned_requires_note(tmp_path, monkeypatch):
    parent_id, td = _root_with_entry(tmp_path, "abandoned test")
    monkeypatch.chdir(td.parent)
    args = _make_args(id=parent_id, status="ABANDONED", note="")
    with pytest.raises(SystemExit, match="Cannot set status 'ABANDONED' without a note"):
        cmd_update(args)


def test_update_cancelled_requires_note(tmp_path, monkeypatch):
    parent_id, td = _root_with_entry(tmp_path, "cancelled test")
    monkeypatch.chdir(td.parent)
    args = _make_args(id=parent_id, status="CANCELLED", note="")
    with pytest.raises(SystemExit, match="Cannot set status 'CANCELLED' without a note"):
        cmd_update(args)


def test_update_wontfix_with_note_succeeds(tmp_path, monkeypatch):
    parent_id, td = _root_with_entry(tmp_path, "wontfix note")
    monkeypatch.chdir(td.parent)
    args = _make_args(id=parent_id, status="WONTFIX", note="not worth fixing")
    cmd_update(args)
    entries = scan_entries(td)
    head = max(
        (e for e in entries if e["metadata"]["ID"] != parent_id),
        key=lambda e: e["metadata"].get("CREATED_AT", ""),
    )
    assert head["metadata"]["STATUS"] == "WONTFIX"


def test_update_abandoned_with_note_succeeds(tmp_path, monkeypatch):
    parent_id, td = _root_with_entry(tmp_path, "abandoned note")
    monkeypatch.chdir(td.parent)
    args = _make_args(id=parent_id, status="ABANDONED", note="superseded by other work")
    cmd_update(args)
    entries = scan_entries(td)
    head = max(
        (e for e in entries if e["metadata"]["ID"] != parent_id),
        key=lambda e: e["metadata"].get("CREATED_AT", ""),
    )
    assert head["metadata"]["STATUS"] == "ABANDONED"


def test_update_in_progress_does_not_require_terminal_note(tmp_path, monkeypatch):
    """IN_PROGRESS is not in TERMINAL_STATUSES_REQUIRING_NOTE, so --note is
    optional (a non-empty body is still required for any update)."""
    parent_id, td = _root_with_entry(tmp_path, "in progress ok")
    monkeypatch.chdir(td.parent)
    args = _make_args(id=parent_id, status="IN_PROGRESS", note="starting work")
    cmd_update(args)
    entries = scan_entries(td)
    head = max(
        (e for e in entries if e["metadata"]["ID"] != parent_id),
        key=lambda e: e["metadata"].get("CREATED_AT", ""),
    )
    assert head["metadata"]["STATUS"] == "IN_PROGRESS"
