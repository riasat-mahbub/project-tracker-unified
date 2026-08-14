from pathlib import Path
from typing import Any

from tracker._utils import get_tracker_dir_name
from tracker.services.validator import TrackerValidator
from tracker.services.graph_builder import GraphBuilder
from tracker.services.dashboard_builder import DashboardBuilder
from tracker.services.searcher import Searcher
from tracker.services.doctor import Doctor
from tracker.parsers.frontmatter import scan_entries


class Tracker:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.tracker_dir = self._find_tracker_dir()

    def _find_tracker_dir(self) -> Path:
        cur = self.root
        dir_name = get_tracker_dir_name()
        for candidate in [cur] + list(cur.parents):
            maybe = candidate / dir_name
            if maybe.is_dir():
                return maybe
        return self.root / dir_name

    def validate(self) -> dict[str, Any]:
        return TrackerValidator(self.tracker_dir).validate()

    def rebuild(self) -> dict[str, Any]:
        entries = scan_entries(self.tracker_dir)
        graph = GraphBuilder(entries, tracker_dir=self.tracker_dir).build()
        DashboardBuilder(self.tracker_dir, entries, graph).rebuild_all()
        return {"entries": len(entries), "graph_nodes": len(graph.nodes)}

    def doctor(self) -> dict[str, Any]:
        return Doctor(self.tracker_dir).run()

    def search(self, query: str, **kw) -> list[dict[str, Any]]:
        return Searcher(self.tracker_dir).search(query, **kw)

    def affects(self, path: str) -> list[dict[str, Any]]:
        graph_path = self.tracker_dir / "graph.json"
        if not graph_path.exists():
            return []
        import json
        data = json.loads(graph_path.read_text(encoding="utf-8"))
        nodes = data.get("nodes", {})
        entry_ids: set[str] = set()
        commit_files = data.get("commit_files", {})
        entry_commits = data.get("entry_commits", {})
        matching_commits = {ch for ch, files in commit_files.items() if path in files}
        for eid, commits in entry_commits.items():
            if matching_commits.intersection(commits):
                entry_ids.add(eid)
        files_index = data.get("files_index", {})
        for eid in files_index.get(path, []):
            entry_ids.add(eid)
        result: list[dict[str, Any]] = []
        for eid in sorted(entry_ids):
            node = nodes.get(eid, {})
            result.append({
                "id": eid,
                "name": node.get("name", ""),
                "type": node.get("type", ""),
                "status": node.get("status", ""),
                "priority": node.get("priority", ""),
            })
        return result

    def stats(self) -> dict[str, Any]:
        entries = scan_entries(self.tracker_dir)

        superseded: set[str] = set()
        for e in entries:
            supersedes = (e["metadata"].get("RELATIONS") or {}).get("supersedes", [])
            if isinstance(supersedes, list):
                superseded.update(supersedes)

        counts: dict[str, Any] = {}
        for e in entries:
            eid = e["metadata"].get("ID", "")
            t = e["metadata"].get("TYPE", "unknown")
            s = e["metadata"].get("STATUS", "UNKNOWN")
            if eid and eid in superseded:
                counts.setdefault("by_type", {}).setdefault(t, 0)
                counts["by_type"][t] += 1
                counts.setdefault("by_status", {}).setdefault(s, 0)
                counts["by_status"][s] += 1
                continue
            counts.setdefault("by_type", {}).setdefault(t, 0)
            counts["by_type"][t] += 1
            counts.setdefault("by_status", {}).setdefault(s, 0)
            counts["by_status"][s] += 1
            counts.setdefault("active", {}).setdefault("by_type", {}).setdefault(t, 0)
            counts["active"]["by_type"][t] += 1
            counts.setdefault("active", {}).setdefault("by_status", {}).setdefault(s, 0)
            counts["active"]["by_status"][s] += 1
        counts["total"] = len(entries)
        counts["active_total"] = sum(
            counts.get("active", {}).get("by_type", {}).values()
        )
        return counts

    def new_entry(self, type_: str, name: str, **kw) -> dict[str, Any]:
        from tracker.commands.new import create_entry
        return create_entry(self.tracker_dir, type_, name, **kw)

    def update_entry(self, entry_id_prefix: str, **kw) -> dict[str, Any]:
        from tracker.models.idgen import resolve_id_prefix
        from tracker.parsers.frontmatter import parse_entry
        from tracker.commands.new import create_entry

        parent_id = resolve_id_prefix(self.tracker_dir, entry_id_prefix)
        parent_meta = None
        parent_name = None
        for entry in scan_entries(self.tracker_dir):
            if entry["metadata"].get("ID") == parent_id:
                parent_meta = entry["metadata"]
                parent_name = parent_meta.get("NAME") or parent_meta.get("SUMMARY") or parent_id
                break

        if parent_meta is None:
            raise ValueError(f"Entry '{parent_id}' not found")

        type_ = parent_meta.get("TYPE", "bug")
        name = kw.get("name") or parent_name or parent_id
        status = kw.get("status", parent_meta.get("STATUS", "PROPOSED"))

        return create_entry(
            self.tracker_dir, type_, name,
            supersedes=parent_id,
            status=status,
            priority=kw.get("priority") or parent_meta.get("PRIORITY"),
            severity=kw.get("severity") or parent_meta.get("SEVERITY"),
            effort=kw.get("effort") or parent_meta.get("EFFORT"),
            owner=kw.get("owner") or parent_meta.get("OWNER"),
            tags=kw.get("tags", ""),
            note=kw.get("note", ""),
            description=kw.get("description", ""),
        )

    def close_entry(self, entry_id_prefix: str, resolution: str = "") -> dict[str, Any]:
        from tracker.models.idgen import resolve_id_prefix
        from tracker.parsers.frontmatter import parse_entry
        from tracker.commands.new import create_entry

        parent_id = resolve_id_prefix(self.tracker_dir, entry_id_prefix)
        parent_meta = None
        parent_name = None
        for entry in scan_entries(self.tracker_dir):
            if entry["metadata"].get("ID") == parent_id:
                parent_meta = entry["metadata"]
                parent_name = parent_meta.get("NAME") or parent_meta.get("SUMMARY") or parent_id
                break

        if parent_meta is None:
            raise ValueError(f"Entry '{parent_id}' not found")

        type_ = parent_meta.get("TYPE", "bug")
        name = parent_name or parent_id

        return create_entry(
            self.tracker_dir, type_, name,
            supersedes=parent_id,
            status="DONE",
            priority=parent_meta.get("PRIORITY"),
            severity=parent_meta.get("SEVERITY"),
            effort=parent_meta.get("EFFORT"),
            owner=parent_meta.get("OWNER"),
            description=resolution,
        )

    def history(self, entry_id_prefix: str) -> list[dict[str, Any]]:
        from tracker.models.idgen import resolve_id_prefix
        entry_id = resolve_id_prefix(self.tracker_dir, entry_id_prefix)

        entries_map = {}
        for entry in scan_entries(self.tracker_dir):
            eid = entry["metadata"].get("ID", "")
            if eid:
                entries_map[eid] = entry

        if entry_id not in entries_map:
            raise ValueError(f"Entry '{entry_id}' not found")

        chain = []
        chain.append(entries_map[entry_id])
        cursor = entry_id
        while True:
            relations = entries_map[cursor]["metadata"].get("RELATIONS", {}) or {}
            supersedes = relations.get("supersedes", [])
            if supersedes:
                parent = supersedes[0]
                if parent in entries_map:
                    chain.append(entries_map[parent])
                    cursor = parent
                else:
                    break
            else:
                break
        chain.reverse()
        return [{
            "id": e["metadata"].get("ID"),
            "type": e["metadata"].get("TYPE"),
            "status": e["metadata"].get("STATUS"),
            "name": e["metadata"].get("NAME") or e["metadata"].get("SUMMARY", ""),
            "created_at": e["metadata"].get("CREATED_AT"),
            "body": e.get("body", ""),
        } for e in chain]


__all__ = ["Tracker"]
