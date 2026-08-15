"""Unified query parser for `tracker search` and `tracker similar`."""
from __future__ import annotations

import difflib
import re
import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


VALID_FIELDS = (
    "type", "status", "owner", "tag",
    "fixes", "part_of", "depends_on", "blocks", "related", "verified_by",
    "is",
)

VALID_TYPES = {"bug", "feature", "adr", "task"}

VALID_STATUSES = {
    "PROPOSED", "PLANNED", "IN_PROGRESS", "BLOCKED",
    "DONE", "WONTFIX", "CANCELLED", "ABANDONED", "DUPLICATE",
}

IS_QUALIFIER_MAP = {
    "open": {"PROPOSED", "PLANNED", "IN_PROGRESS", "BLOCKED"},
    "closed": {"DONE", "WONTFIX", "CANCELLED", "ABANDONED", "DUPLICATE"},
    "active": {"PROPOSED", "IN_PROGRESS"},
}

ID_PREFIX_RE = re.compile(r"^[A-Z]{2,5}-\w*[0-9]\w*$")


class QueryParseError(ValueError):
    """User-facing parse error with optional suggestion."""

    def __init__(self, message: str, *, suggestion: str | None = None) -> None:
        super().__init__(message)
        self.suggestion = suggestion

    def format(self) -> str:
        if self.suggestion:
            return f"{self}\n       {self.suggestion}"
        return str(self)


@dataclass(frozen=True)
class ParsedSearch:
    mode: str = "plain"
    distance: int = 1
    query_terms: tuple[str, ...] = ()
    quoted_phrases: tuple[str, ...] = ()
    excludes: tuple[str, ...] = ()
    filters: dict[str, tuple[str, ...]] = field(default_factory=dict)
    filter_excludes: dict[str, tuple[str, ...]] = field(default_factory=dict)
    or_groups: tuple[tuple[str, ...], ...] = ()
    is_qualifier: str | None = None
    raw_query: str = ""

    def is_filter_only(self) -> bool:
        return (not self.query_terms and not self.quoted_phrases
                and not self.excludes and not self.or_groups)

    def single_token_id_candidate(self) -> str | None:
        if self.or_groups or self.excludes or self.quoted_phrases:
            return None
        if len(self.query_terms) != 1:
            return None
        tok = self.query_terms[0]
        if ID_PREFIX_RE.match(tok):
            return tok
        return None


def suggest_field(bad: str, valid: set[str]) -> str | None:
    matches = difflib.get_close_matches(bad, sorted(valid), n=1, cutoff=0.6)
    return matches[0] if matches else None


def shell_split(s: str) -> list[str]:
    if not s:
        return []
    return shlex.split(s)


def _resolve_or(
    tokens: list[str], excludes: list[str],
) -> tuple[list[str], list[tuple[str, ...]]]:
    """Walk tokens; consume NOT/OR/AND, produce flat + or_groups.

    State machine:
        flat      — non-grouped terms (implicit AND)
        current   — accumulating OR group
        or_after  — True after seeing OR; next bare term starts a fresh group
    """
    flat: list[str] = []
    groups: list[list[str]] = []
    current: list[str] = []
    or_after = False
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == "NOT":
            if i + 1 >= len(tokens):
                raise QueryParseError("NOT must be followed by a term")
            excludes.append(tokens[i + 1])
            i += 2
            continue
        if tok == "OR":
            if not current and flat:
                current.append(flat.pop())
            or_after = True
            i += 1
            continue
        if tok == "AND":
            i += 1
            continue
        if or_after:
            current.append(tok)
            or_after = False
        elif current:
            current.append(tok)
        else:
            flat.append(tok)
        i += 1
    if current:
        groups.append(current)
    return flat, [tuple(g) for g in groups]


