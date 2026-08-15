import os
import subprocess
import sys
from pathlib import Path

from tracker._utils import find_tracker_root
from tracker.commands.new import create_entry
from tracker.models.idgen import resolve_id_prefix
from tracker.models.schema import TERMINAL_STATUSES_REQUIRING_NOTE
from tracker.parsers.frontmatter import parse_entry


_VERIFICATION_REQUIRED_STATUSES = {"DONE"}


def _resolve_actor(tracker_dir: Path, verified_by: str | None) -> str | None:
    """Resolve an actor in order: --verified-by, TRACKER_ACTOR, git config user.name.

    Returns None if no resolution succeeded.
    """
    if verified_by:
        return verified_by.strip()
    env_actor = os.environ.get("TRACKER_ACTOR", "").strip()
    if env_actor:
        return env_actor
    try:
        result = subprocess.run(
            ["git", "config", "user.name"],
            capture_output=True,
            text=True,
            cwd=str(tracker_dir.parent),
            timeout=5,
        )
    except (subprocess.SubprocessError, FileNotFoundError, OSError):
        return None
    name = (result.stdout or "").strip()
    return name or None


def _parse_severed_relations(raw: list[str] | None) -> set[tuple[str, str]]:
    """Parse --sever-relation values of form 'type:target' into a set of tuples."""
    out: set[tuple[str, str]] = set()
    for item in raw or []:
        item = (item or "").strip()
        if not item:
            continue
        if ":" not in item:
            raise SystemExit(
                f"--sever-relation expects 'type:target' format, got '{item}'"
            )
        rel_type, _, target = item.partition(":")
        rel_type = rel_type.strip()
        target = target.strip()
        if not rel_type or not target:
            raise SystemExit(
                f"--sever-relation expects 'type:target' format, got '{item}'"
            )
        out.add((rel_type, target))
    return out


def _apply_status_transition(
    tracker_dir: Path,
    parent_id: str,
    *,
    type_: str,
    name: str,
    new_status: str,
    body_text: str = "",
    note_text: str = "",
    owner: str | None = None,
    priority: str | None = None,
    severity: str | None = None,
    effort: str | None = None,
    tags: str | list | None = None,
    verified_by: str | None = None,
) -> dict:
    """Create a successor entry that supersedes parent_id with the given status.

    Returns the create_entry result dict (path + id). Body comes from
    description/body_text; note_text is the explicit transition note.
    """
    description = body_text or ""
    note = note_text or ""

    return create_entry(
        tracker_dir,
        type_,
        name,
        supersedes=parent_id,
        status=new_status,
        priority=priority,
        severity=severity,
        effort=effort,
        owner=owner,
        tags=tags if tags is not None else "",
        note=note,
        description=description,
        verified_by=verified_by,
    )


def _load_parent(tracker_dir: Path, prefix_query: str) -> tuple[str, dict]:
    parent_id = resolve_id_prefix(tracker_dir, prefix_query)
    for entry_path in tracker_dir.rglob("*.md"):
        if entry_path.name.lower() in ("index.md", "readme.md", "_template.md"):
            continue
        try:
            entry = parse_entry(entry_path)
        except Exception:
            continue
        if entry["metadata"].get("ID") == parent_id:
            return parent_id, entry["metadata"]
    raise SystemExit(f"Entry '{parent_id}' not found in tracker directory")


def cmd_update(args) -> None:
    root = find_tracker_root()
    parent_id, parent_meta = _load_parent(root, args.id)

    type_ = parent_meta.get("TYPE", "bug")
    name = args.name or parent_meta.get("NAME") or parent_meta.get("SUMMARY") or args.id
    new_status = args.status or parent_meta.get("STATUS", "PROPOSED")
    previous_status = parent_meta.get("STATUS", "")

    note = (args.note or "").strip()
    resolution = (getattr(args, "resolution", "") or "").strip()
    description = (getattr(args, "description", "") or "").strip()
    body_text = description or resolution or note

    if new_status in TERMINAL_STATUSES_REQUIRING_NOTE and not (note or resolution):
        raise SystemExit(
            f"Cannot set status '{new_status}' without a note. "
            f"Terminal transitions to WONTFIX, CANCELLED, or ABANDONED require --note to document the reason. "
            f"Pass --note \"<reason>\" to continue."
        )

    severed = _parse_severed_relations(getattr(args, "sever_relation", None))
    severed_stale = bool(getattr(args, "sever_stale", False))

    parent_relations = parent_meta.get("RELATIONS") or {}
    parent_dupes = parent_relations.get("duplicate_of") or []
    if isinstance(parent_dupes, str):
        parent_dupes = [parent_dupes]

    is_reopen_transition = (
        new_status == "IN_PROGRESS" and previous_status in {"DONE", "WONTFIX", "CANCELLED", "ABANDONED", "DUPLICATE"}
    )

    actor: str | None = None
    needs_actor = new_status in _VERIFICATION_REQUIRED_STATUSES
    no_verify = bool(getattr(args, "no_verify", False))

    if needs_actor:
        actor = _resolve_actor(root, getattr(args, "verified_by", None))
        if actor is None and not no_verify:
            raise SystemExit(
                f"Cannot mark {new_status} without an actor. "
                f"Set TRACKER_ACTOR, pass --verified-by, or use --no-verify."
            )

    if is_reopen_transition and previous_status == "DUPLICATE" and parent_dupes:
        for dup in parent_dupes:
            if (("duplicate_of", dup) in severed) or (severed_stale):
                continue
            print(
                f"WARN: reopening DUPLICATE entry — relation 'duplicate_of: [{dup}]' may be stale. "
                f"Use --sever-relation duplicate_of:{dup} to acknowledge removal.",
                file=sys.stderr,
            )

    result = _apply_status_transition(
        root,
        parent_id,
        type_=type_,
        name=name,
        new_status=new_status,
        body_text=body_text,
        note_text=note,
        owner=args.owner or parent_meta.get("OWNER"),
        priority=args.priority or parent_meta.get("PRIORITY"),
        severity=args.severity or parent_meta.get("SEVERITY"),
        effort=args.effort or parent_meta.get("EFFORT"),
        tags=args.tags,
        verified_by=actor,
    )
    from tracker.services.index_builder import mark_dirty
    mark_dirty(root)
    print(f"Updated: {parent_id} -> {result['id']}")
