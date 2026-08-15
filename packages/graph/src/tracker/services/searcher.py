"""Search engines for tracker entries.

Two engines:

- ``BM25FSearcher``: hand-rolled BM25F scorer. Re-reads every .md on each call.
  Kept as a fallback when tantivy is not importable.
- ``TantivySearcher``: persistent inverted index via tantivy. Lazy-loads the
  on-disk index, supports tantivy's query grammar (phrases, field scoping,
  boolean operators, fuzzy), and field boosts.

Use ``make_searcher(tracker_dir)`` to pick the right one.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from tracker.models.idgen import resolve_id_prefix
from tracker.parsers.frontmatter import scan_entries

try:
    import tantivy
except ImportError:
    tantivy = None  # type: ignore[assignment]


ID_PREFIX_RE = re.compile(r"^[A-Z]{2,5}-\w*[0-9]\w*$")


class BM25FSearcher:
    FIELD_WEIGHTS = {"frontmatter": 3.0, "body": 1.0}
    K1 = 1.2
    B = 0.75

    def __init__(self, tracker_dir: Path):
        self.tracker_dir = tracker_dir

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def _extract_field_tokens(self, entry: dict[str, Any]) -> dict[str, Counter]:
        meta = entry["metadata"]
        body = entry.get("body", "")
        fm_parts: list[str] = []
        for key, val in meta.items():
            if key == "COMPUTED":
                continue
            if isinstance(val, list):
                fm_parts.extend(str(v) for v in val)
            elif val is not None:
                fm_parts.append(str(val))
        return {
            "frontmatter": Counter(self._tokenize(" ".join(fm_parts))),
            "body": Counter(self._tokenize(body)),
        }

    def search(self, query: str, *, type_filter: str | None = None,
               status_filter: str | None = None,
               relation_filters: dict[str, str] | None = None,
               verified_by_filter: str | None = None,
               chain_heads_only: bool = False,
               limit: int = 25,
               sort: str = "relevance") -> list[dict[str, Any]]:
        entries = scan_entries(self.tracker_dir)
        if relation_filters:
            entries = self._apply_relation_filters(entries, relation_filters)
        if verified_by_filter:
            entries = [
                e for e in entries
                if verified_by_filter.lower() in (e["metadata"].get("VERIFIED_BY", "") or "").lower()
            ]
        if type_filter:
            entries = [e for e in entries if (e["metadata"].get("TYPE") or "").lower() == type_filter.lower()]
        if status_filter:
            entries = [e for e in entries if e["metadata"].get("STATUS") == status_filter]
        if not entries:
            return []

        query_terms = self._tokenize(query)
        if not query_terms:
            return []

        doc_fields = [self._extract_field_tokens(e) for e in entries]
        n = len(entries)
        idf: dict[str, float] = {}
        for term in query_terms:
            doc_count = sum(
                1 for df in doc_fields
                if term in df["frontmatter"] or term in df["body"]
            )
            idf[term] = math.log(1 + (n - doc_count + 0.5) / (doc_count + 0.5))
        avg_len: dict[str, float] = {}
        for field in ("frontmatter", "body"):
            lengths = [sum(df[field].values()) for df in doc_fields]
            avg_len[field] = sum(lengths) / n if n else 1.0

        results: list[dict[str, Any]] = []
        for i, entry in enumerate(entries):
            df = doc_fields[i]
            meta = entry["metadata"]
            score = 0.0
            for term in query_terms:
                for field in ("frontmatter", "body"):
                    tf = df[field].get(term, 0)
                    if tf > 0:
                        field_len = sum(df[field].values())
                        avg = avg_len[field] or 1.0
                        num = tf * (self.K1 + 1)
                        den = tf + self.K1 * (1 - self.B + self.B * (field_len / avg))
                        score += self.FIELD_WEIGHTS[field] * idf[term] * (num / den)
            if score > 0:
                results.append({
                    "id": meta.get("ID"),
                    "type": meta.get("TYPE"),
                    "status": meta.get("STATUS"),
                    "priority": meta.get("PRIORITY"),
                    "name": meta.get("NAME") or meta.get("SUMMARY") or entry["path"].stem,
                    "path": str(entry["path"].relative_to(self.tracker_dir)),
                    "score": round(score, 2),
                    "snippet": self._snippet(entry.get("body", ""), query_terms),
                    "updated_at": meta.get("UPDATED_AT", ""),
                    "created_at": meta.get("CREATED_AT", ""),
                })

        results.sort(key=lambda r: r["score"], reverse=True)

        if chain_heads_only:
            superseded_ids = self._collect_superseded_ids(scan_entries(self.tracker_dir))
            results = [r for r in results if r["id"] not in superseded_ids]

        if sort == "date":
            results.sort(
                key=lambda r: r.get("updated_at") or r.get("created_at") or "",
                reverse=True,
            )

        return results[:limit]

    @staticmethod
    def _collect_superseded_ids(entries: list[dict[str, Any]]) -> set[str]:
        superseded: set[str] = set()
        for e in entries:
            relations = e["metadata"].get("RELATIONS", {}) or {}
            for target in relations.get("supersedes", []) or []:
                superseded.add(target)
        return superseded

    @staticmethod
    def _apply_relation_filters(entries: list[dict[str, Any]], relation_filters: dict[str, str]) -> list[dict[str, Any]]:
        def matches(entry: dict[str, Any]) -> bool:
            relations = entry["metadata"].get("RELATIONS", {}) or {}
            for rel_type, target in relation_filters.items():
                if target not in (relations.get(rel_type) or []):
                    return False
            return True
        return [e for e in entries if matches(e)]

    @staticmethod
    def _snippet(body: str, query_terms: list[str], context: int = 60) -> str:
        lower = body.lower()
        for term in query_terms:
            idx = lower.find(term)
            if idx >= 0:
                start = max(0, idx - context)
                end = min(len(body), idx + len(term) + context)
                snippet = body[start:end].replace("\n", " ").strip()
                if start > 0:
                    snippet = "..." + snippet
                if end < len(body):
                    snippet = snippet + "..."
                return snippet
        return body[: 2 * context].replace("\n", " ").strip() + ("..." if len(body) > 2 * context else "")


def _strip_invalid_field_tokens(query: str, valid_fields: set[str]) -> tuple[str, str]:
    """Strip ``field:value`` tokens whose field is not in ``valid_fields``.

    Tantivy's query parser raises ``ValueError: Field does not exist: 'X'``
    on unquoted ``field:value`` tokens referencing an unknown field. This
    helper removes those tokens (preserving the surrounding boolean
    prefix ``+``/``-``) so the parser can succeed on the remaining query.

    Tokens inside double-quoted phrases are NOT touched — quoted text is
    opaque to tantivy's field parser. Only bare ``field:value`` patterns
    matching ``[+-]?\\w+:\\S+`` are considered.

    Returns:
        ``(sanitized_query, offending_field)`` — the cleaned query string
        and the first removed field name (or ``""`` if none was found).
    """
    import re as _re
    pattern = _re.compile(r'(?<!\w)([+-]?)(\w+):(\S+)')
    offending = ""

    def _maybe_strip(match: _re.Match[str]) -> str:
        nonlocal offending
        prefix, field, _value = match.group(1), match.group(2), match.group(3)
        if field in valid_fields:
            return match.group(0)
        if not offending:
            offending = field
        return ""

    sanitized = pattern.sub(_maybe_strip, query)
    sanitized = _re.sub(r"\s{2,}", " ", sanitized).strip()
    return sanitized, offending


class TantivySearcher:

    DEFAULT_FIELDS = ["title", "summary", "body", "tags"]
    FIELD_BOOSTS = {"title": 5.0, "summary": 3.0, "tags": 2.0, "body": 1.0}
    SEARCH_LIMIT = 1000

    def __init__(self, tracker_dir: Path):
        self.tracker_dir = tracker_dir
        self._index = None
        self._entries_cache: list[dict[str, Any]] | None = None

    def _ensure_index(self) -> tantivy.Index:
        if self._index is None:
            from tracker.services.index_builder import open_index, index_exists
            if not index_exists(self.tracker_dir):
                raise FileNotFoundError(
                    f"tantivy index not found at {self.tracker_dir / '.tantivy'}; run `tracker rebuild` first"
                )
            self._index = open_index(self.tracker_dir)
            self._index.reload()
        return self._index

    def _ensure_entries(self) -> list[dict[str, Any]]:
        if self._entries_cache is None:
            self._entries_cache = scan_entries(self.tracker_dir)
        return self._entries_cache

    @staticmethod
    def _id_prefix_lookup(tracker_dir: Path, query: str) -> list[dict[str, Any]] | None:
        """Resolve a single-token query as an entry ID prefix.

        Returns:
        - ``None`` if the query is not a single ID-shaped token (caller should
          fall through to tantivy full-text search).
        - ``[]`` if the prefix matches no entry (clean miss).
        - List with one entry dict if the prefix resolves to exactly one entry.
        - Propagates ``ValueError`` if the prefix matches multiple entries
          (ambiguous — caller should surface to the user).
        """
        tokens = query.split()
        if len(tokens) != 1:
            return None
        if not ID_PREFIX_RE.match(tokens[0]):
            return None
        resolved = resolve_id_prefix(tracker_dir, tokens[0])
        for entry in scan_entries(tracker_dir):
            if entry["metadata"].get("ID") == resolved:
                return [{
                    "id": resolved,
                    "type": entry["metadata"].get("TYPE"),
                    "status": entry["metadata"].get("STATUS"),
                    "priority": entry["metadata"].get("PRIORITY"),
                    "name": entry["metadata"].get("NAME") or entry["metadata"].get("SUMMARY") or entry["path"].stem,
                    "path": str(entry["path"].relative_to(tracker_dir)),
                    "score": 0.0,
                    "snippet": entry.get("body", "")[:120].replace("\n", " ").strip(),
                    "updated_at": entry["metadata"].get("UPDATED_AT", ""),
                    "created_at": entry["metadata"].get("CREATED_AT", ""),
                }]
        return []

    @staticmethod
    def _build_query_string(query: str, type_filter: str | None,
                             status_filter: str | None,
                             relation_filters: dict[str, str] | None,
                             verified_by_filter: str | None) -> str:
        parts: list[str] = []
        if type_filter:
            parts.append(f"+type:{type_filter.lower()}")
        if status_filter:
            parts.append(f"+status:{status_filter.lower()}")
        if relation_filters:
            for rel_type, target in relation_filters.items():
                parts.append(f"+{rel_type}:{target}")
        if verified_by_filter:
            parts.append(f"+verified_by:{verified_by_filter}")
        if query.strip():
            parts.append(query.strip())
        return " ".join(parts) if parts else "*"

    def _filter_chain_heads(self, hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
        superseded: set[str] = set()
        for entry in self._ensure_entries():
            relations = entry["metadata"].get("RELATIONS", {}) or {}
            for target in relations.get("supersedes", []) or []:
                superseded.add(target)
        return [r for r in hits if r["id"] not in superseded]

    def search(self, query: str, *, type_filter: str | None = None,
               status_filter: str | None = None,
               relation_filters: dict[str, str] | None = None,
               verified_by_filter: str | None = None,
               chain_heads_only: bool = False,
               limit: int = 25,
               sort: str = "relevance") -> list[dict[str, Any]]:
        # ID-prefix fast path (propagates ValueError for ambiguous prefixes).
        id_hits = self._id_prefix_lookup(self.tracker_dir, query)
        if id_hits is not None:
            return id_hits[:limit]

        index = self._ensure_index()
        from tracker.services.index_builder import TEXT_FIELDS
        valid_fields = set(TEXT_FIELDS)
        qs = self._build_query_string(query, type_filter, status_filter,
                                       relation_filters, verified_by_filter)
        try:
            parsed = index.parse_query(qs, self.DEFAULT_FIELDS, field_boosts=self.FIELD_BOOSTS)
        except Exception as exc:
            sanitized, offending = _strip_invalid_field_tokens(qs, valid_fields)
            try:
                parsed = index.parse_query(sanitized, self.DEFAULT_FIELDS, field_boosts=self.FIELD_BOOSTS)
            except Exception:
                sanitized_user, offending_user = _strip_invalid_field_tokens(
                    query.strip() or "*", valid_fields)
                try:
                    parsed = index.parse_query(sanitized_user, self.DEFAULT_FIELDS,
                                                field_boosts=self.FIELD_BOOSTS)
                except Exception as final_exc:
                    raise ValueError(
                        f"search query parse error: {query!r}; "
                        f"offending token: {offending_user or offending or '?'}"
                    ) from final_exc
        searcher = index.searcher()
        raw_hits = searcher.search(parsed, self.SEARCH_LIMIT)

        results: list[dict[str, Any]] = []
        addrs: list[tuple[Any, Any]] = []
        for score, addr in raw_hits.hits:
            doc = searcher.doc(addr)
            entry_id = doc["id"][0] if doc["id"] else ""
            results.append({
                "id": entry_id,
                "type": (doc["type"][0] if doc["type"] else "").upper(),
                "status": (doc["status"][0] if doc["status"] else "").upper(),
                "name": doc["title"][0] if doc["title"] else "",
                "path": "",
                "score": round(float(score), 4),
                "snippet": "",
                "updated_at": doc["updated_at"][0] if doc["updated_at"] else 0,
                "created_at": doc["created_at"][0] if doc["created_at"] else 0,
            })
            addrs.append((score, addr))

        # Snippet generation requires re-fetching docs; only do it for the
        # candidate set we're actually returning.
        try:
            sg = tantivy.SnippetGenerator.create(searcher, parsed, index.schema, "body")
            for (score, addr), r in zip(addrs, results):
                doc = searcher.doc(addr)
                snippet = sg.snippet_from_doc(doc)
                r["snippet"] = snippet.to_html()[:160] if snippet else ""
        except Exception:
            for r in results:
                r["snippet"] = ""

        if sort == "date":
            results.sort(
                key=lambda r: (r.get("updated_at") or 0, r.get("created_at") or 0),
                reverse=True,
            )

        if chain_heads_only:
            results = self._filter_chain_heads(results)

        return results[:limit]

    def search_with_query(
        self, query: tantivy.Query, *, chain_heads_only: bool = False,
        limit: int = 25, sort: str = "relevance",
    ) -> list[dict[str, Any]]:
        """Run a pre-built ``tantivy.Query`` against the open index.

        Used by ``query_parser`` callers (``cmd_search`` and
        ``cmd_similar``) that build a programmatic query from a
        ``ParsedSearch``. Returns the same result-dict shape as
        :meth:`search`.
        """
        index = self._ensure_index()
        searcher = index.searcher()
        raw_hits = searcher.search(query, self.SEARCH_LIMIT)

        results: list[dict[str, Any]] = []
        addrs: list[tuple[Any, Any]] = []
        for score, addr in raw_hits.hits:
            doc = searcher.doc(addr)
            entry_id = doc["id"][0] if doc["id"] else ""
            results.append({
                "id": entry_id,
                "type": (doc["type"][0] if doc["type"] else "").upper(),
                "status": (doc["status"][0] if doc["status"] else "").upper(),
                "name": doc["title"][0] if doc["title"] else "",
                "path": "",
                "score": round(float(score), 4),
                "snippet": "",
                "updated_at": doc["updated_at"][0] if doc["updated_at"] else 0,
                "created_at": doc["created_at"][0] if doc["created_at"] else 0,
            })
            addrs.append((score, addr))

        # Snippet generation
        try:
            sg = tantivy.SnippetGenerator.create(searcher, query, index.schema, "body")
            for (score, addr), r in zip(addrs, results):
                doc = searcher.doc(addr)
                snippet = sg.snippet_from_doc(doc)
                r["snippet"] = snippet.to_html()[:160] if snippet else ""
        except Exception:
            for r in results:
                r["snippet"] = ""

        if sort == "date":
            results.sort(
                key=lambda r: (r.get("updated_at") or 0, r.get("created_at") or 0),
                reverse=True,
            )

        if chain_heads_only:
            results = self._filter_chain_heads(results)

        return results[:limit]


def make_searcher(tracker_dir: Path) -> BM25FSearcher | TantivySearcher:
    """Return the best searcher available for this Python environment."""
    if tantivy is not None:
        return TantivySearcher(tracker_dir)
    return BM25FSearcher(tracker_dir)


def Searcher(tracker_dir: Path) -> BM25FSearcher | TantivySearcher:
    """Backward-compat alias. Existing callers do ``Searcher(root)``."""
    return make_searcher(tracker_dir)
