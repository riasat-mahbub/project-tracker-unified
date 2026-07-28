from tracker._utils import find_tracker_root
from tracker.models.idgen import resolve_id_prefix
from tracker.parsers.frontmatter import parse_entry
from tracker.commands.new import create_entry


def cmd_update(args) -> None:
    root = find_tracker_root()
    parent_id = resolve_id_prefix(root, args.id)

    parent_meta = None
    parent_name = None
    for entry_path in root.rglob("*.md"):
        if entry_path.name.lower() in ("index.md", "readme.md", "_template.md"):
            continue
        try:
            entry = parse_entry(entry_path)
        except Exception:
            continue
        if entry["metadata"].get("ID") == parent_id:
            parent_meta = entry["metadata"]
            parent_name = parent_meta.get("NAME") or parent_meta.get("SUMMARY") or args.id
            break

    if parent_meta is None:
        raise SystemExit(f"Entry '{parent_id}' not found in tracker directory")

    type_ = parent_meta.get("TYPE", "bug")
    name = args.name or parent_name or args.id
    new_status = args.status or parent_meta.get("STATUS", "PROPOSED")

    result = create_entry(
        root, type_, name,
        supersedes=parent_id,
        status=new_status,
        priority=args.priority or parent_meta.get("PRIORITY"),
        severity=args.severity or parent_meta.get("SEVERITY"),
        effort=args.effort or parent_meta.get("EFFORT"),
        owner=args.owner or parent_meta.get("OWNER"),
        tags=args.tags or "",
        note=args.note or "",
        description=args.description or "",
    )
    print(f"Updated: {parent_id} -> {result['id']}")
