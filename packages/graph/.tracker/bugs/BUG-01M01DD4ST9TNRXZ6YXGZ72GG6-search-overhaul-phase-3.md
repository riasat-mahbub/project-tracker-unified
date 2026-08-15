---
SCHEMA: 4
ID: BUG-01M01DD4ST9TNRXZ6YXGZ72GG6
TYPE: bug
STATUS: DONE
PRIORITY: High
NAME: Search overhaul — Phase 3 (output control + dirty integration + bundled installer)
SUMMARY: Add --all/--limit/--format/--sort flags, inline auto-rebuild on dirty, and the lazy bundled-wheel installer wired into tracker init.
OWNER: riasat
TAGS:
  - search
  - tantivy
  - bundling
  - dirty
RELATIONS:
  part_of:
    - FEAT-01M01C3JT4FJXRG8KBY7D2R9VJ
  blocks: []
CREATED_AT: 2026-08-14
UPDATED_AT: 2026-08-14
---

## What shipped

### CLI flags (cli.py)
- `--all` (dest: `all_flag`) — disables chain-head filter.
- `--limit INT` (default 25) — caps results.
- `--format {table,json,ids}` (default table).
- `--sort {relevance,date}` (default relevance; date uses Python-side sort over `updated_at` desc).

### cmd_search (commands/search.py)
- Calls `make_searcher(root)`; prints loud BM25F-fallback warning to stderr if applicable.
- Checks `.tantivy/.dirty` marker:
  - tantivy available AND entries < 500 AND no `TRACKER_SKIP_AUTO_REBUILD`: inline `rebuild_index()`, clears dirty.
  - tantivy available AND entries >= 500: prints loud warning, no rebuild.
  - tantivy available AND `TRACKER_SKIP_AUTO_REBUILD=1`: prints loud warning.
  - tantivy unavailable: prints warning directing user to `tracker rebuild`.

### Mutating commands
- `cmd_create`, `cmd_update`, `cmd_close`, `cmd_reopen`, `cmd_migrate` (non-dry-run) call `mark_dirty(root)` after successful write.

### Bundled installer (services/tantivy_installer.py)
- `ensure_tantivy(verbose=True)`:
  1. `import tantivy` → success: return True (no-op).
  2. Not in venv: print loud error directing user to set up a venv; return False.
  3. Find matching bundled wheel by Python tag (`cp310`, `cp311`, ...).
  4. Acquire `BUNDLED_DIR/.install.lock` with age timeout (5 minutes); stale lock taken over.
  5. `pip install <wheel> --no-deps --no-index --quiet`.
  6. Re-check `import tantivy`.
- Triggered from `tracker init` after `cmd_rebuild`.

### Tests
- 11 new tests in `test_bundled_install.py` (Phase 3 additions: idempotent, venv detection, lock age timeout, concurrent serialization, manifest version).
- 5 new tests in `test_search_tantivy.py` (Phase 3 additions: dirty inline rebuild for small trackers, loud warning for large trackers, `TRACKER_SKIP_AUTO_REBUILD`, `create` marks dirty, `init` calls `ensure_tantivy`).
- Full suite: 136/136 + 1 skipped.

## Live verification

- `tracker search "schema" --limit 3 --format json` → 3 JSON lines, each with `id`/`type`/`status`.
- `tracker search "schema" --format ids --limit 2` → 2 ID-only lines.
- `tracker search "schema" --sort date --limit 3` → newest first.

## Notes

- `--all` arg uses `dest="all_flag"` because `all` is a Python builtin. cmd_search reads `getattr(args, "all_flag", False)`.
- Tantivy 0.26.0 doesn't expose a U64 sort collector in Python; date sort uses Python-side ordering over `updated_at`/`created_at`. Acceptable for the candidate set already capped at `SEARCH_LIMIT=1000`.
- Install lock uses `fcntl`-free polling: re-checks lock file age each iteration. No external dependencies.
