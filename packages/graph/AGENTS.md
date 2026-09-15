# AGENTS.md

## Project overview

Project-Tracker-Graph is a Python CLI and library that maintains a file-based project knowledge graph. Bugs, features, ADRs, and tasks live as Markdown files with YAML frontmatter. A `rebuild` step writes `graph.json` with computed backlinks in `nodes[...].reverse`.

This directory is the `graph` package inside the unified monorepo. Monorepo
decisions belong in the root `tracker/`; `.tracker/` here is retained as the
Python package's historical dogfood graph.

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

`tracker search QUERY_STRING` uses tantivy. The query string is one
unified grammar (single positional arg, parsed via shlex):

```text
TERM | "PHRASE" | field:value | field_bool:and|or |
  -field:value | is:open|closed|active | OR | NOT | AND
```

Implicit AND. ``OR`` and ``NOT`` are uppercase keywords (mixed case
is treated as free text). Lucene-style precedence: AND binds tighter
than OR. No parens, no nesting.

Inline filter tokens (11 categories): ``type``, ``status``, ``owner``,
``tag``, ``fixes``, ``part_of``, ``depends_on``, ``blocks``,
``related``, ``verified_by``, ``is``. ``type`` and ``status`` are
validated against the schema enum. Unknown field names emit a loud
error with a "did you mean X?" suggestion.

Multi-value filters are OR'd by default; use ``field_bool:and`` to
force AND. Example:
``type:bug type:feature type_bool:or`` matches bugs OR features.

Flags:

- ``--mode {plain,phrase,regex,fuzzy}`` — query mode (default: plain)
- ``--distance N`` — edit distance for ``--mode fuzzy`` (default: 1)
- ``--all`` — include superseded entries (default: chain heads only)
- ``--limit N`` — cap results (default: 25)
- ``--format {table,json,ids}`` — output format
- ``--sort {relevance,date}`` — date = newest UPDATED_AT first

Deprecated CLI flags (``--type``, ``--status``, ``--fixes``,
``--part-of``, ``--depends-on``, ``--blocks``, ``--related``,
``--verified-by``) have been REMOVED. Use the inline equivalents:
``type:bug``, ``status:done``, ``fixes:ID``, etc.

ID-prefix lookup: a single token matching ``^[A-Z]{2,5}-\w*[0-9]\w*$``
bypasses full-text search and resolves directly via
``resolve_id_prefix``.

## Similar

`tracker similar FILE` finds entries similar to a seed via tantivy's
MLT. FILE may be an ID prefix or a relative filename. Output format
matches `tracker search` (``--format {table,json,ids}``).

## Bundled wheels

`src/tracker/_bundled/tantivy-wheels/` ships musllinux wheels for cp310-cp314
(linux_x86_64, PEP 600). The bundled installer (`tracker.services.tantivy_installer`)
is triggered only by `tracker init` and refuses to touch system Python — venvs only.
Install lock has a 5-minute age timeout to prevent deadlock from crashed installs.

Version pinning: `pyproject.toml` pins `tantivy>=0.26,<0.27`; the bundled
MANIFEST.json must satisfy the same range (CI verifies).
