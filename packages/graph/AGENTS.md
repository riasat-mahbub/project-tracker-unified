# AGENTS.md

## Project overview

Project-Tracker-Graph is a Python CLI and library that maintains a file-based project knowledge graph. Bugs, features, ADRs, and tasks live as Markdown files with YAML frontmatter. A `rebuild` step writes `graph.json` with computed backlinks in `nodes[...].reverse`.

**This project dogfoods itself.** Design rationale, decisions, and features are tracked in `.tracker/`. Check `.tracker/decisions/` for ADRs before making design changes. New design changes require an ADR first (see ADR-009 through ADR-012 for the schema v4 baseline).

## Commands

```bash
pip install -e ".[dev]"              # editable dev install
python -m pytest                     # run all tests (65 tests, 9 files)
python -m pytest tests/test_search.py::test_single_term   # run a single test
```

There is **no lint, typecheck, or CI** configured. Tests are the only verification step.

## Vocabulary (schema v4)

- **Types** (4): `bug`, `feature`, `adr`, `task`. Dropped: `epic` (use `feature` + tag=epic + `part_of`), `doc` (use `task` + tag=doc). Run `tracker migrate` to convert legacy entries.
- **Statuses** (9): `PROPOSED, PLANNED, IN_PROGRESS, BLOCKED, DONE, WONTFIX, CANCELLED, ABANDONED, DUPLICATE`. Sub-state via tags (e.g. `in-review`), not statuses.
- **Relations**: prefer `part_of` for containers, `fixes`/`regresses` for code relations, `depends_on`/`blocks` for sequencing. Dropped: `epic`, `contains`, `parent`, `children` as separate names.

## Verbs

- `tracker create <type> <name>` — canonical create (replaces deprecated `tracker new`).
- `tracker update <id> --status ...` — universal transition (replaces `close`/`reopen`).
- `tracker close` / `tracker reopen` / `tracker new` — DEPRECATED; emit warnings to stderr but still work.
- `tracker migrate` — convert legacy epic/doc entries to v4 vocabulary (append-only).

## Auto-verify on DONE

When `--status DONE` is set, actor resolves in order: `--verified-by <name>`, `TRACKER_ACTOR` env, `git config user.name`. None resolved and no `--no-verify` → loud failure.

## Append-only architecture (critical)

**Never modify existing `.tracker/` entry files.** Every state change (status, fields, body) creates a new file with a fresh ULID and a `supersedes` relation pointing to the parent. Old entries remain immutable. The `tracker update` command handles this automatically.

When writing code that emits entry files, use `create_entry` from `tracker.commands.new` rather than writing files directly.

## Architecture

```
src/tracker/
  cli.py          # argparse CLI; dispatches to commands/ via lazy import
  __init__.py     # Tracker class (programmatic API)
  commands/       # one cmd_<name>(args) function per CLI subcommand (incl. create, migrate)
  services/       # Validator, GraphBuilder, DashboardBuilder, Searcher (BM25F with filter kwargs), Doctor
  parsers/        # YAML frontmatter parse/format/scan
  models/         # schema constants, ID generation (ULID-based), graph data model
```

- CLI uses lazy imports (`importlib.import_module`) for commands — avoid top-level imports at CLI layer
- `TRACKER_DIR` env var controls the data directory name (default `tracker`); CLI `--tracker-dir` flag overrides it
- `TRACKER_ACTOR` env var sets the actor for DONE transitions
- `graph.json` is a generated artifact, auto-added to `tracker/.gitignore` by `tracker init`
- `tracker init` installs post-merge and post-checkout git hooks that auto-run `tracker rebuild`
- Package source is under `src/` (setuptools src-layout)

## Schema and IDs

- Current SCHEMA is **4**; compatible reads for 1, 2, 3, 4
- IDs are ULID-based, non-sequential: `<PREFIX>-<26-char-ULID>` (e.g. `BUG-01KYN3VHW7AYR626TSHQ98793V`)
- Prefixes: BUG (bug), FEAT (feature), ADR (adr), TASK (task)
- Field constants and validation rules live in `tracker/models/schema.py`
