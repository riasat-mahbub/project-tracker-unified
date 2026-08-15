---
SCHEMA: 4
ID: FEAT-01M01C3JT4FJXRG8KBY7D2R9VJ
TYPE: feature
STATUS: IN_PROGRESS
PRIORITY: Critical
NAME: Search engine overhaul — tantivy replaces BM25F
SUMMARY: Replace hand-rolled BM25F scorer with tantivy-py 0.26. Add phrase search, BM25, field boosts, fuzzy match, persistent inverted index. Bundle musllinux wheels. Keep BM25F as loud-warning fallback.
OWNER: riasat
TAGS:
  - search
  - tantivy
  - bm25f
  - architecture
RELATIONS:
  part_of: []
  blocks: []
CREATED_AT: 2026-08-14
UPDATED_AT: 2026-08-14
---

## Goal

`tracker search` becomes the primary query tool. Replaces the per-call BM25F
re-read with a persistent tantivy index. Alpine/musl users get bundled wheels
out of the box.

## Phases

- **Phase 1** — bundled wheels + index builder + dirty marker + gitignore (DONE)
- **Phase 2** — TantivySearcher class + dispatcher + loud BM25F fallback warning
- **Phase 3** — output control (`--all`, `--limit`, `--format`, `--sort`) + dirty
  integration + bundled installer
- **Phase 4** — backward-compat CLI shims + docs (README, AGENTS.md)
- **Phase 5** — CI workflow to rebuild bundled wheels + live smoke tests

## Constraints

- Backward-compat CLI flags (`--type`, `--status`, `--fixes`, `--part-of`,
  `--depends-on`, `--blocks`, `--related`, `--verified-by`) stay as shims for one release.
- Tantivy is hard dep, not optional. PyPI for ~95% of platforms; bundled for musllinux.
- `tracker init` is the only place that mutates the environment (installs bundled wheel).
- Bundled installer refuses to touch system Python — venvs only.
- BM25F fallback is loud: every search in fallback mode prints to stderr.

## Phasing notes

- `bm25f-legacy` branch preserves the old `BM25FSearcher` for diff/rollback.
- All 96 existing tests must continue to pass after each phase.
