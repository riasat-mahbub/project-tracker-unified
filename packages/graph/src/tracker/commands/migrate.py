"""tracker migrate: convert legacy epic/doc entries and relations to v4 vocabulary.

Append-only: never modifies existing entries. Each migrated entry produces a
new entry that supersedes the original with:
- type: epic -> feature  (or doc -> task)
- tag: epic (or doc) appended to TAGS list
- relation: epic:<target>, contains:<target>, parent:<target> rewritten to
  part_of:<target> (target id itself is renamed via EPIC- -> FEAT-,
  DOC- -> TASK-).

Idempotent: re-running migrate on an already-migrated tracker is a no-op.
Detection looks for a successor with supersedes=[original_id] and the
legacy tag in TAGS. The marker lives on the successor because the
original is append-only and must never be modified.
"""
from datetime import datetime, timezone
from pathlib import Path

from tracker._utils import find_tracker_root
from tracker.models.schema import SCHEMA_CURRENT, TYPE_PREFIXES, TYPE_TO_FOLDER
from tracker.parsers.frontmatter import format_entry, scan_entries


_LEGACY_TYPE_MAP = {
    "epic": ("feature", "epic"),
    "doc": ("task", "doc"),
}
_LEGACY_PREFIX_MAP = {"EPIC": "FEAT", "DOC": "TASK"}
_LEGACY_RELATION_REWRITES = {
    "epic": "part_of",
    "contains": "part_of",
    "parent": "part_of",
}
_STALE_RELATION_DROPS = {"children"}


def _slugify(name: str) -> str:
    import re
    slug = name.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")


def _remapped_target(target_id: str) -> str:
    """If target id uses EPIC-/DOC- prefix, remap to FEAT-/TASK-."""
    if "-" not in target_id:
        return target_id
    prefix, rest = target_id.split("-", 1)
    return f"{_LEGACY_PREFIX_MAP.get(prefix, prefix)}-{rest}"


def _already_migrated(root: Path, original_id: str, legacy_tag: str) -> bool:
    """True if a successor entry with supersedes=[original_id] and TAGS including
    legacy_tag already exists.
    """
    for entry in scan_entries(root):
        meta = entry["metadata"]
        if (meta.get("RELATIONS") or {}).get("supersedes") != [original_id]:
            continue
        tags = meta.get("TAGS") or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]
        if legacy_tag in tags:
            return True
    return False


def _generate_id(type_: str) -> str:
    import ulid
    return f"{TYPE_PREFIXES[type_]}-{ulid.ULID()}"


def _write_migrated(
    tracker_dir: Path,
    *,
    parent_meta: dict,
    parent_path: Path,
    type_: str,
    name: str,
    legacy_tag: str,
    new_relations: dict | None,
) -> dict:
    """Create a successor entry that supersedes the original with migrated type."""
    new_id = _generate_id(type_)
    folder = tracker_dir / TYPE_TO_FOLDER[type_]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{new_id}-{_slugify(name)}.md"

    parent_tags = parent_meta.get("TAGS") or []
    if isinstance(parent_tags, str):
        parent_tags = [t.strip() for t in parent_tags.split(",") if t.strip()]
    tags = list(parent_tags) + [legacy_tag]

    now = datetime.now(timezone.utc).isoformat()
    relations = {"supersedes": [parent_meta["ID"]]}
    if new_relations:
        relations.update(new_relations)

    metadata = {
        "SCHEMA": SCHEMA_CURRENT,
        "FORMAT": "project-tracker",
        "ID": new_id,
        "TYPE": type_,
        "STATUS": parent_meta.get("STATUS", "PROPOSED"),
        "PRIORITY": parent_meta.get("PRIORITY"),
        "SEVERITY": parent_meta.get("SEVERITY"),
        "EFFORT": parent_meta.get("EFFORT"),
        "OWNER": parent_meta.get("OWNER"),
        "CONFIDENCE": parent_meta.get("CONFIDENCE") or "Medium",
        "TAGS": tags,
        "RELATIONS": relations,
        "AFFECTS": parent_meta.get("AFFECTS"),
        "LINKS": parent_meta.get("LINKS"),
        "VERIFIED_BY": parent_meta.get("VERIFIED_BY"),
        "CREATED_BY": None,
        "UPDATED_BY": None,
        "CREATED_AT": now,
        "UPDATED_AT": now,
    }

    body = parent_path.read_text(encoding="utf-8").split("---", 2)[2].lstrip("\n")
    path.write_text(format_entry(metadata, body), encoding="utf-8")
    return {"path": str(path), "id": new_id}


def cmd_migrate(args, tracker_dir: Path | None = None) -> None:
    root = tracker_dir if tracker_dir is not None else find_tracker_root()
    entries = scan_entries(root)

    migrated: list[dict] = []
    skipped: list[str] = []

    for entry in entries:
        meta = entry["metadata"]
        type_ = (meta.get("TYPE") or "").lower()
        if type_ not in _LEGACY_TYPE_MAP:
            continue

        new_type, legacy_tag = _LEGACY_TYPE_MAP[type_]
        eid = meta.get("ID")
        if not eid:
            continue

        if _already_migrated(root, eid, legacy_tag):
            skipped.append(f"{eid}: already migrated (tag={legacy_tag})")
            continue

        original_relations = meta.get("RELATIONS") or {}
        new_relations: dict[str, list[str]] = {}
        for rel_type, targets in (original_relations.items() if isinstance(original_relations, dict) else []):
            if not isinstance(targets, list):
                targets = [targets] if isinstance(targets, str) else []
            if rel_type == "supersedes":
                continue
            if rel_type in _STALE_RELATION_DROPS:
                continue
            rewritten_type = _LEGACY_RELATION_REWRITES.get(rel_type, rel_type)
            remapped_targets = [_remapped_target(t) for t in targets if isinstance(t, str)]
            if remapped_targets:
                new_relations[rewritten_type] = remapped_targets

        result = _write_migrated(
            root,
            parent_meta=meta,
            parent_path=entry["path"],
            type_=new_type,
            name=meta.get("NAME") or meta.get("SUMMARY") or eid,
            legacy_tag=legacy_tag,
            new_relations=new_relations,
        )
        migrated.append({"original_id": eid, **result})

    print(f"Migrated: {len(migrated)} entries")
    for m in migrated:
        print(f"  {m['original_id']} -> {m['id']} ({m['path']})")
    if skipped:
        print(f"Skipped: {len(skipped)} entries (already migrated)")
        for s in skipped:
            print(f"  {s}")
