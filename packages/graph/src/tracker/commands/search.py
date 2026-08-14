from tracker._utils import find_tracker_root
from tracker.services.searcher import Searcher


def cmd_search(args) -> None:
    root = find_tracker_root()
    relation_filters: dict[str, str] = {}
    for rel_type in ("fixes", "part_of", "depends_on", "blocks", "related"):
        target = getattr(args, rel_type, None)
        if target:
            relation_filters[rel_type] = target
    results = Searcher(root).search(
        args.query,
        type_filter=getattr(args, "type_filter", None),
        status_filter=getattr(args, "status_filter", None),
        relation_filters=relation_filters or None,
    )
    if not results:
        print("No results found")
        return
    print(f"{'ID':<14} {'Type':<10} {'Status':<14} {'Score':<6} Snippet")
    print("-" * 100)
    for r in results:
        eid = r.get("id", "?") or "?"
        print(f"{eid:<14} {r.get('type', ''):<10} {r.get('status', ''):<14} {r.get('score', 0):<6} {r.get('snippet', '')[:70]}")
