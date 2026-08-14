---
SCHEMA: 3
FORMAT: project-tracker
ID: ADR-01M013J6P92VC2NBZYZ1X99RM6
TYPE: adr
STATUS: PROPOSED
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS: null
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T21:41:31.977386+00:00'
UPDATED_AT: '2026-08-14T21:41:31.977386+00:00'
---

# Schema v4 redesign overview

## Background

## Background

Audit of project-tracker-graph surfaced vocabulary inflation and verb surface drift:

- Type vocabulary: six types (bug, feature, adr, task, epic, doc) overlap. `epic` is just a feature with container semantics; `doc` is a task with file-write semantics.
- Status vocabulary: TESTING is redundant with IN_PROGRESS->DONE under verify; ARCHIVED hides work instead of retiring it via WONTFIX/CANCELLED/ABANDONED.
- Relation vocabulary: 17 names with inverse pairs (epic/contains, parent/children) duplicate part_of, confuse graph traversal.
- Verb surface: `close` and `reopen` are special-cased wrappers that bypass the universal `update` entry point. `new` should be `create` for consistency with verbs.

Goals:
1. Hold the entire vocabulary in your head: 4 types, 9 statuses, ~14 relations.
2. One entry point (`update --flags`) for every transition.
3. Honest audit trail: verified work records who verified it; unverified work is explicit.

## Decision

### Types (4)

```
bug      - defect in code or behavior
feature  - user-facing capability or container (replaces epic)
adr      - architectural decision record
task     - unit of work (replaces doc)
```

Dropped: `epic` (use `feature` + `part_of`), `doc` (use `task` + `--tag doc`).

### Statuses (9)

```
PROPOSED, PLANNED, IN_PROGRESS, BLOCKED, DONE, WONTFIX, CANCELLED, ABANDONED, DUPLICATE
```

Dropped: `TESTING` (folded into verify step), `ARCHIVED` (killed; cutoff queries replace it).

Sub-state (e.g. `in-review`) lives on tags, not statuses.

### Relations (~14)

```
fixes, regresses, implements, motivates, constrains, contradicts,
part_of, documents, discovered_while_investigating, verifies,
depends_on, blocks, duplicate_of, related
```

Plus existing inverse pairs (`depended_by`, `blocked_by`, etc.) handled by INVERSE_MAP.

Canonical container relation: `part_of` (symmetric inverse). Drop `epic`, `contains`, `parent`, `children` as separate names.

### Verb consolidation

```bash
# Old:
tracker new <type> <name> ...              # special-cased
tracker close <id> --resolution "..."     # bypasses update
tracker reopen <id> --reason "..."        # bypasses update

# New (primary):
tracker create <type> <name> ...           # renamed from new
tracker update <id> --status DONE --resolution "..."
tracker update <id> --status IN_PROGRESS --note "..."  # reopen
```

Old commands (`new`, `close`, `reopen`) emit deprecation warnings; `create` is the canonical name. No silent fallback: warnings go to stderr.

### Auto-verify on DONE

When `--status DONE` is set, resolve the actor in this order:

1. `--verified-by <name>` flag (explicit override)
2. `TRACKER_ACTOR` environment variable
3. `git config user.name` in the tracker parent directory

If none resolves AND no `--no-verify` flag is passed, fail loudly with an explicit error. Audit trail records the verified actor (or `null` if `--no-verify`).

### State machine

Reopening a `DUPLICATE` entry warns about its `duplicate_of` relation. New flag `--sever-relation <type>:<target>` removes flagged relations on the new entry. Shortcut `--sever-stale` removes all flagged relations (today: `duplicate_of` on DUPLICATE reopens).

## Consequences

### Breaking changes

- New entries MUST use one of 4 types; old epic/doc entries are migrated in Phase 3.
- New entries MUST use one of 9 statuses; old TESTING/ARCHIVED entries are migrated to closest valid status.
- Verb `create` is canonical; `new` deprecated.
- DONE transitions require an actor resolution path.

### Migration

Append-only migration creates new entries that supersede originals. Originals remain in .tracker/. Validator warns about superseded originals.

### Compatibility

SCHEMA_CURRENT bumps to 4. SCHEMA 1-3 still readable (no migration needed for read). New entries get SCHEMA 4 in frontmatter.

## Implementation

5 phases, each with its own ADR + commits + rollback criteria:

- Phase 0 (this ADR + ADR-010/011/012): docs only, no code.
- Phase 1: Status vocabulary expansion (WONTFIX, ABANDONED; drop TESTING).
- Phase 2: Verb consolidation + auto-verify + DUPLICATE reopen warning.
- Phase 3: Type pruning + cmd_migrate.
- Phase 4: SCHEMA bump to 4 + search filter flags.

## Verification

Per-phase criteria in commit messages. Final acceptance:

- 56+ tests pass
- Full workflow smoke on project's own .tracker/
- Manual `tracker migrate` on existing tracker: 0 epic entries, 0 doc entries, all migrated to feature/task with appropriate tags

## Follow-up

- Search algorithm update (relation-hit boosting, type-aware ranking).
- Chain head resolution overhaul (`services/chain.py`).
- `history --tree` for fork visualization.
- Fork visibility in stats/dashboard.
- `affects` CLI/API deduplication.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
