# project-tracker-graph

A Python tool and library for maintaining a file-based project knowledge graph.
Every bug, feature, decision (ADR), and task lives as a Markdown file
with YAML frontmatter.  A `rebuild` step writes a JSON adjacency graph
(`graph.json`) with computed backlinks in `nodes[...].reverse`, so coding agents
can walk the project structure without parsing every file.

## Quickstart

```bash
# Use a venv — bundled wheel install refuses to mutate system Python.
python -m venv .venv
source .venv/bin/activate

pip install project-tracker-graph

# Scaffold a tracker/ in the current project (also deploys OpenCode plugin)
tracker init
```

### Alpine / musllinux

Pre-built wheels are bundled in `src/tracker/_bundled/tantivy-wheels/` for
cp310–cp314 on `linux_x86_64` (musl libc). If `pip install project-tracker-graph`
can't fetch a tantivy wheel for your platform (e.g. fresh Alpine container),
`tracker init` will install the bundled wheel automatically. No Rust toolchain
required.

If the bundled install can't find a wheel for your Python version or platform,
## Usage

```bash
# Scaffold a tracker/ in the current project (also deploys OpenCode plugin)
tracker init

# Create entries (canonical verb)
tracker create bug "Login race condition" --priority High
tracker create feature "Bulk export" --effort L
tracker create adr "Choose Postgres over MySQL" --status DONE
tracker create task "Audit dependencies" --tags security

# Update entries (transitions, append-only)
tracker update BUG-001 --status IN_PROGRESS --note "investigating"
tracker update BUG-001 --status DONE --resolution "Fixed with write lock" --verified-by alice

# Validate everything
tracker validate

# Migrate legacy entries (epic->feature, doc->task; relations part_of)
tracker migrate

## Search

`tracker search QUERY_STRING` runs a tantivy-backed full-text search
with a single unified grammar:

```bash
tracker search auth                                 # plain BM25 term
tracker search '"race condition"' --phrase          # exact phrase
tracker search '"schema.*"' --regex                 # regex on body tokens
tracker search "authetication" --fuzzy --distance 2 # edit distance 2
tracker search "auth OR oauth"                      # explicit OR
tracker search "auth NOT legacy"                    # explicit NOT (negation)
tracker search "BUG-01J5Q"                          # ID-prefix direct lookup

# Inline filter tokens
tracker search "auth type:bug"                      # single type filter
tracker search "auth type:bug type:feature type_bool:or"  # OR'd filters
tracker search "is:open"                            # semantic status bucket
tracker search "owner:alice type:bug NOT status:done"      # combined

# Output control
tracker search "schema" --all --limit 10            # include superseded
tracker search "schema" --format json               # NDJSON output
tracker search "schema" --format ids                # one ID per line
tracker search "schema" --sort date                 # newest first
```

Inline filters (11 categories): `type`, `status`, `owner`, `tag`,
`fixes`, `part_of`, `depends_on`, `blocks`, `related`, `verified_by`,
`is`. Use `is:open|closed|active` for semantic status buckets.
`type:VALUE` and `status:VALUE` are validated against the schema's
enum. Boolean dispatchers `type_bool:and|or` etc. override the
default per-category join.

Unknown filter names emit a loud error with a "did you mean X?"
suggestion: `tracker search "tagg:auth"` ->
`error: 'tagg' is not a recognized filter; did you mean tag:auth?`.

## Similar

`tracker similar FILE` finds entries similar to a seed via tantivy's
MLT (more-like-this). FILE may be an entry ID prefix
(`BUG-01KYN3VHW7AYR626TSHQ98793V`) or a relative path
(`bugs/BUG-001-foo.md`).

```bash
tracker similar BUG-01M01DFJ8AGRVH3DE2NM1TY5KZ --limit 5
tracker similar bugs/BUG-001-foo.md --format ids
```


## OpenCode integration
`tracker init` deploys `.opencode/plugins/project-tracker.js` — an OpenCode plugin
that auto-loads every session:

- Rebuilds and validates the graph on session start
- Prompts with affected entries before you write to a file
- Auto-commits tracker changes on session idle

The agent skill and OpenCode plugin live in the monorepo at
`packages/opencode/`. The Pi integration lives in `packages/pi/` and uses the
same `SKILL.md`.

## API

```python
from tracker import Tracker

t = Tracker(".")                # or a path to the project root
t.validate()
t.rebuild()
t.search("auth")
stats = t.stats()
```

## Directory layout

```
tracker/
├── _template.md            # entry template
├── graph.json              # generated adjacency list
├── bugs/                   # BUG-001-*.md
├── features/               # FEAT-023-*.md
├── decisions/              # ADR-004-*.md
├── tasks/                  # TASK-017-*.md
```

## Schema
Every entry uses YAML frontmatter with a Markdown body (SCHEMA 4):

```yaml
---
SCHEMA: 4
FORMAT: project-tracker
ID: BUG-001
TYPE: bug
STATUS: IN_PROGRESS
PRIORITY: High
SEVERITY: Critical
EFFORT: M
OWNER: Agent
CONFIDENCE: High
TAGS:
  - auth
  - race-condition
RELATIONS:
  depends_on:
    - FEAT-018
  blocks:
    - TASK-003
  part_of:
    - FEAT-001
AFFECTS:
  modules:
    - authentication
  files:
    - backend/api/auth.py
LINKS:
  commits:
    - abc123f
CREATED_BY: Human
UPDATED_BY: Agent
VERIFIED_BY: alice
---
## Follow-up
```
