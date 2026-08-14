"""Phase 2 verb-consolidation tests.

Covers:
- DONE requires resolved actor; fails loudly without one.
- DONE with --no-verify succeeds with verified_by: null.
- --verified-by overrides other resolution.
- TRACKER_ACTOR env var resolves actor.
- Reopening DUPLICATE entry warns to stderr about stale duplicate_of relation.
- --sever-relation suppresses the warning.
- tracker create alias works.
"""
import argparse
import os
import subprocess
from pathlib import Path

import pytest

from tracker.commands.new import create_entry
from tracker.commands.update import cmd_update
from tracker.parsers.frontmatter import scan_entries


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
        "resolution": "",
        "verified_by": None,
        "no_verify": False,
        "sever_relation": [],
        "sever_stale": False,
    }
    base.update(overrides)
    return argparse.Namespace(**base)


def _make_parent(tmp_path: Path, *, status: str = "IN_PROGRESS",
                 dup_target: str | None = None, name: str = "phase2 bug") -> tuple[str, "Path"]:
    td = _mk_tracker(tmp_path)
    result = create_entry(td, "bug", name, description="initial entry")
    parent_id = result["id"]
    if status != "PROPOSED" or dup_target is not None:
        kwargs = {"supersedes": parent_id, "status": status, "note": f"transition to {status}"}
        if dup_target is not None:
            # Create a target entry first so duplicate_of has a real target
            target_entry = create_entry(td, "bug", "duplicate target", description="target for dup")
            kwargs["description"] = "transition with dup"
            # We need to inject RELATIONS.duplicate_of after creation. Use create_entry directly with hand-built metadata.
            from datetime import datetime, timezone
            import re as _re
            from pathlib import Path as _P
            from tracker.models.schema import TYPE_TO_FOLDER, SCHEMA_CURRENT
            from tracker.models.idgen import generate_id
            from tracker.parsers.frontmatter import format_entry
            new_id = generate_id("bug")
            slug = _re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            path = td / TYPE_TO_FOLDER["bug"] / f"{new_id}-{slug}.md"
            now = datetime.now(timezone.utc).isoformat()
            meta = {
                "SCHEMA": SCHEMA_CURRENT,
                "FORMAT": "project-tracker",
                "ID": new_id,
                "TYPE": "bug",
                "STATUS": status,
                "PRIORITY": None,
                "SEVERITY": None,
                "EFFORT": None,
                "OWNER": None,
                "CONFIDENCE": "Medium",
                "TAGS": None,
                "RELATIONS": {"supersedes": [parent_id], "duplicate_of": [target_entry["id"]]},
                "AFFECTS": None,
                "LINKS": None,
                "CREATED_BY": None,
                "UPDATED_BY": None,
                "CREATED_AT": now,
                "UPDATED_AT": now,
            }
            body = f"# {name}\n\n## Background\n\ntransition with dup\n\n## Investigation\n\n\n## Decision\n\n\n## Implementation\n\n\n## Verification\n\n\n## Follow-up\n"
            path.write_text(format_entry(meta, body), encoding="utf-8")
            return new_id, td
        successor = create_entry(td, "bug", name, **kwargs)
        return successor["id"], td
    return parent_id, td


