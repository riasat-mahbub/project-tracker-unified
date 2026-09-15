---
name: project-tracker
description: File-based project knowledge graph. Before editing, search related bugs, features, ADRs. After changes, rebuild and validate.
runAs: inline
---

# Project Tracker

This skill manages a `tracker/` directory as a file-based project knowledge
graph. Bugs, features, architecture decisions, and tasks are Markdown files
with YAML frontmatter. `tracker rebuild` generates `graph.json` with computed
backlinks.

The tracker is append-only: status changes create new entries linked through
`supersedes`; existing entries are never edited in place.

## Current schema and prerequisites

The unified repository uses the schema-4 `tracker` CLI. It supports four
canonical entry types:

- `bug` — unexpected behavior or a defect;
- `feature` — a capability, improvement, or larger initiative;
- `adr` — an architecture or design decision;
- `task` — a focused investigation, chore, or standalone work item.

Historical `epic` and `doc` entries remain readable but should be represented
as a `feature` or `task` with tags in new work.

For development from this monorepo:

    pip install -e "packages/graph[dev]"

For consumers using the published CLI:

    pip install project-tracker-graph

Verify the CLI before using the skill:

    tracker --help

The active monorepo graph is `tracker/`. `packages/graph/.tracker/` and the
directories under `history/` are imported provenance or package-local history;
do not add new monorepo decisions there.

## Initial setup

Run this once in a project that does not already have a tracker:

    tracker init

This scaffolds the tracker directory, installs post-merge and post-checkout
hooks, and deploys the OpenCode plugin. Add the following to that project's
`AGENTS.md`:

    ## Required skill: project-tracker

    This project uses a file-based project knowledge graph in tracker/.
    - Before editing: search for related entries (`tracker search <topic>`)
    - After editing: update entries and rebuild (`tracker update <id> --status ... --note "..."`, `tracker rebuild && tracker validate`)

## Before editing code

1. Search for context:

       tracker search "<topic>"

2. Check which entries affect the target file:

       tracker affects <file-path>

3. Read matching entries and their `RELATIONS`, supersedes chains, and
   `AFFECTS.files` fields.

4. Validate the graph before relying on it:

       tracker validate

## After editing code

1. Create or update the relevant append-only entry. For a new item:

       tracker create task "Describe the work" --description "Background"

   For a state transition:

       tracker update <id-prefix> --status IN_PROGRESS --note "What changed"

2. Rebuild and validate:

       tracker rebuild && tracker validate

3. Commit the entry and generated tracker changes with the code change.

Never modify an existing entry file directly. `tracker update` creates a new
entry that supersedes the previous one.

## Creating entries

Examples:

    tracker create bug "Login race condition" --priority High --effort M
    tracker create feature "Bulk export" --effort L
    tracker create adr "Choose Postgres over MySQL" --status DONE --no-verify
    tracker create task "Audit dependencies" --tags security

Fill in `RELATIONS`, `AFFECTS.files`, and the body sections when the entry
needs links to other work or specific source files. Use `part_of` and a tag
for an initiative that would previously have been called an epic.

## Updating entries

All updates are append-only:

    tracker update <id-prefix> --status IN_PROGRESS --note "Investigating"
    tracker update <id-prefix> --status DONE --resolution "Fixed" --verified-by alice
    tracker update <id-prefix> --status IN_PROGRESS --note "Regression found"

DONE and other terminal transitions require a verifier. Use
`--verified-by <name>`, set `TRACKER_ACTOR`, or explicitly pass `--no-verify`
when appropriate.

The older `tracker new`, `tracker close`, and `tracker reopen` commands remain
compatibility aliases but are deprecated. Prefer `create` and `update`.

Use `tracker history <id-prefix>` to walk the complete supersedes chain.

## Reading the graph

Useful read-only commands include:

    tracker search "auth type:bug"
    tracker search "is:open"
    tracker search "auth OR oauth" --format ids
    tracker similar <entry-id-or-file>
    tracker affects <path>
    tracker stats

Search supports phrases, regex, fuzzy matching, inline field filters, and
semantic status buckets. Run `tracker search --help` for the current grammar.

## Migrating historical entries

For a legacy tracker containing schema-1/2/3 entries:

1. Run `tracker stats` to survey it.
2. Run `tracker migrate` to create schema-4 successors.
3. Review relations and the resulting chain heads.
4. Run `tracker rebuild && tracker validate`.

Keep the original entries as immutable history. Do not manually rewrite old
files or merge unrelated tracker directories without checking IDs, schemas,
relations, and affected-file paths.

## Lifecycle automation

The OpenCode plugin rebuilds and validates on session start, injects
`tracker affects` context before file writes, and auto-commits tracker-only
changes on session idle. The Pi integration uses the same skill and CLI.
