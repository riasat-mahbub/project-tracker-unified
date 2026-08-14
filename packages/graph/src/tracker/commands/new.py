from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tracker._utils import find_tracker_root
from tracker.models.schema import TYPE_TO_FOLDER, SCHEMA_CURRENT
from tracker.models.idgen import generate_id


def cmd_new(args) -> None:
    import sys
    print(
        "WARNING: 'tracker new' is deprecated; use 'tracker create <type> <name>' instead",
        file=sys.stderr,
    )
    root = find_tracker_root()
    type_ = args.type
    name = args.name
    try:
        entry = create_entry(
            root, type_, name,
            summary=args.summary,
            status=args.status or "PROPOSED",
            tags=args.tags,
            priority=getattr(args, "priority", None),
            severity=getattr(args, "severity", None),
            effort=getattr(args, "effort", None),
            owner=getattr(args, "owner", None),
            description=args.description,
        )
    except ValueError as e:
        raise SystemExit(str(e))
    print(f"Created {entry['path']}")


def create_entry(tracker_dir: Path, type_: str, name: str,
                 *, supersedes: str | None = None, **kw) -> dict[str, Any]:
    description = (kw.get("description") or "").strip()
    note = (kw.get("note", "") or "").strip()
    if not description and not note:
        raise ValueError(
            "Cannot create entry with empty body. "
            "Pass --description (for new entries) or --note/--resolution (for updates/closes)."
        )

    folder = tracker_dir / TYPE_TO_FOLDER[type_]
    folder.mkdir(parents=True, exist_ok=True)

    entry_id = generate_id(type_)
    slug = _slugify(name)
    filename = f"{entry_id}-{slug}.md"
    path = folder / filename

    now = datetime.now(timezone.utc).isoformat()
    summary = kw.get("summary") or name
    status = kw.get("status", "PROPOSED")
    tags = kw.get("tags", "")
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]

    relations = None
    if supersedes:
        relations = {"supersedes": [supersedes]}

    metadata = {
        "SCHEMA": SCHEMA_CURRENT,
        "FORMAT": "project-tracker",
        "ID": entry_id,
        "TYPE": type_,
        "STATUS": status,
        "PRIORITY": kw.get("priority") or None,
        "SEVERITY": kw.get("severity") or None,
        "EFFORT": kw.get("effort") or None,
        "OWNER": kw.get("owner") or None,
        "CONFIDENCE": "Medium",
        "TAGS": tags if tags else None,
        "RELATIONS": relations,
        "AFFECTS": None,
        "LINKS": None,
        "VERIFIED_BY": kw.get("verified_by", None),
        "CREATED_BY": None,
        "UPDATED_BY": None,
        "CREATED_AT": now,
        "UPDATED_AT": now,
    }

    intro = description or note
    body = f"# {name}\n\n## Background\n\n{intro}\n\n## Investigation\n\n\n## Decision\n\n\n## Implementation\n\n\n## Verification\n\n\n## Follow-up\n"

    from tracker.parsers.frontmatter import format_entry
    path.write_text(format_entry(metadata, body), encoding="utf-8")

    return {"path": str(path), "id": entry_id}


def _slugify(name: str) -> str:
    import re
    slug = name.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")
