"""`tracker search` command.

Parses query tokens via :mod:`tracker.services.query_parser` and runs
against the tantivy-backed index. Supports four modes (plain, phrase,
regex, fuzzy) selected via ``--mode`` plus inline ``OR``/``NOT``
keywords. Output filters: chain-head (default ON, opt out with
``--all``), ``--limit``, ``--format``, ``--sort``.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from tracker._utils import find_tracker_root
from tracker.services.query_parser import (
    QueryParseError,
    build_tantivy_query,
    parse_search_args,
)
from tracker.services.searcher import BM25FSearcher, TantivySearcher, make_searcher


_FALLBACK_WARNING = (
    "warning: running in BM25F fallback mode; tantivy unavailable.\n"
    "         results may differ from tantivy mode.\n"
    "         install tantivy: pip install project-tracker-graph (or run `tracker init`)"
)

def _shell_split(s: str) -> list[str]:
    """Split a single query string into tokens, respecting quotes.

    Uses ``shlex`` so that ``'"race condition" type:bug'`` becomes
    ``['"race condition"', 'type:bug']`` — the parser later strips
    the quote pair to recover the phrase.
    """
    import shlex
    if not s:
        return []
    return shlex.split(s)


def _ensure_index_fresh(root: Path, searcher: BM25FSearcher | TantivySearcher) -> None:
    """Rebuild inline if dirty (small tracker) or warn (large tracker)."""
    from tracker.services.index_builder import (
        ENTRY_COUNT_AUTO_REBUILD_THRESHOLD,
        clear_dirty,
        entry_count,
        is_dirty,
        rebuild as rebuild_index,
    )
    if not is_dirty(root):
        return
    n = entry_count(root)
    skip_env = os.environ.get("TRACKER_SKIP_AUTO_REBUILD")
    if isinstance(searcher, BM25FSearcher):
        print(
            f"warning: index may be stale ({n} entries); "
            f"run `tracker rebuild` to refresh (BM25F fallback in use; tantivy unavailable)",
            file=sys.stderr,
        )
    elif n < ENTRY_COUNT_AUTO_REBUILD_THRESHOLD:
        if skip_env:
            print(
                f"warning: index stale ({n} entries); TRACKER_SKIP_AUTO_REBUILD=1 set, "
                f"skipping inline rebuild — results may not reflect recent writes",
                file=sys.stderr,
            )
        else:
            rebuild_index(root)
            clear_dirty(root)
    else:
        print(
            f"warning: index stale ({n} entries; >= {ENTRY_COUNT_AUTO_REBUILD_THRESHOLD}); "
            f"inline rebuild disabled — run `tracker rebuild` to refresh",
            file=sys.stderr,
        )



def _format_results(results: list[dict], fmt: str) -> None:
    if fmt == "json":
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


def cmd_search(args) -> None:
    root = find_tracker_root()
    searcher = make_searcher(root)
    if isinstance(searcher, BM25FSearcher):
        print(_FALLBACK_WARNING, file=sys.stderr)

    _ensure_index_fresh(root, searcher)

    if not isinstance(searcher, TantivySearcher):
        # BM25F fallback: legacy keyword-based path
        _cmd_search_legacy(searcher, args)
        return

    # Parse the new grammar
    raw_tokens = _shell_split(getattr(args, "query", "") or "")
    try:
        parsed = parse_search_args(raw_tokens)
    except QueryParseError as exc:
        print(f"error: {exc.format()}", file=sys.stderr)
        raise SystemExit(2)

    # ID-prefix fast path
    id_tok = parsed.single_token_id_candidate()
    if id_tok is not None:
        from tracker.models.idgen import resolve_id_prefix
        try:
            resolved = resolve_id_prefix(root, id_tok)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            raise SystemExit(2)
        # Treat as a single-result lookup
        if resolved is None:
            print("No results found")
            return
        from tracker.parsers.frontmatter import scan_entries
        for entry in scan_entries(root):
            if entry["metadata"].get("ID") == resolved:
                results = [{
                    "id": resolved,
                    "type": entry["metadata"].get("TYPE"),
                    "status": entry["metadata"].get("STATUS"),
                    "name": entry["metadata"].get("NAME") or entry["metadata"].get("SUMMARY") or entry["path"].stem,
                    "path": str(entry["path"].relative_to(root)),
                    "score": 0.0,
                    "snippet": entry.get("body", "")[:120].replace("\n", " ").strip(),
                    "updated_at": entry["metadata"].get("UPDATED_AT", ""),
                    "created_at": entry["metadata"].get("CREATED_AT", ""),
                }]
                break
        else:
            results = []
        results = results[:getattr(args, "limit", 25)]
        _format_results(results, getattr(args, "format", "table"))
        return
    # Programmatic tantivy query (catch QueryParseError from any builder)
    try:
        mode = getattr(args, "mode", "plain")
        if mode == "plain":
            query = build_tantivy_query(parsed, searcher._ensure_index().schema)
        elif mode == "phrase":
            query = _build_phrase_query(parsed, searcher._ensure_index().schema)
        elif mode == "regex":
            query = _build_regex_query(parsed, searcher._ensure_index().schema)
        elif mode == "fuzzy":
            query = _build_fuzzy_query(parsed, searcher._ensure_index().schema)
        else:
            query = build_tantivy_query(parsed, searcher._ensure_index().schema)
    except QueryParseError as exc:
        print(f"error: {exc.format()}", file=sys.stderr)
        raise SystemExit(2)

    results = searcher.search_with_query(
        query,
        chain_heads_only=not getattr(args, "all_flag", False),
        limit=getattr(args, "limit", 25),
        sort=getattr(args, "sort", "relevance"),
    )
    if not results:
        print("No results found")
        return
    _format_results(results, getattr(args, "format", "table"))


def _apply_mode(parsed, mode: str, distance: int):
    """Return a copy of parsed with mode and distance overridden."""
    from dataclasses import replace
    return replace(parsed, mode=mode, distance=distance)


def _build_phrase_query(parsed, schema):
    """Phrase mode: every quoted_phrase becomes a phrase clause; filters
    apply as Must. Empty query + filters = all_query.
    """
    import tantivy
    if not parsed.quoted_phrases and not parsed.filters and not parsed.filter_excludes:
        return tantivy.Query.all_query()
    # Reuse the parser's plain builder — phrases are already phrase
    # clauses inside build_tantivy_query.
    return build_tantivy_query(parsed, schema)


def _build_regex_query(parsed, schema):
    """Regex mode: each query_term is treated as a regex on body."""
    import tantivy
    subqs: list[dict] = []
    for term in parsed.query_terms:
        if term in ("OR", "AND"):
            continue
        try:
            q = tantivy.Query.regex_query(schema, "body", term)
        except Exception as exc:
            from tracker.services.query_parser import QueryParseError
            raise QueryParseError(f"regex compile failed: {term!r} ({exc})") from exc
        subqs.append({"occur": tantivy.Occur.Should, "query": q})
    if not subqs:
        return tantivy.Query.all_query()
    if len(subqs) == 1:
        return subqs[0]["query"]
    return tantivy.Query.boolean_query(subqs, minimum_number_should_match=1)


def _build_fuzzy_query(parsed, schema):
    """Fuzzy mode: each query_term is a fuzzy_term_query OR'd."""
    import tantivy
    subqs: list[dict] = []
    for term in parsed.query_terms:
        if term in ("OR", "AND"):
            continue
        try:
            q = tantivy.Query.fuzzy_term_query(
                schema, "body", term, distance=parsed.distance,
                transposition_cost_one=True, prefix=False,
            )
        except Exception as exc:
            from tracker.services.query_parser import QueryParseError
            raise QueryParseError(f"fuzzy query failed for {term!r}: {exc}") from exc
        subqs.append({"occur": tantivy.Occur.Should, "query": q})
    if not subqs:
        return tantivy.Query.all_query()
    if len(subqs) == 1:
        return subqs[0]["query"]
    return tantivy.Query.boolean_query(subqs, minimum_number_should_match=1)


