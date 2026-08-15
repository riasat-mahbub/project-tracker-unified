"""Tests for the unified query parser (TIER 2 PR 1, 2, 3, 7)."""
from __future__ import annotations

import pytest

from tracker.services.query_parser import (
    IS_QUALIFIER_MAP,
    ParsedSearch,
    QueryParseError,
    VALID_FIELDS,
    VALID_STATUSES,
    VALID_TYPES,
    build_tantivy_query,
    parse_search_args,
    parse_known_id_prefix,
    suggest_field,
)


# ---- parse_search_args: tokenization ----


def test_parse_plain_term():
    p = parse_search_args(["auth"])
    assert p.query_terms == ("auth",)
    assert p.quoted_phrases == ()
    assert p.excludes == ()
    assert p.filters == {}


def test_parse_multi_terms_implicit_and():
    p = parse_search_args(["auth", "oauth"])
    assert set(p.query_terms) == {"auth", "oauth"}


def test_parse_quoted_phrase():
    p = parse_search_args(['"race condition"'])
    assert p.quoted_phrases == ("race condition",)


def test_parse_mixed_term_and_phrase():
    p = parse_search_args(["auth", '"race condition"'])
    assert "auth" in p.query_terms
    assert "race condition" in p.quoted_phrases


def test_parse_empty_input():
    p = parse_search_args([])

    assert p.filters == {}
    assert p.is_filter_only()





# ---- parse_search_args: field filters ----


def test_parse_type_filter():
    p = parse_search_args(["type:bug"])
    assert p.filters["type"] == ("bug",)


def test_parse_type_filter_uppercase_normalized():
    p = parse_search_args(["type:BUG"])
    assert p.filters["type"] == ("bug",)


def test_parse_status_filter_uppercase_normalized():
    p = parse_search_args(["status:done"])
    assert p.filters["status"] == ("DONE",)


def test_parse_invalid_type_value():
    with pytest.raises(QueryParseError, match="invalid type"):
        parse_search_args(["type:foo"])


def test_parse_invalid_status_value():
    with pytest.raises(QueryParseError, match="invalid status"):
        parse_search_args(["status:foo"])


def test_parse_unknown_field_suggests_close_match():
    with pytest.raises(QueryParseError) as ei:
        parse_search_args(["tagg:auth"])
    assert ei.value.suggestion is not None
    assert "tag" in ei.value.suggestion


def test_parse_unknown_field_no_close_match_lists_valid():
    with pytest.raises(QueryParseError) as ei:
        parse_search_args(["xyzzy:auth"])
    # No close match but error includes the field list
    assert "xyzzy" in str(ei.value)


def test_parse_field_bool_or_requires_filter():
    with pytest.raises(QueryParseError, match="requires at least one"):
        parse_search_args(["type_bool:or"])


def test_parse_field_bool_or_with_filters_ok():
    p = parse_search_args(["type:bug", "type:feature", "type_bool:or"])
    assert "type_bool" in p.filters
    assert p.filters["type_bool"] == ("or",)
    assert p.filters["type"] == ("bug", "feature")


# ---- parse_search_args: boolean keywords ----


def test_parse_or_keyword_creates_group():

    p = parse_search_args(["auth", "OR", "oauth"])
    assert p.query_terms == ()
    assert p.or_groups == (("auth", "oauth"),)

def test_parse_not_keyword_moves_to_excludes():
    p = parse_search_args(["auth", "NOT", "legacy"])
    assert p.query_terms == ("auth",)



def test_parse_dash_prefix_excludes():
    p = parse_search_args(["-legacy"])
    assert p.excludes == ("legacy",)


def test_parse_dash_field_excludes():
    p = parse_search_args(["-type:bug"])
    assert p.filter_excludes["type"] == ("bug",)


# ---- parse_search_args: is: qualifier ----


def test_parse_is_open():
    p = parse_search_args(["is:open"])
    assert p.is_qualifier == "open"
    assert IS_QUALIFIER_MAP["open"] == {"PROPOSED", "PLANNED", "IN_PROGRESS", "BLOCKED"}


