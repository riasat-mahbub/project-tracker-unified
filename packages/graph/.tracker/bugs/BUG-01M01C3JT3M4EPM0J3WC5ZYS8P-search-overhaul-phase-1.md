---
SCHEMA: 4
ID: BUG-01M01C3JT3M4EPM0J3WC5ZYS8P
TYPE: bug
STATUS: DONE
PRIORITY: High
NAME: Search overhaul — Phase 1 (bundled wheels + index builder)
SUMMARY: Add tantivy as a hard dependency, ship musllinux wheels in src/tracker/_bundled/, build the index builder with atomic-write + dirty marker.
OWNER: riasat
TAGS:
  - search
  - tantivy
  - bundling
  - alpine
RELATIONS:
  part_of:
    - FEAT-01M01C3JT4FJXRG8KBY7D2R9VJ
  blocks: []
CREATED_AT: 2026-08-14
UPDATED_AT: 2026-08-14
---

## What shipped

- `pyproject.toml`: tantivy promoted from optional to required dep (`tantivy>=0.26,<0.27`).
- New `src/tracker/_bundled/tantivy-wheels/`: pre-built wheels for cp310–cp314 (`linux_x86_64`, PEP 600).
  Empirically: the `linux_x86_64` tag is rejected by pip on Alpine because SOABI is `cpython-XYZ-x86_64-linux-musl`.
  Wheels built against musl libc install cleanly when `libgcc` is present (which is the Alpine default for any
  binary using glibc symbols). Install time: 3s vs 95s source build.
- MANIFEST.json + LICENSE in the bundled dir.
- New `src/tracker/services/index_builder.py`:
  - `build_index`, `rebuild`, `open_index`, `write_index_atomic`, `mark_dirty`, `clear_dirty`, `is_dirty`, `entry_count`, `index_exists`.
  - Tantivy schema with text fields (default tokenizer) and integer fast fields (`updated_at`, `created_at`).
  - BuiltIndex wrapper because tantivy 0.26.0 doesn't expose its on-disk path attribute; we track the temp dir ourselves.
- `tracker init`: `_TRACKER_GITIGNORE` template now includes `.tantivy/`.
- `tracker rebuild`: builds tantivy index after graph, clears dirty marker.
- 12 new tests pass (`tests/test_index_builder.py`, `tests/test_bundled_install.py`); full suite 108/108.

## Verification

- Live tracker rebuild: `Rebuilt graph.json (75 nodes) for 75 entries; indexed 75 entries in .tantivy/`.
- `pytest -q` → 108 passed.
- Bundled wheel install on `python:3.14-alpine` after `apk add libgcc` → tantivy imports, `tantivy.__version__` reports `0.26.0`.

## Architecture choices

- PyPI-first for glibc/macOS/Windows users (5MB from PyPI).
- Bundled wheels for musllinux (covers Alpine — main audience for coding agents in containers).
- Single version across both paths; MANIFEST.json version pin must satisfy `pyproject.toml` pin (CI verifies).
- Tantivy is a hard dep, not optional. BM25F fallback arrives in Phase 2.
