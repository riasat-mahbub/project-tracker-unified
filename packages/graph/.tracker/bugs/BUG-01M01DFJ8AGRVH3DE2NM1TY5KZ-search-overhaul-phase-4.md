---
SCHEMA: 4
ID: BUG-01M01DFJ8AGRVH3DE2NM1TY5KZ
TYPE: bug
STATUS: DONE
PRIORITY: Medium
NAME: Search overhaul — Phase 4 (backward-compat CLI shims + docs)
SUMMARY: Mark old search flags as DEPRECATED in argparse help; document tantivy query syntax in README and AGENTS.md.
OWNER: riasat
TAGS:
  - search
  - docs
  - backcompat
RELATIONS:
  part_of:
    - FEAT-01M01C3JT4FJXRG8KBY7D2R9VJ
  blocks: []
CREATED_AT: 2026-08-14
UPDATED_AT: 2026-08-14
---

## What shipped

### CLI help text (cli.py)
All old search flags (`--type`, `--status`, `--fixes`, `--part-of`,
`--depends-on`, `--blocks`, `--related`, `--verified-by`) now show
`DEPRECATED: prefer <tantivy-syntax>` in their `--help` text. Behavior is
unchanged — they still translate to tantivy query syntax via the kwargs
pipeline in `TantivySearcher.search()`.

### README.md
- Quickstart rewritten to recommend a venv up front (bundled installer
  refuses system Python).
- New "Alpine / musllinux" section: explains bundled-wheel install,
  when it kicks in, and how to recover.
- New "Search" section: tantivy grammar cheatsheet with examples
  (boolean, phrase, field scoping, ID-prefix, CLI flags, output flags).

### AGENTS.md
- New "Search syntax" section: query grammar reference, CLI flag map,
  dirty-marker behavior, fallback warning contract.
- New "Bundled wheels" section: location, platforms, install rules,
  version pinning, lock age timeout.

### Tests
- New `tests/test_cli_backcompat.py` (5 tests):
  - `--type bug` still filters to bug type
  - `--status DONE` still filters by status
  - `--verified-by alice` still filters by actor
  - `--fixes ID` still filters by fixes relation
  - `tracker search --help` exits 0 (argparse check)
- Full suite: 141/141 + 1 skipped.

## Migration guide for users

Old style:
```bash
tracker search --type bug --status DONE --fixes FEAT-001 auth
```

New style (preferred):
```bash
tracker search +type:bug +status:done +fixes:FEAT-001 auth
```

Old style still works for one release. Will be removed in next major.
