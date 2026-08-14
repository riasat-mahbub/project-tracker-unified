from pathlib import Path
from typing import Any

from tracker.parsers.frontmatter import scan_entries
from tracker.services.validator import TrackerValidator
from tracker.services.graph_builder import GraphBuilder
from tracker.services.dashboard_builder import DashboardBuilder


class Doctor:
    def __init__(self, tracker_dir: Path):
        self.tracker_dir = tracker_dir
        self.unfixable: list[str] = []

    def run(self) -> dict[str, Any]:
        report = TrackerValidator(self.tracker_dir).validate()
        warnings = report.get("warnings", [])
        errors = report.get("errors", [])

        entries = scan_entries(self.tracker_dir)
        graph = GraphBuilder(entries, tracker_dir=self.tracker_dir).build()
        DashboardBuilder(self.tracker_dir, entries, graph).rebuild_all()

        for entry in entries:
            meta = entry["metadata"]
            eid = meta.get("ID")
            if not eid:
                continue
            body = entry["body"].strip()
            if not body:
                self.unfixable.append(
                    f"{eid}: empty body — fix by superseding with a new entry that has --description or --note"
                )

        return {
            "rebuilt": True,
            "total_entries": len(entries),
            "warnings": warnings,
            "errors": errors,
            "unfixable": self.unfixable,
        }
