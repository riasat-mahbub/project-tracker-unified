import json
from pathlib import Path
from typing import Any


class DashboardBuilder:
    def __init__(self, tracker_dir: Path, entries: list[dict], graph: "GraphBuilder"):
        self.tracker_dir = tracker_dir
        self.entries = entries
        self.graph = graph

    def rebuild_all(self) -> None:
        self._write_graph_json()

    def _write_graph_json(self) -> None:
        (self.tracker_dir / "graph.json").write_text(
            json.dumps(self.graph.to_json(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
