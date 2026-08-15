"""`tracker similar FILE` — find entries similar to a seed entry."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from tracker._utils import find_tracker_root
from tracker.parsers.frontmatter import scan_entries
from tracker.services.index_builder import is_dirty, rebuild as rebuild_index
from tracker.services.searcher import TantivySearcher, make_searcher


def _resolve_target(root: Path, target: str) -> str | None:
    """Resolve a target string to a full entry ID."""
    from tracker.models.idgen import resolve_id_prefix
    if re.match(r"^[A-Z]{2,5}-", target):
        try:
            resolved = resolve_id_prefix(root, target)
            if resolved:
                return resolved
        except ValueError:
            pass
    for entry in scan_entries(root):
        rel = str(entry["path"].relative_to(root))
        if rel == target or entry["path"].name == target:
            return entry["metadata"].get("ID")
    return None


def _find_doc_address(index, entry_id: str):
    """Find the DocAddress for an entry by ID.

    The tantivy ``id`` field is tokenized (whitespace/alphanumeric),
    so we iterate over docs via ``all_query`` and match on the stored
    ``id`` value.
    """
    import tantivy
    searcher = index.searcher()
    all_q = tantivy.Query.all_query()
    hits = searcher.search(all_q, 5000).hits
    for _score, addr in hits:
        doc = searcher.doc(addr)
        stored_id = doc["id"][0] if doc["id"] else ""
        if stored_id == entry_id:
            return addr
    return None


def _format_results(results: list[dict], fmt: str) -> None:
    if fmt == "json":
        for r in results:
            print(json.dumps({
                "id": r.get("id"),
                "type": r.get("type"),
                "status": r.get("status"),
                "score": r.get("score"),
                "snippet": r.get("snippet", ""),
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


def cmd_similar(args) -> None:
    root = find_tracker_root()

    target_id = _resolve_target(root, args.file)
    if target_id is None:
        print(f"error: no entry found for {args.file!r}", file=sys.stderr)
        raise SystemExit(2)

    if is_dirty(root):
        rebuild_index(root)

    searcher = make_searcher(root)
    if not isinstance(searcher, TantivySearcher):
        print("error: similar requires tantivy", file=sys.stderr)
        raise SystemExit(2)

    index = searcher._ensure_index()
    doc_addr = _find_doc_address(index, target_id)
    if doc_addr is None:
        print(f"error: {target_id!r} not found in index; run `tracker rebuild`",
              file=sys.stderr)
        raise SystemExit(2)
    import tantivy
    query = tantivy.Query.more_like_this_query(
        doc_addr, min_doc_frequency=0, min_term_frequency=0,
    )
    raw_hits = index.searcher().search(query, args.limit + 1).hits

    results: list[dict] = []
    for score, addr in raw_hits:
        doc = index.searcher().doc(addr)
        eid = doc["id"][0] if doc["id"] else ""
        if eid == target_id:
            continue
        results.append({
            "id": eid,
            "type": (doc["type"][0] if doc["type"] else "").upper(),
            "status": (doc["status"][0] if doc["status"] else "").upper(),
            "name": doc["title"][0] if doc["title"] else "",
            "path": "",
            "score": round(float(score), 4),
            "snippet": "",
        })
        if len(results) >= args.limit:
            break

    _format_results(results, args.format)


def add_arguments(p: argparse.ArgumentParser) -> None:
    """Register similar command arguments."""
    p.add_argument("file", help="Entry ID prefix or filename")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--format", choices=["table", "json", "ids"], default="table")
