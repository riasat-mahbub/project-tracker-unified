---
SCHEMA: 4
ID: BUG-01M01DHYZTM1CP8779MT9D8EZB
TYPE: bug
STATUS: DONE
PRIORITY: Medium
NAME: Search overhaul — Phase 5 (CI workflow + live smoke tests)
SUMMARY: Add .github/workflows/bundle-tantivy.yml and run all 10 live smoke tests against the production .tracker/.
OWNER: riasat
TAGS:
  - search
  - ci
  - smoke
  - bundling
RELATIONS:
  part_of:
    - FEAT-01M01C3JT4FJXRG8KBY7D2R9VJ
  blocks: []
CREATED_AT: 2026-08-14
UPDATED_AT: 2026-08-14
---

## What shipped

### CI workflow (`.github/workflows/bundle-tantivy.yml`)
- Triggers: `workflow_dispatch` (manual) and quarterly cron.
- Matrix builds on `python:<ver>-alpine` for cp310–cp314.
- Per-job: `apk add cargo`, `pip wheel tantivy==0.26.0`, upload artifact.
- Aggregator: downloads wheels, verifies MANIFEST.json satisfies
  `pyproject.toml` pin (fails on drift), commits if changed.

### Live smoke tests (all 10 passed)

1. `tracker rebuild` → indexed 80 entries in `.tantivy/`.
2. `tracker search BUG-01KYN3VHW7AY` → ID-prefix direct lookup,
   single entry, snippet present.
3. `tracker search "+auth -legacy"` → boolean AND/NOT works
   (tantivy grammar).
4. `tracker search '"race condition"'` → phrase match; BUG and ADR
   entries containing the exact phrase surface.
5. `tracker search --all schema` → includes superseded entries.
6. `tracker search --format json` → NDJSON output with
   `id`/`type`/`status`/`score`/`snippet`/`path`/`name`.
7. `tracker search --sort date` → newest UPDATED_AT first.
8. `tracker create ...` then `tracker search ...` → inline rebuild,
   new entry immediately searchable.
9. BM25F fallback (simulated by hiding tantivy) → loud warning to
   stderr on every search, results still returned.
10. Alpine bundled-wheel install: `docker run python:3.14-alpine`,
    install bundled `tantivy-0.26.0-cp314-cp314-linux_x86_64.whl`
    after `apk add libgcc`, `import tantivy` works in 3 seconds.

### Notes

- Alpine wheels work with `apk add libgcc` (4MB) since tantivy's
  compiled `.so` links against `libgcc_s.so.1`. This is the standard
  Alpine binary dependency and present in any container with C
  libraries installed.
- Time savings vs source build: bundled = 3s; source = 95s + 600MB
  Rust toolchain disk.
- Created/cleaned a smoke-test entry to verify create+search flow;
  removed before commit.

## Search engine overhaul: complete

All 5 phases delivered. Tantivy is the primary search engine; BM25F
fallback is loud and documented. Alpine/musl users get a working
install out of the box. Backward-compat CLI flags deprecated but
still working for one release. CI workflow ready to rebuild bundled
wheels quarterly or on demand.

Total: 141 tests passing + 1 skipped; ~25MB of bundled wheels;
1 new CI workflow.