def parse_search_args(argv: list[str]) -> ParsedSearch:
    """Parse argv into a ParsedSearch."""
    if not argv:
        return ParsedSearch(raw_query="")
    flat: list[str] = []
    phrases: list[str] = []
    excludes: list[str] = []
    filters: dict[str, list[str]] = {}
    filter_excludes: dict[str, list[str]] = {}
    is_qualifier: str | None = None

    for tok in argv:
        if tok in ("OR", "AND", "NOT"):
            flat.append(tok)
            continue

        m = re.match(r"^([a-z_]+)_bool:(and|or)$", tok)
        if m:
            cat, mode = m.group(1), m.group(2)
            if cat not in VALID_FIELDS or cat == "is":
                raise QueryParseError(
                    f"unknown filter category for boolean dispatcher: {cat!r}",
                )
            if cat not in filters:
                raise QueryParseError(
                    f"{cat}_bool:{mode} requires at least one {cat}:value",
                )
            filters.setdefault(f"{cat}_bool", []).append(mode)
            continue

        m = re.match(r"^([+-]?)(\w+):(.+)$", tok)
        if m:
            sign, key, value = m.group(1), m.group(2), m.group(3)
            if key in VALID_FIELDS:
                if key == "is":
                    v = value.lower()
                    if v not in IS_QUALIFIER_MAP:
                        raise QueryParseError(
                            f"invalid is: qualifier: {value!r}",
                            suggestion="valid: open, closed, active",
                        )
                    is_qualifier = v
                else:
                    if key == "type":
                        vv = value.lower()
                        if vv not in VALID_TYPES:
                            raise QueryParseError(
                                f"invalid type filter: {value!r}",
                                suggestion=f"valid types: {', '.join(sorted(VALID_TYPES))}",
                            )
                        value = vv
                    elif key == "status":
                        vv = value.upper()
                        if vv not in VALID_STATUSES:
                            raise QueryParseError(
                                f"invalid status filter: {value!r}",
                                suggestion=f"valid statuses: {', '.join(sorted(VALID_STATUSES))}",
                            )
                        value = vv
                    if sign == "-":
                        filter_excludes.setdefault(key, []).append(value)
                    else:
                        filters.setdefault(key, []).append(value)
                continue
            suggestion_target = suggest_field(key, set(VALID_FIELDS))
            if suggestion_target:
                hint = f"did you mean `{suggestion_target}:{value}`?"
            else:
                hint = f"valid filters: {', '.join(VALID_FIELDS)}"
            raise QueryParseError(f"{key!r} is not a recognized filter", suggestion=hint)

        if tok.startswith("-") and len(tok) > 1:
            excludes.append(tok[1:])
            continue

        if tok.startswith('"') and tok.endswith('"') and len(tok) >= 2:
            phrases.append(tok[1:-1])
            continue

        flat.append(tok)

    flat_terms, or_groups = _resolve_or(flat, excludes)

    if is_qualifier:
        is_set = IS_QUALIFIER_MAP[is_qualifier]
        for s in filters.get("status", []):
            if s not in is_set:
                raise QueryParseError(
                    f"is:{is_qualifier} contradicts status:{s.lower()}; pick one",
                )

    return ParsedSearch(
        mode="plain",
        distance=1,
        query_terms=tuple(flat_terms),
        quoted_phrases=tuple(phrases),
        excludes=tuple(excludes),
        filters={k: tuple(v) for k, v in filters.items()},
        filter_excludes={k: tuple(v) for k, v in filter_excludes.items()},
        or_groups=tuple(or_groups),
        is_qualifier=is_qualifier,
        raw_query=" ".join(argv),
    )


def parse_known_id_prefix(token: str, tracker_dir: Path) -> str | None:
    if not ID_PREFIX_RE.match(token):
        return None
    from tracker.models.idgen import resolve_id_prefix
    try:
        return resolve_id_prefix(tracker_dir, token)
    except ValueError:
        return None


