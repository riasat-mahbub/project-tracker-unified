# AGENTS.md

## Project overview

Project-Tracker-Graph is a Python CLI and library that maintains a file-based project knowledge graph. Bugs, features, ADRs, and tasks live as Markdown files with YAML frontmatter. A `rebuild` step writes `graph.json` with computed backlinks in `nodes[...].reverse`.

**This project dogfoods itself.** Design rationale, decisions, and features are tracked in `.tracker/`. Check `.tracker/decisions/` for ADRs before making design changes. New design changes require an ADR first (schema v4 baseline: `ADR-01M013J6P92VC2NBZYZ1X99RM6-schema-v4-redesign-overview`, `ADR-01M013JR8HTSY30V7SR2MFYCQP-verb-consolidation`, `ADR-01M013K8WZ8W53DR777KG9K71E-actor-resolution`, `ADR-01M013KWP3EMPJ88QPJ6XRDT9D-type-and-relation-vocabulary`).

## Commands

```bash
pip install -e ".[dev]"              # editable dev install
python -m pytest                     # run all tests (147 passed, 2 skipped across 18 files)
python -m pytest tests/test_search.py::test_single_term   # run a single test
```

CI: `.github/workflows/bundle-tantivy.yml` rebuilds bundled wheels quarterly or on demand. No lint or typecheck configured; tests are the verification step.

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
  services/       # Validator, GraphBuilder, DashboardBuilder, Searcher (TantivySearcher + BM25FSearcher + make_searcher), IndexBuilder (tantivy), TantivyInstaller (bundled wheel), Doctor
  parsers/        # YAML frontmatter parse/format/scan
  models/         # schema constants, ID generation (ULID-based), graph data model; index_builder exports TEXT_FIELDS / INTEGER_FIELDS used by both index + searcher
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
- Field constants and validation rules live in `tracker/models/schema.py`

## Search syntax

`tracker search QUERY` uses tantivy. Query grammar (free text after the
command) supports:

- Boolean: `+auth -legacy` (must/must-not), `(a OR b) AND c`
- Phrase: `"race condition"` (exact adjacency)
- Field scoping: `owner:alice`, `tags:auth`, `status:done`, `type:bug`
- ID-prefix lookup: a single token matching `^[A-Z]{2,5}-\w*[0-9]\w*$`
  bypasses full-text search and resolves directly.

CLI flags:

- `--type bug` — filter by TYPE
- `--status DONE` — filter by STATUS
- `--fixes ID`, `--part-of ID`, `--depends-on ID`, `--blocks ID`, `--related ID`,
  `--verified-by NAME` — relation filters (DEPRECATED; prefer `+field:value`
  in the query string for new code)
- `--all` — include superseded entries (default: chain heads only)
- `--limit N` — cap results (default 25)
- `--format {table,json,ids}` — output format
- `--sort {relevance,date}` — date = newest UPDATED_AT first

Mutating commands (`create`, `update`, `close`, `reopen`, `migrate`) set
`.tantivy/.dirty` after write. `tracker search` checks the marker:

- < 500 entries AND tantivy available AND no `TRACKER_SKIP_AUTO_REBUILD`:
  inline auto-rebuild, no warning
- >= 500 entries OR tantivy unavailable OR `TRACKER_SKIP_AUTO_REBUILD=1`:
  loud warning, no rebuild

If tantivy isn't importable, every search prints a loud warning to stderr
directing the user to `tracker init` (which installs the bundled wheel on
Alpine/musllinux). Search still works (BM25F fallback) but lacks tantivy
features.

## Bundled wheels

`src/tracker/_bundled/tantivy-wheels/` ships musllinux wheels for cp310-cp314
(linux_x86_64, PEP 600). The bundled installer (`tracker.services.tantivy_installer`)
is triggered only by `tracker init` and refuses to touch system Python — venvs only.
Install lock has a 5-minute age timeout to prevent deadlock from crashed installs.

Version pinning: `pyproject.toml` pins `tantivy>=0.26,<0.27`; the bundled
MANIFEST.json must satisfy the same range (CI verifies).
