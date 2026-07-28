from tracker._utils import find_tracker_root
from tracker.models.idgen import resolve_id_prefix
from tracker.parsers.frontmatter import parse_entry
from tracker.commands.new import create_entry


def cmd_close(args) -> None:
    root = find_tracker_root()
    parent_id = resolve_id_prefix(root, args.id)

    parent_meta = None
    parent_name = None
    for entry in root.rglob("*.md"):
        if entry.name.lower() in ("index.md", "readme.md", "_template.md"):
            continue
        try:
            parsed = parse_entry(entry)
        except Exception:
            continue
        if parsed["metadata"].get("ID") == parent_id:
            parent_meta = parsed["metadata"]
            parent_name = parent_meta.get("NAME") or parent_meta.get("SUMMARY") or args.id
            break

    if parent_meta is None:
        raise SystemExit(f"Entry '{parent_id}' not found")

    type_ = parent_meta.get("TYPE", "bug")
    name = parent_name or args.id
    resolution = getattr(args, "resolution", "") or ""

    result = create_entry(
        root, type_, name,
        supersedes=parent_id,
        status="DONE",
        priority=parent_meta.get("PRIORITY"),
        severity=parent_meta.get("SEVERITY"),
        effort=parent_meta.get("EFFORT"),
        owner=parent_meta.get("OWNER"),
        description=resolution,
    )
    print(f"Closed: {parent_id} -> {result['id']}")
