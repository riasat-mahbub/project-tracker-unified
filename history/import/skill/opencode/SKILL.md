---
name: project-tracker
description: File-based project knowledge graph. Before editing, search related bugs, features, ADRs. After changes, rebuild and validate.
runAs: inline
---

# Project Tracker

This skill manages a `tracker/` directory that acts as a **project knowledge
graph** — bugs, features, decisions (ADRs), tasks, and epics. Every entry is a
Markdown file with YAML frontmatter. A `tracker rebuild` step generates a JSON
adjacency graph (`graph.json`).

The tracker is **append-only** — status changes create new entry files linked
via `supersedes`. Old entries are never modified. This gives a full audit trail.

## Prerequisites

The `tracker` CLI must be available:

    tracker --help

If not, tell the user to install it from the
[projet-tracker-graph](https://github.com/riasat-mahbub/projet-tracker-graph) repo:

    pip install pyyaml python-ulid
    pip install -e /path/to/projet-tracker-graph

The data directory defaults to `tracker/`. Use `--tracker-dir <name>` or
`TRACKER_DIR=<name>` when the data directory has a different name
(e.g., this repo uses `.tracker/` to avoid clashing with the Python package).

## Workflow: Initial setup

Run this once per project to scaffold the tracker directory:

    tracker init

This creates the directory structure, `.gitignore` (ignores `graph.json`),
installs git hooks (`post-merge`, `post-checkout` to auto-rebuild), and
writes the entry template.

Then write tracker-loading instructions into AGENTS.md (the agent auto-injects
this into every session):

    cat >> AGENTS.md << 'TRACKER_EOF'

## Required skill: project-tracker

This project uses a file-based project knowledge graph in tracker/.
- Before editing: search for related entries (`tracker search <topic>`)
- After editing: update entries and rebuild (`tracker update <id> --status ... --note "..."`, `tracker rebuild && tracker validate`)
TRACKER_EOF

Then commit both:

    git add tracker/ AGENTS.md
    git commit -m "Initialize project tracker"

## Workflow: Before editing code

1. **Search for context** — `tracker search <topic>` (BM25F search: split
   query into terms, OR-match with bonus for matching more terms)
2. **Check which entries touch the file** — `tracker affects <file-path>`
   (looks up the file path in graph.json's files_index)
3. **Read matches** — read the entries returned by search and affects,
   especially their `RELATIONS`, `supersedes` chains, and `AFFECTS.files`
4. **Validate state** — `tracker validate` (checks schema, catches broken
   references and fork warnings)

## Workflow: After editing code

1. **Update tracker** — create a new entry superseding the old one:
   `tracker update <id-prefix> --status <new-status> --note "What changed"`
   Update `RELATIONS` and `AFFECTS.files` in the new entry
2. **Rebuild** — `tracker rebuild` (regenerates `graph.json`)
3. **Validate** — `tracker validate` (confirm consistency)
4. **Commit** — `git add tracker/ && git commit -m "tracker: update after edit"`

## Choosing the right entry type

Six entry types are available. Pick based on the nature of the change:

| Type    | Prefix | Folder      | When to use |
|---------|--------|-------------|-------------|
| `bug`   | BUG    | bugs/       | Unexpected behaviour, defect, regression, error. A fix is needed. |
| `feature` | FEAT  | features/   | New capability, enhancement, or improvement to existing functionality. |
| `adr`   | ADR    | decisions/  | Architecture or design decision that needs recording and future reference. |
| `task`   | TASK   | tasks/      | Standalone work item, smaller than a feature. Spikes, investigations, chores. |
| `epic`   | EPIC   | epics/      | Group of related features/tasks spanning multiple work items. |
| `doc`    | DOC    | docs/       | Documentation-only change with no code changes. READMEs, guides, comments. |

Quick decision tree:
- Is it broken or crashing? → `bug`
- Is it a new capability or improvement? → `feature`
- Is it a design choice to record? → `adr`
- Is it a small, self-contained piece of work? → `task`
- Is it a large initiative spanning multiple items? → `epic`
- Is it purely documentation? → `doc`

Edge cases:
- Bug report that includes a proposed fix → `bug` (the primary concern is the defect)
- Investigation or spike with unknown outcome → `task`
- Refactoring that changes behaviour → `feature`; purely internal restructuring → `task`
- CI, tooling, or config changes that don't add user-facing features → `task`

## Workflow: Creating a new entry

    tracker new bug "Login race condition" --priority High --effort M --description "Users report crash on concurrent login"
    tracker new feature "Bulk export" --effort L
    tracker new adr "Choose Postgres over MySQL" --status DONE --description "Decision rationale..."
    tracker new task "Audit dependencies" --tags security
    tracker new epic "Authentication rewrite"

After creation, edit the entry file to fill in:
- **RELATIONS** — link to existing entries (`depends_on: [FEAT-01J5Q...]`)
- **AFFECTS.files** — list source files the entry touches
- **Body sections** — Background (pre-filled from --description), Investigation, Decision, Implementation, Verification, Follow-up

## Workflow: Updating an entry

Entries are append-only. To change status or add notes:

    tracker update <id-prefix> --status IN_PROGRESS --note "Root cause: missing write lock"
    tracker update <id-prefix> --status DONE --note "Fixed with RWLock on auth handler"

Or use the dedicated subcommands:

    tracker close <id-prefix> --resolution "Fixed with write lock"
    tracker reopen <id-prefix> --reason "Regression in v2.1"

Each creates a NEW entry superseding the old one. Use `tracker history <id-prefix>`
to see the full chain.

## Workflow: Reading the project graph

After `tracker rebuild`, `tracker/graph.json` contains every entry as a directed
graph node with `relations`, computed `reverse` edges, and `chain_heads` (maps
root IDs to their current heads):

```json
{
  "nodes": {
    "BUG-01J5Q3M7X8B": { "name": "Login race", "type": "bug", "status": "PROPOSED",
      "relations": {}, "reverse": {"superseded_by": ["BUG-01J5Q4A2Z9F"]}, "affects": {} },
    "BUG-01J5Q4A2Z9F": { "name": "Login race", "type": "bug", "status": "DONE",
      "relations": {"supersedes": ["BUG-01J5Q3M7X8B"]}, "reverse": {}, "affects": {} }
  },
  "chain_heads": { "BUG-01J5Q3M7X8B": "BUG-01J5Q4A2Z9F" },
  "files_index": { "backend/api/auth.py": ["BUG-01J5Q3M7X8B"] }
}
```

## Workflow: Viewing entry history

    tracker history <id-prefix>

Shows the full chain from oldest to newest: ID, status, timestamp, and changes.

## Workflow: Migrating from v2 to v3

If the project has old SCHEMA 2 entries (sequential IDs like `BUG-001`):

1. Run `tracker stats` to survey current state
2. For each old entry:
   a. `tracker new <type> "<name>" --status <s> --priority <p> --description "<background text>"`
   b. Copy any body content (Investigation, Decision, etc.) into the new entry file
   c. Record the mapping: old_id → new_id
3. After all entries created, update `RELATIONS` in the new entries to use ULID IDs
   (replace old sequential IDs with new ULID IDs using the mapping)
4. `tracker close <old-id>` for each old entry
5. `tracker rebuild && tracker validate`
6. `git add tracker/ && git commit -m "tracker: migrate to SCHEMA 3"`

## Quick command reference

| Command | What it does | When to use |
|---------|-------------|-------------|
| `init` | Scaffold tracker/ + .gitignore + hooks | Once per project |
| `new <type> <name>` | Create entry with ULID ID | Adding a bug, feature, ADR, task, or epic |
| `update <id> --status <s> --note "..."` | Create new version of entry | Changing status, adding notes |
| `close <id> --resolution "..."` | Create DONE entry superseding | After fix ships |
| `reopen <id> --reason "..."` | Create IN_PROGRESS entry superseding | Regression or rework |
| `history <id>` | Show full chain (oldest → newest) | Understanding how an issue evolved |
| `validate` | Check schema + refs + chain integrity | Before/after any edit |
| `rebuild` | Regenerate graph.json | After any edit |
| `doctor` | Validate + auto-fix issues | When validate reports warnings |
| `search <query>` | BM25F search (multi-term OR-match) | Before editing, to find context |
| `affects <path>` | List entries that affect a file path | Before editing a file, to see what touches it |
| `stats` | Counts by type/status (chain heads only) | Quick project overview |
