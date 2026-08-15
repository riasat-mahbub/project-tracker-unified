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

`tracker search QUERY` runs a tantivy-backed full-text search across all
entries. The query string supports tantivy's grammar:

```bash
tracker search auth                          # plain term
tracker search +auth -legacy                 # boolean AND/NOT
tracker search "race condition"              # phrase (exact adjacency)
tracker search owner:alice auth              # field-scoped
tracker search BUG-01J5Q                     # ID-prefix direct lookup
tracker search --type bug --status DONE      # CLI filters (legacy)
tracker search --limit 10 --sort date        # newest first
tracker search --all schema                  # include superseded entries
tracker search --format json schema          # NDJSON output
tracker search --format ids schema           # one ID per line
```

If tantivy isn't importable, `tracker search` falls back to the legacy BM25F
scorer and prints a loud warning to stderr on every invocation. Fix by
installing tantivy (or running `tracker init` to use the bundled wheel).
## OpenCode integration
`tracker init` deploys `.opencode/plugins/project-tracker.js` — an OpenCode plugin
that auto-loads every session:

- Rebuilds and validates the graph on session start
- Prompts with affected entries before you write to a file
- Auto-commits tracker changes on session idle

Pair with the [project-tracker-skill](https://github.com/riasat-mahbub/project-tracker-skill)
for agent instructions (type selection, full workflows).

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
