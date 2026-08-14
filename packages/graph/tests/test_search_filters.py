"""Phase 4 search filter tests.

Searcher accepts type_filter, status_filter, and relation_filters kwargs.
Filters pre-narrow the candidate set before BM25 scoring.
"""
from pathlib import Path

from tracker.commands.new import create_entry
from tracker.services.searcher import BM25FSearcher


def _mk_tracker(tmp_path):
    td = tmp_path / "tracker"
    td.mkdir()
    for sub in ("bugs", "features", "decisions", "tasks"):
        (td / sub).mkdir()
    return td


def _add_entry_with_relations(td: Path, *, type_: str, name: str,
                              relations: dict | None = None) -> str:
    result = create_entry(td, type_, name, description=f"{name} description")
    eid = result["id"]
    if relations:
        from pathlib import Path as _P
        from tracker.parsers.frontmatter import format_entry
        from datetime import datetime, timezone
        path = _P(result["path"])
        text = path.read_text(encoding="utf-8")
        # crude replace: rebuild metadata with extra relations
        from ruamel.yaml import YAML  # type: ignore
        yaml = YAML()
        doc = yaml.load(text)
        existing = dict(doc["RELATIONS"] or {})
        existing.update(relations)
        doc["RELATIONS"] = existing
        new_text = text
        path.write_text(new_text, encoding="utf-8")
    return eid


def _add_with_relations_handwritten(td: Path, *, type_: str, name: str,
                                    relations: dict[str, list[str]] | None = None,
                                    status: str = "PROPOSED") -> str:
    """Hand-written entry so we can attach RELATIONS cleanly."""
    from datetime import datetime, timezone
    from pathlib import Path as _P
    from tracker.models.schema import TYPE_TO_FOLDER, SCHEMA_CURRENT, TYPE_PREFIXES
    from tracker.models.idgen import generate_id
    from tracker.parsers.frontmatter import format_entry
    import re as _re

    eid = generate_id(type_)
    folder = td / TYPE_TO_FOLDER[type_]
    folder.mkdir(parents=True, exist_ok=True)
    slug = _re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    path = folder / f"{eid}-{slug}.md"

    now = datetime.now(timezone.utc).isoformat()
    rels = relations or {}
    metadata = {
        "SCHEMA": SCHEMA_CURRENT,
        "FORMAT": "project-tracker",
        "ID": eid,
        "TYPE": type_,
        "STATUS": status,
        "PRIORITY": None,
        "SEVERITY": None,
        "EFFORT": None,
        "OWNER": None,
        "CONFIDENCE": "Medium",
        "TAGS": None,
        "RELATIONS": rels,
        "AFFECTS": None,
        "LINKS": None,
        "VERIFIED_BY": None,
        "CREATED_BY": None,
        "UPDATED_BY": None,
        "CREATED_AT": now,
        "UPDATED_AT": now,
    }
    body = f"# {name}\n\n## Background\n\ndescription for {name}\n"
    path.write_text(format_entry(metadata, body), encoding="utf-8")
    return eid


def test_search_filter_by_type(tmp_path):
    td = _mk_tracker(tmp_path)
    _add_with_relations_handwritten(td, type_="bug", name="auth bug")
    _add_with_relations_handwritten(td, type_="feature", name="auth feature")
    results = BM25FSearcher(td).search("auth", type_filter="bug")
    ids = [r["id"] for r in results]
    assert all(r["type"] == "bug" for r in results)
    assert len(ids) >= 1


def test_search_filter_by_status(tmp_path):
    td = _mk_tracker(tmp_path)
    _add_with_relations_handwritten(td, type_="bug", name="auth bug", status="PROPOSED")
    done_id = _add_with_relations_handwritten(td, type_="bug", name="another auth bug", status="DONE")
    results = BM25FSearcher(td).search("auth", status_filter="DONE")
    ids = [r["id"] for r in results]
    assert done_id in ids
    assert all(r["status"] == "DONE" for r in results)


def test_search_filter_by_relation(tmp_path):
    td = _mk_tracker(tmp_path)
    target = _add_with_relations_handwritten(td, type_="feature", name="target feature")
    src = _add_with_relations_handwritten(
        td, type_="bug", name="auth bug",
        relations={"fixes": [target]},
    )
    _add_with_relations_handwritten(td, type_="bug", name="unrelated auth bug")
    results = BM25FSearcher(td).search("auth", relation_filters={"fixes": target})
    ids = [r["id"] for r in results]
    assert src in ids
    assert target not in ids  # target itself doesn't have fixes relation


def test_search_filter_combined_type_and_relation(tmp_path):
    td = _mk_tracker(tmp_path)
    target = _add_with_relations_handwritten(td, type_="feature", name="target feat")
    src_bug = _add_with_relations_handwritten(
        td, type_="bug", name="auth bug",
        relations={"fixes": [target]},
    )
    _add_with_relations_handwritten(
        td, type_="task", name="auth task",
        relations={"fixes": [target]},
    )
    results = BM25FSearcher(td).search(
        "auth", type_filter="bug", relation_filters={"fixes": target},
    )
    ids = [r["id"] for r in results]
    assert src_bug in ids
    assert all(r["type"] == "bug" for r in results)