def _no_git_name(tmp_path, monkeypatch):
    """Ensure git config user.name is unset for the test cwd."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("TRACKER_ACTOR", raising=False)
    # Point git at a temp HOME so config user.name isn't set
    env_file = tmp_path / "gitconfig_test"
    env_file.write_text("[user]\n\tname = \n\temail = \n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(env_file))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def test_update_done_requires_actor(tmp_path, monkeypatch, capsys):
    parent_id, td = _make_parent(tmp_path)
    _no_git_name(td.parent, monkeypatch)
    monkeypatch.chdir(td.parent)
    args = _make_args(id=parent_id, status="DONE", note="closing bug")
    with pytest.raises(SystemExit, match="Cannot mark DONE without an actor"):
        cmd_update(args)


def test_update_done_with_no_verify_succeeds(tmp_path, monkeypatch, capsys):
    parent_id, td = _make_parent(tmp_path)
    _no_git_name(td.parent, monkeypatch)
    monkeypatch.chdir(td.parent)
    args = _make_args(id=parent_id, status="DONE", note="closing without verification", no_verify=True)
    cmd_update(args)
    entries = scan_entries(td)
    head = max(
        (e for e in entries if e["metadata"]["ID"] != parent_id),
        key=lambda e: e["metadata"].get("CREATED_AT", ""),
    )
    assert head["metadata"]["STATUS"] == "DONE"
    assert head["metadata"].get("VERIFIED_BY") is None


def test_update_done_with_verified_by_overrides(tmp_path, monkeypatch):
    parent_id, td = _make_parent(tmp_path)
    monkeypatch.chdir(td.parent)
    args = _make_args(id=parent_id, status="DONE", note="closing with explicit actor", verified_by="alice")
    cmd_update(args)
    entries = scan_entries(td)
    head = max(
        (e for e in entries if e["metadata"]["ID"] != parent_id),
        key=lambda e: e["metadata"].get("CREATED_AT", ""),
    )
    assert head["metadata"]["STATUS"] == "DONE"
    assert head["metadata"]["VERIFIED_BY"] == "alice"


def test_update_done_with_tracker_actor_env(tmp_path, monkeypatch):
    parent_id, td = _make_parent(tmp_path)
    monkeypatch.chdir(td.parent)
    monkeypatch.setenv("TRACKER_ACTOR", "bob")
    args = _make_args(id=parent_id, status="DONE", note="closing via env actor")
    cmd_update(args)
    entries = scan_entries(td)
    head = max(
        (e for e in entries if e["metadata"]["ID"] != parent_id),
        key=lambda e: e["metadata"].get("CREATED_AT", ""),
    )
    assert head["metadata"]["STATUS"] == "DONE"
    assert head["metadata"]["VERIFIED_BY"] == "bob"


def test_reopen_duplicate_warns_stale_relation(tmp_path, monkeypatch, capsys):
    parent_id, td = _make_parent(tmp_path, status="DUPLICATE", dup_target="BUG-FAKE")
    monkeypatch.chdir(td.parent)
    args = _make_args(id=parent_id, status="IN_PROGRESS", note="actually need to fix")
    cmd_update(args)
    captured = capsys.readouterr()
    assert "WARN" in captured.err
    assert "duplicate_of" in captured.err


def test_reopen_duplicate_with_sever_relation_suppresses_warning(tmp_path, monkeypatch, capsys):
    parent_id, td = _make_parent(tmp_path, status="DUPLICATE", dup_target="BUG-FAKE2")
    monkeypatch.chdir(td.parent)

    # find the duplicate target id from the parent entry
    entries = scan_entries(td)
    parent_entry = next(e for e in entries if e["metadata"]["ID"] == parent_id)
    dup_target = parent_entry["metadata"].get("RELATIONS", {}).get("duplicate_of", [])[0]
    args = _make_args(
        id=parent_id,
        status="IN_PROGRESS",
        note="severed dup",
        sever_relation=[f"duplicate_of:{dup_target}"],
    )
    cmd_update(args)
    captured = capsys.readouterr()
    assert "WARN" not in captured.err


def test_tracker_create_alias_works(tmp_path):
    """The CLI now exposes 'tracker create' as the canonical verb."""
    td = _mk_tracker(tmp_path)
    cwd = tmp_path
    import os as _os
    _os.chdir(cwd)
    # Simulate CLI invocation
    proc = subprocess.run(
        [
            "python", "-m", "tracker",
            "--tracker-dir", str(td),
            "create", "bug", "phase2 create test",
            "--description", "phase2 create smoke",
        ],
        capture_output=True,
        text=True,
        cwd=str(tmp_path),
    )
    assert proc.returncode == 0, f"create failed: {proc.stderr}"
    assert (td / "bugs").exists()
    files = list((td / "bugs").glob("*.md"))
    assert any("phase2-create-test" in f.name for f in files)
