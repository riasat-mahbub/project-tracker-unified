from tracker._utils import find_tracker_root
from tracker.parsers.frontmatter import scan_entries
from tracker.services.graph_builder import GraphBuilder
from tracker.services.dashboard_builder import DashboardBuilder
from tracker.services.index_builder import rebuild as rebuild_index, clear_dirty


def cmd_rebuild(args) -> None:
    root = find_tracker_root()
    entries = scan_entries(root)
    graph = GraphBuilder(entries, tracker_dir=root).build()
    DashboardBuilder(root, entries, graph).rebuild_all()
    indexed = rebuild_index(root)
    clear_dirty(root)
    print(f"Rebuilt graph.json ({len(graph.nodes)} nodes) for {len(entries)} entries; indexed {indexed} entries in .tantivy/")
