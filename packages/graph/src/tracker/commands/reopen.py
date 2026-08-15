import sys

from tracker._utils import find_tracker_root
from tracker.commands.update import _apply_status_transition, _load_parent


def cmd_reopen(args) -> None:
    print(
        "WARNING: 'tracker reopen' is deprecated; use 'tracker update <id> --status IN_PROGRESS --note \"...\"'",
        file=sys.stderr,
    )
    root = find_tracker_root()
    parent_id, parent_meta = _load_parent(root, args.id)

    type_ = parent_meta.get("TYPE", "bug")
    name = parent_meta.get("NAME") or parent_meta.get("SUMMARY") or args.id
    reason = getattr(args, "reason", "") or ""

    result = _apply_status_transition(
        root,
        parent_id,
        type_=type_,
        name=name,
        new_status="IN_PROGRESS",
        body_text=reason,
        owner=parent_meta.get("OWNER"),
        priority=parent_meta.get("PRIORITY"),
        severity=parent_meta.get("SEVERITY"),
        effort=parent_meta.get("EFFORT"),
    )
    from tracker.services.index_builder import mark_dirty
    mark_dirty(root)
    print(f"Reopened: {parent_id} -> {result['id']}")
