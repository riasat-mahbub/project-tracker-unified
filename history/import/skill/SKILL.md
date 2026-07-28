---
name: project-tracker
description: File-based project knowledge graph. Before editing, search related bugs, features, ADRs. After changes, rebuild and validate.
runAs: inline
---

# Project Tracker

This skill manages a `tracker/` directory that acts as a **project knowledge
graph** — bugs, features, decisions (ADRs), tasks, and epics.  Every entry is a
Markdown file with YAML frontmatter.  A `tracker rebuild` step generates
dashboards and a JSON adjacency graph (`graph.json`).

## Prerequisites

The `tracker` CLI must be available:

    tracker --help

If not, tell the user to install it from the
[projet-tracker-graph](https://github.com/riasat-mahbub/projet-tracker-graph) repo:

    pip install pyyaml
    pip install -e /path/to/projet-tracker-graph

The data directory defaults to `tracker/`.  Use `--tracker-dir <name>` or
`TRACKER_DIR=<name>` when the data directory has a different name
(e.g., this repo uses `.tracker/` to avoid clashing with the Python package).

## Workflow: Initial setup

Run this once per project to scaffold the tracker directory:

    tracker init

Then write tracker-loading instructions into AGENTS.md (Reasonix auto-injects
this into every session — ensures the agent always loads the skill):

    cat >> AGENTS.md << 'TRACKER_EOF'

## Required skill: project-tracker

This project uses a file-based project knowledge graph in tracker/.
- Before editing: search for related entries (`tracker search <topic>`)
- After editing: rebuild and validate (`tracker rebuild && tracker validate`)
TRACKER_EOF

Then commit both:

    git add tracker/ AGENTS.md
    git commit -m "Initialize project tracker"

## Workflow: Before editing code

1. **Search for context** — `tracker search <topic>` (BM25F search: split
   query into terms, OR-match with bonus for matching more terms — finds
   entries even when word order differs from the file text)
2. **Check which entries touch the file** — `tracker affects <file-path>`
   (looks up the file path in graph.json's files_index — answers "what
   tracker entries have touched this file?" before you modify it)
3. **Read matches** — read the entries returned by search and affects,
   especially their `RELATIONS` (dependencies), `reverse` (what depends on
   them), and `AFFECTS.files` (which source files they touch)
4. **Validate state** — `tracker validate` (checks schema, catches broken
   references before you start editing)

## Workflow: After editing code

1. **Update tracker** — update the relevant entry's `STATUS`, add
   `RELATIONS` linking to related entries, and list changed files under
   `AFFECTS.files`
2. **Rebuild** — `tracker rebuild` (regenerates all index pages,
   `README.md`, and `graph.json`)
3. **Validate** — `tracker validate` (confirm consistency)
4. **Commit** — `git add tracker/ && git commit -m "tracker: update after edit"`

## Workflow: Creating a new entry

    tracker new bug "Login race condition" --priority High --effort M
    tracker new feature "Bulk export" --effort L
    tracker new adr "Choose Postgres over MySQL" --status DONE
    tracker new task "Audit dependencies" --tags security
    tracker new epic "Authentication rewrite"

After creation, edit the entry file to fill in:

- **RELATIONS** — link to existing entries (`depends_on: [FEAT-018]`,
  `epic: [EPIC-001]`)
- **AFFECTS.files** — list source files the entry touches
- **Body sections** — Background, Investigation, Decision, Implementation,
  Verification, Follow-up

Then run `tracker rebuild && tracker validate && git add tracker/ && git commit -m "tracker: add new entry"`.

## Workflow: Reading the project graph

After `tracker rebuild`, the file `tracker/graph.json` contains every entry
as a dual-edged directed graph node — both forward relations (`relations`)
and incoming edges (`reverse`) are stored on each node.  A `files_index`
maps file paths to the entry IDs that affect them:

```json
{
  "nodes": {
    "BUG-001": {
      "name": "Login race",
      "type": "bug",
      "status": "IN_PROGRESS",
      "priority": "High",
      "relations": { "depends_on": ["FEAT-018"] },
      "reverse": { "depended_by": ["BUG-003"] },
      "affects": { "files": ["backend/api/auth.py"] }
    }
  },
  "files_index": {
    "backend/api/auth.py": ["BUG-001"]
  }
}
```

## Workflow: Closing an entry

    tracker close BUG-001 --resolution "Fixed with write lock"

Before closing, ensure the Verification section is complete and all relations
are valid. After closing, commit:

    git add tracker/ && git commit -m "tracker: close BUG-001"

## Quick command reference

| Command | What it does | When to use |
|---------|-------------|-------------|
| `init` | Scaffold tracker/ + folders | Once per project |
| `new <type> <name>` | Create entry with auto-ID | Adding a bug, feature, ADR, task, or epic |
| `close <id>` | Mark entry DONE | After fix or feature ships |
| `validate` | Check schema + refs | Before/after any edit |
| `rebuild` | Regenerate indexes + graph.json | After any edit |
| `migrate` | Upgrade old v1 entries to v2 | Once when adopting SCHEMA 2 |
| `doctor` | Validate + auto-fix issues | When validate reports warnings |
| `search <query>` | BM25F search (multi-term OR-match, field-weighted) | Before editing, to find context |
| `affects <path>` | List entries that affect a file path | Before editing a file, to see what touches it |
| `stats` | Counts by type/status | Quick project overview |