def _cmd_search_legacy(
    searcher: BM25FSearcher, args,
) -> None:
    """Legacy fallback path when tantivy is unavailable.

    Best-effort: filter on type/status via BM25F kwargs; otherwise free-text.
    """
    raw_tokens = list(getattr(args, "query", []) or [])
    query_text = " ".join(raw_tokens)
    results = searcher.search(query_text, limit=getattr(args, "limit", 25))
    if not results:
        print("No results found")
        return
    _format_results(results, getattr(args, "format", "table"))


def add_arguments(p: argparse.ArgumentParser) -> None:
    """Register search command arguments on a parser."""
    p.add_argument("query", nargs=argparse.REMAINDER,
                    help="Query tokens (e.g. auth type:bug NOT status:done)")
    p.add_argument("--mode", choices=["plain", "phrase", "regex", "fuzzy"],
                    default="plain")
    p.add_argument("--distance", type=int, default=1,
                    help="Edit distance for --mode fuzzy (default 1)")
    p.add_argument("--all", dest="all_flag", action="store_true",
                    help="Include superseded entries (default: chain heads only)")
    p.add_argument("--limit", type=int, default=25)
    p.add_argument("--format", choices=["table", "json", "ids"], default="table")
    p.add_argument("--sort", choices=["relevance", "date"], default="relevance")
