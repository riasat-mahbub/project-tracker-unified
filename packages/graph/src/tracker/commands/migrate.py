"""CLI wrapper for tracker migrate.

All phase logic lives in tracker.services.migrator.TrackerMigrator.
"""
from pathlib import Path

from tracker._utils import find_tracker_root
from tracker.models.schema import SCHEMA_CURRENT
from tracker.services.migrator import TrackerMigrator


def cmd_migrate(args, tracker_dir: Path | None = None) -> None:
    root = tracker_dir if tracker_dir is not None else find_tracker_root()
    target = getattr(args, "to", None) or SCHEMA_CURRENT
    dry_run = bool(getattr(args, "dry_run", False))
    migrator = TrackerMigrator(root, dry_run=dry_run)
    report = migrator.run(target=target)

    if not dry_run:
        from tracker.services.index_builder import mark_dirty
        mark_dirty(root)

    if dry_run:
        print(f"[DRY-RUN] Tracker migrate to schema {target}")
    else:
        print(f"Tracker migrate to schema {target}")
    for entry in report["migrated"]:
        prefix = "[DRY-RUN] " if dry_run else ""
        print(f"  {prefix}migrated: {entry}")
    for entry in report["skipped"]:
        print(f"  skipped: {entry}")
    for entry in report["warnings"]:
        print(f"  WARN  {entry}")
    for entry in report["errors"]:
        print(f"  ERROR {entry}")

    print(
        f"\nSummary: migrated={len(report['migrated'])}, "
        f"skipped={len(report['skipped'])}, "
        f"warnings={len(report['warnings'])}, "
        f"errors={len(report['errors'])}"
    )