def test_parse_is_closed():
    p = parse_search_args(["is:closed"])
    assert p.is_qualifier == "closed"
    assert "DONE" in IS_QUALIFIER_MAP["closed"]


def test_parse_is_invalid_value():
    with pytest.raises(QueryParseError, match="invalid is:"):
        parse_search_args(["is:foo"])


def test_parse_is_open_contradicts_status_done():
    with pytest.raises(QueryParseError, match="contradicts"):
        parse_search_args(["is:open", "status:done"])


def test_parse_is_open_with_status_planned_ok():
    p = parse_search_args(["is:open", "status:planned"])
    assert p.is_qualifier == "open"
    assert p.filters["status"] == ("PLANNED",)


# ---- single-token ID candidate ----


def test_single_token_id_candidate_id_shaped():
    p = parse_search_args(["BUG-01J5Q3M7X8K3BXYZ1234ABCD"])
    assert p.single_token_id_candidate() == "BUG-01J5Q3M7X8K3BXYZ1234ABCD"


def test_single_token_id_candidate_lowercase_no_match():
    p = parse_search_args(["bug-001"])
    assert p.single_token_id_candidate() is None


def test_single_token_id_candidate_multi_token_no_match():
    p = parse_search_args(["BUG-001", "auth"])
    assert p.single_token_id_candidate() is None


# ---- suggest_field ----


def test_suggest_field_close_match():
    assert suggest_field("tagg", {"type", "status", "tag"}) == "tag"


def test_suggest_field_no_match():
    assert suggest_field("xyzzy", {"type", "status", "tag"}) is None


# ---- parse_known_id_prefix ----


def test_parse_known_id_prefix_not_id(tmp_path):
    assert parse_known_id_prefix("auth", tmp_path) is None


def test_parse_known_id_prefix_lowercase_no_match(tmp_path):
    assert parse_known_id_prefix("bug-001", tmp_path) is None


# ---- build_tantivy_query: structural sanity ----


def test_build_query_all_for_empty():
    import tantivy
    from tracker.services.index_builder import build_schema
    schema = build_schema()
    p = parse_search_args([])
    q = build_tantivy_query(p, schema)
    assert isinstance(q, tantivy.Query)


def test_build_query_single_term():
    import tantivy
    from tracker.services.index_builder import build_schema
    schema = build_schema()
    p = parse_search_args(["auth"])
    q = build_tantivy_query(p, schema)
    assert isinstance(q, tantivy.Query)


def test_build_query_filter_only_returns_query():
    import tantivy
    from tracker.services.index_builder import build_schema
    schema = build_schema()
    p = parse_search_args(["type:bug"])
    q = build_tantivy_query(p, schema)
    assert isinstance(q, tantivy.Query)


def test_build_query_with_phrase():
    import tantivy
    from tracker.services.index_builder import build_schema
    schema = build_schema()
    p = parse_search_args(['"race condition"', "type:bug"])
    q = build_tantivy_query(p, schema)
    assert isinstance(q, tantivy.Query)


# ---- VALID_FIELDS catalog ----


def test_valid_fields_includes_all_filter_categories():
    assert "type" in VALID_FIELDS
    assert "status" in VALID_FIELDS
    assert "owner" in VALID_FIELDS
    assert "tag" in VALID_FIELDS
    assert "fixes" in VALID_FIELDS
    assert "part_of" in VALID_FIELDS
    assert "depends_on" in VALID_FIELDS
    assert "blocks" in VALID_FIELDS
    assert "related" in VALID_FIELDS
    assert "verified_by" in VALID_FIELDS
    assert "is" in VALID_FIELDS


def test_valid_types_and_statuses_populated():
    assert "bug" in VALID_TYPES
    assert "feature" in VALID_TYPES
    assert "DONE" in VALID_STATUSES
    assert "IN_PROGRESS" in VALID_STATUSES
