from tracker._utils import find_tracker_root
from tracker.commands.new import create_entry


def cmd_create(args) -> None:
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
    from tracker.services.index_builder import mark_dirty
    mark_dirty(root)
    print(f"Created {entry['path']}")
