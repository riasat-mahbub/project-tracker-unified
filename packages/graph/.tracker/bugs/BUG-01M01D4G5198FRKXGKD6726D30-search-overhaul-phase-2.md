---
SCHEMA: 4
ID: BUG-01M01D4G5198FRKXGKD6726D30
TYPE: bug
STATUS: DONE
PRIORITY: High
NAME: Search overhaul — Phase 2 (TantivySearcher + dispatcher)
SUMMARY: Add TantivySearcher class, make_searcher dispatcher, ID-prefix fast-path, chain-head filter, and loud BM25F fallback warning.
OWNER: riasat
TAGS:
  - search
  - tantivy
  - bm25f
  - fallback
RELATIONS:
  part_of:
    - FEAT-01M01C3JT4FJXRG8KBY7D2R9VJ
  blocks: []
CREATED_AT: 2026-08-14
UPDATED_AT: 2026-08-14
---

## What shipped

- `src/tracker/services/searcher.py` rewritten:
  - `BM25FSearcher` kept verbatim (logic + kwargs).
  - New `TantivySearcher` (~200 lines): lazy index load, ID-prefix fast path via
    `tracker.models.idgen.resolve_id_prefix`, CLI flag → `+field:value` translation,
    tantivy parse with field boosts, snippet generation via `SnippetGenerator.create`.
  - `make_searcher(tracker_dir)` dispatcher: tantivy preferred, BM25F on ImportError.
  - `Searcher` alias preserved as a function for backward compat.
- `src/tracker/commands/search.py`: uses dispatcher, prints loud BM25F-fallback
  warning to stderr on every search when fallback active.
- 17 new tests in `tests/test_search_tantivy.py` cover: dispatcher, multi-word
  match, no-results, ID-prefix (lookup / ignored-on-multi-word / ambiguous),
  chain-head filter (excludes superseded, --all includes, fork handling),
  limit truncation, type/status filters, sort date/relevance, format dispatch
  (table/json/ids), and loud fallback warning.
- Full suite: 125/125.

## API decisions

- Tantivy 0.26.0 doesn't expose a U64 sort collector in Python. `--sort date`
  fetches candidates (limited to SEARCH_LIMIT=1000), then sorts by `updated_at`
  desc with `created_at` fallback. Documented as known limitation.
- Tantivy `SnippetGenerator` requires the parsed `Query` object (so it knows
  what to highlight). Snippets are generated for the candidate set only.
- ID-prefix lookup propagates `ValueError` for ambiguous prefixes — surfaced
  to the user (not silently swallowed).
- `chain_heads_only` defaults to True to fix the "superseded entries duplicate
  results" audit finding.

## Live verification

- `tracker search "schema" --type bug` returns BUG entries only, with
  tantivy-generated `<b>` highlighted snippets.