def build_tantivy_query(
    parsed: ParsedSearch,
    schema: Any,
    *,
    default_fields: list[str] | None = None,
    field_boosts: dict[str, float] | None = None,
) -> Any:
    """Build a tantivy.Query from a ParsedSearch."""
    import tantivy

    if default_fields is None:
        default_fields = ["title", "summary", "body", "tags"]
    if field_boosts is None:
        field_boosts = {"title": 5.0, "summary": 3.0, "tags": 2.0, "body": 1.0}

    SCHEMA_FIELD = {
        "type": "type",
        "status": "status",
        "owner": "owner",
        "tag": "tags",
        "fixes": "fixes",
        "part_of": "part_of",
        "depends_on": "depends_on",
        "blocks": "blocks",
        "related": "related",
        "verified_by": "verified_by",
        "is": None,
    }

    must_clauses: list[tuple[Any, float]] = []
    must_not_clauses: list[Any] = []

    def _term_anywhere(value: str) -> Any:
        subqs = [(tantivy.Occur.Should,
                  tantivy.Query.term_query(schema, f, value))
                 for f in default_fields]
        return tantivy.Query.boolean_query(subqs, minimum_number_should_match=1)

    for term in parsed.query_terms:
        if term.startswith("-"):
            must_not_clauses.append(_term_anywhere(term[1:]))
            continue
        must_clauses.append((_term_anywhere(term), 1.0))

    for group in parsed.or_groups:
        subqs = [(tantivy.Occur.Should, _term_anywhere(t)) for t in group]
        must_clauses.append(
            (tantivy.Query.boolean_query(subqs, minimum_number_should_match=1), 1.0))

    for phrase in parsed.quoted_phrases:
        subqs = []
        for f, boost in field_boosts.items():
            if f in default_fields:
                words = phrase.split()
                if words:
                    q = tantivy.Query.phrase_query(schema, f, words)
                    subqs.append((q, boost))
        if subqs:
            clause = tantivy.Query.boolean_query(
                [(tantivy.Occur.Should, q) for q, _ in subqs],
                minimum_number_should_match=1,
            )
            must_clauses.append((clause, 1.0))

    for ex in parsed.excludes:
        must_not_clauses.append(_term_anywhere(ex))

    for field_name, values in parsed.filters.items():
        if field_name.endswith("_bool"):
            continue
        if field_name == "is":
            if parsed.is_qualifier is None:
                continue
            statuses = sorted(IS_QUALIFIER_MAP[parsed.is_qualifier])
            status_subqs = [
                (tantivy.Occur.Should,
                 tantivy.Query.term_query(schema, "status", s))
                for s in statuses
            ]
            must_clauses.append(
                (tantivy.Query.boolean_query(status_subqs, minimum_number_should_match=1),
                 1.0))
            continue
        schema_field = SCHEMA_FIELD[field_name]
        if schema_field is None:
            continue
        bool_key = f"{field_name}_bool"
        bool_mode = "or"
        if bool_key in parsed.filters:
            bool_mode = parsed.filters[bool_key][0]
        subqs = [
            (tantivy.Occur.Should,
             tantivy.Query.term_query(schema, schema_field, v))
            for v in values
        ]
        if bool_mode == "or":
            must_clauses.append(
                (tantivy.Query.boolean_query(subqs, minimum_number_should_match=1), 1.0))
        else:
            and_subqs = [(tantivy.Occur.Must, q) for _, q in subqs]
            must_clauses.append((tantivy.Query.boolean_query(and_subqs), 1.0))

    for field_name, values in parsed.filter_excludes.items():
        if field_name == "is":
            continue
        schema_field = SCHEMA_FIELD.get(field_name)
        if schema_field is None:
            continue
        for v in values:
            must_not_clauses.append(
                tantivy.Query.term_query(schema, schema_field, v))

    if not must_clauses and not must_not_clauses:
        return tantivy.Query.all_query()

    flat_must: list[tuple[Any, Any]] = []
    flat_must_not: list[tuple[Any, Any]] = []

    for q, boost in must_clauses:
        if boost != 1.0:
            q = tantivy.Query.boost_query(q, boost)
        flat_must.append((tantivy.Occur.Must, q))

    for q in must_not_clauses:
        flat_must_not.append((tantivy.Occur.MustNot, q))

    return tantivy.Query.boolean_query(flat_must + flat_must_not)
