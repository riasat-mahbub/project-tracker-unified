import hashlib
from pathlib import Path

import pytest

from tracker.commands.new import create_entry
from tracker.parsers.frontmatter import scan_entries


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks", "epics", "docs"):
        (td / sub).mkdir()
    return td


def _write_empty_body_entry(td: Path, eid: str, name: str) -> Path:
    """Hand-write a malformed entry with an empty body so we can test
    the validator without going through create_entry."""
    path = td / "bugs" / f"{eid}-{name.replace(' ', '-').lower()}.md"
    text = (
        "---\n"
        f"SCHEMA: 3\nID: {eid}\nTYPE: bug\nSTATUS: PROPOSED\n---\n"
    )
    path.write_text(text, encoding="utf-8")
    return path


def test_create_entry_rejects_empty_description(tmp_path):
    td = _mk_tracker(tmp_path)
    with pytest.raises(ValueError, match="empty body"):
        create_entry(td, "bug", "No body bug")


def test_create_entry_rejects_whitespace_only_description(tmp_path):
    td = _mk_tracker(tmp_path)
    with pytest.raises(ValueError, match="empty body"):
        create_entry(td, "bug", "Whitespace bug", description="   \n  \t  ")


def test_create_entry_accepts_description(tmp_path):
    td = _mk_tracker(tmp_path)
    result = create_entry(td, "bug", "Real bug", description="auth fails on logout")
    entries = scan_entries(td)
    entry = next(e for e in entries if e["metadata"]["ID"] == result["id"])
    assert "auth fails on logout" in entry["body"]


def test_create_entry_accepts_note(tmp_path):
    td = _mk_tracker(tmp_path)
    result = create_entry(td, "bug", "Note bug", note="investigating")
    entries = scan_entries(td)
    entry = next(e for e in entries if e["metadata"]["ID"] == result["id"])
    assert "investigating" in entry["body"]


def test_create_entry_does_not_create_folder_on_rejection(tmp_path):
    """No empty folders should be left behind when create_entry refuses."""
    bugs = tmp_path / "tracker" / "bugs"
    bugs.mkdir(parents=True)
    with pytest.raises(ValueError):
        create_entry(bugs.parent, "bug", "Refused bug")
    # The bugs folder should still exist (we created it), but no entry file
    files = list(bugs.glob("*.md"))
    assert files == []


def test_validator_flags_empty_body(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_empty_body_entry(td, "BUG-01TESTULIDULIDULIDULIDXX", "empty")
    from tracker.services.validator import TrackerValidator
    report = TrackerValidator(td).validate()
    body_errors = [e for e in report["errors"] if e["field"] == "body"]
    assert len(body_errors) == 1
    assert "empty body" in body_errors[0]["issue"]


def test_doctor_does_not_mutate_entry(tmp_path):
    """The Doctor used to rewrite empty-body entries in place, violating
    append-only. After the fix, doctor must report empty bodies as
    unfixable and leave the file bytes untouched."""
    td = _mk_tracker(tmp_path)
    path = _write_empty_body_entry(td, "BUG-01TESTULIDULIDULIDULIDXX", "untouched")
    before = path.read_bytes()
    before_hash = hashlib.sha256(before).hexdigest()

    from tracker.services.doctor import Doctor
    Doctor(td).run()

    after = path.read_bytes()
    after_hash = hashlib.sha256(after).hexdigest()
    assert before_hash == after_hash, "doctor must not modify entry file bytes"


def test_doctor_reports_empty_body_as_unfixable(tmp_path):
    td = _mk_tracker(tmp_path)
    _write_empty_body_entry(td, "BUG-01TESTULIDULIDULIDULIDXX", "stays empty")
    from tracker.services.doctor import Doctor
    report = Doctor(td).run()
    assert report["rebuilt"] is True
    assert any("empty body" in u for u in report["unfixable"])


def test_doctor_does_not_call_write_entry(tmp_path):
    """Regression: the old doctor called write_entry for empty bodies.
    Verify it no longer does by ensuring no new file is produced."""
    td = _mk_tracker(tmp_path)
    _write_empty_body_entry(td, "BUG-01TESTULIDULIDULIDULIDXX", "no write")
    files_before = set(p.name for p in td.rglob("*.md"))

    from tracker.services.doctor import Doctor
    Doctor(td).run()

    files_after = set(p.name for p in td.rglob("*.md"))
    assert files_before == files_after, "doctor must not create new entry files"
