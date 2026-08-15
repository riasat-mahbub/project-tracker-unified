---
SCHEMA: 4
ID: FEAT-01M01C3JT4FJXRG8KBY7D2R9VJ
TYPE: feature
STATUS: DONE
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

## Goal — DONE

`tracker search` is now the primary query tool, backed by tantivy.

## Phases — all complete

- **Phase 1** — bundled wheels + index builder + dirty marker + gitignore (DONE)
- **Phase 2** — TantivySearcher class + dispatcher + loud BM25F fallback warning (DONE)
- **Phase 3** — output control (`--all`, `--limit`, `--format`, `--sort`) + dirty
  integration + bundled installer (DONE)
- **Phase 4** — backward-compat CLI shims + docs (README, AGENTS.md) (DONE)
- **Phase 5** — CI workflow to rebuild bundled wheels + 10 live smoke tests (DONE)

## Outcome

- 141/141 tests pass + 1 skipped.
- Live tracker (80 entries) searchable with phrase, boolean, field-scope,
  and ID-prefix queries.
- Alpine/musl install verified end-to-end (3s with bundled wheel vs 95s
  source build).
- BM25F fallback fires loud warning on every search when active.
- Mutating commands set `.tantivy/.dirty`; small trackers auto-rebuild inline,
  large trackers warn and require manual `tracker rebuild`.
- CI workflow ready to rebuild bundled wheels quarterly or on demand.

## Constraints honored

- Tantivy is hard dep, not optional.
- PyPI serves ~95% of platforms (glibc/macOS/Windows); bundled wheels cover
  musllinux (Alpine).
- Single version across both paths (MANIFEST.json pin must satisfy
  pyproject pin; CI verifies).
- `tracker init` is the only place that mutates the environment.
- Bundled installer refuses system Python — venvs only.
- BM25F fallback is loud: every search in fallback mode prints to stderr.
- Backward-compat CLI flags (`--type`, `--status`, `--fixes`, etc.) kept
  as shims for one release (DEPRECATED in --help).

## Branch

`bm25f-legacy` preserves the old `BM25FSearcher` for diff/rollback.

## Next

- ADR documenting the engine choice (suggested).
- Consider tantivy-native date sort collector when the Python bindings
  expose one (current: Python-side sort).
