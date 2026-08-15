import sys

from tracker._utils import find_tracker_root
from tracker.services.searcher import BM25FSearcher, make_searcher


_FALLBACK_WARNING = (
    "warning: running in BM25F fallback mode; tantivy unavailable.\n"
    "         results may differ from tantivy mode.\n"
    "         install tantivy: pip install project-tracker-graph (or run `tracker init`)"
)


def cmd_search(args) -> None:
    root = find_tracker_root()
    relation_filters: dict[str, str] = {}
    for rel_type in ("fixes", "part_of", "depends_on", "blocks", "related"):
        target = getattr(args, rel_type, None)
        if target:
            relation_filters[rel_type] = target

    searcher = make_searcher(root)
    if isinstance(searcher, BM25FSearcher):
        print(_FALLBACK_WARNING, file=sys.stderr)

    results = searcher.search(
        args.query,
        type_filter=getattr(args, "type_filter", None),
        status_filter=getattr(args, "status_filter", None),
        relation_filters=relation_filters or None,
        verified_by_filter=getattr(args, "verified_by", None),
        chain_heads_only=not getattr(args, "all", False),
        limit=getattr(args, "limit", 25),
        sort=getattr(args, "sort", "relevance"),
    )
    if not results:
        print("No results found")
        return
    fmt = getattr(args, "format", "table")
    if fmt == "json":
        import json
        for r in results:
            print(json.dumps({
                "id": r.get("id"),
                "type": r.get("type"),
                "status": r.get("status"),
                "score": r.get("score"),
                "snippet": r.get("snippet", ""),
                "path": r.get("path"),
                "name": r.get("name"),
            }))
        return
    if fmt == "ids":
        for r in results:
            print(r.get("id"))
        return
    print(f"{'ID':<14} {'Type':<10} {'Status':<14} {'Score':<6} Snippet")
    print("-" * 100)
    for r in results:
        eid = r.get("id", "?") or "?"
        snippet = (r.get("snippet", "") or "")[:70]
        print(f"{eid:<14} {r.get('type', ''):<10} {r.get('status', ''):<14} {r.get('score', 0):<6} {snippet}")
