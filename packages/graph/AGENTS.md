# AGENTS.md

## Project overview

Project-Tracker-Graph is a Python CLI and library that maintains a file-based project knowledge graph. Bugs, features, ADRs, tasks, epics, and docs live as Markdown files with YAML frontmatter. A `rebuild` step writes `graph.json` with computed backlinks in `nodes[...].reverse`.

**This project dogfoods itself.** Design rationale, decisions, and features are tracked in `.tracker/`. Check `.tracker/decisions/` for ADRs before making design changes.

## Commands

```bash
pip install -e ".[dev]"              # editable dev install
python -m pytest                     # run all tests (33 tests, 5 files)
python -m pytest tests/test_search.py::test_single_term   # run a single test
```

There is **no lint, typecheck, or CI** configured. Tests are the only verification step.

## Append-only architecture (critical)

**Never modify existing `.tracker/` entry files.** Every state change (status, fields, body) creates a new file with a fresh ULID and a `supersedes` relation pointing to the parent. Old entries remain immutable. The `tracker update`, `tracker close`, and `tracker reopen` commands handle this automatically.

When writing code that emits entry files, use `create_entry` from `tracker.commands.new` rather than writing files directly.

## Architecture

```
src/tracker/
  cli.py          # argparse CLI; dispatches to commands/ via lazy import
  __init__.py     # Tracker class (programmatic API)
  commands/       # one cmd_<name>(args) function per CLI subcommand
  services/       # Validator, GraphBuilder, DashboardBuilder, Searcher (BM25F), Doctor
  parsers/        # YAML frontmatter parse/format/scan
  models/         # schema constants, ID generation (ULID-based), graph data model
```

- CLI uses lazy imports (`importlib.import_module`) for commands — avoid top-level imports at CLI layer
- `TRACKER_DIR` env var controls the data directory name (default `tracker`); CLI `--tracker-dir` flag overrides it
- `graph.json` is a generated artifact, auto-added to `tracker/.gitignore` by `tracker init`
- `tracker init` installs post-merge and post-checkout git hooks that auto-run `tracker rebuild`
- Package source is under `src/` (setuptools src-layout)

## Schema and IDs

- Current SCHEMA is **3**; compatible reads for 1, 2, 3
- IDs are ULID-based, non-sequential: `<PREFIX>-<26-char-ULID>` (e.g. `BUG-01KYN3VHW7AYR626TSHQ98793V`)
- Field constants and validation rules live in `tracker/models/schema.py`
