---
SCHEMA: 3
FORMAT: project-tracker
ID: ADR-01M013KWP3EMPJ88QPJ6XRDT9D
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
CREATED_AT: '2026-08-14T21:42:27.267209+00:00'
UPDATED_AT: '2026-08-14T21:42:27.267209+00:00'
---

# Type and relation vocabulary (drop epic and doc; canonical part_of)

## Background

## Background

Six type names today: `bug`, `feature`, `adr`, `task`, `epic`, `doc`. Two of them (`epic` and `doc`) overlap with existing primitives:

- `epic` is just a `feature` with container semantics (a feature with child tasks/bugs).
- `doc` is just a `task` that touches documentation files.

17 relation names today. Several duplicate intent:

- `epic` / `contains` / `parent` / `children` all encode container semantics. `part_of` already exists for this.

Goal: vocabulary small enough to hold in your head, semantically unambiguous.

## Decision

### Types (4 final)

```
bug      - defect in code or behavior
feature  - user-facing capability OR container (replaces epic)
adr      - architectural decision record
task     - unit of work (replaces doc)
```

Migration:
- `epic` -> `feature` with `tag=epic` (preserves intent via tag, type becomes 4-way).
- `doc` -> `task` with `tag=doc`.

Both transitions are append-only: original entry remains, new entry supersedes with migrated type and added tag.

### Relation vocabulary (~14)

Final list (after dropping `epic`, `contains`, `parent` from VALID_RELATION_TYPES):

```
fixes, regresses, implements, motivates, constrains, contradicts,
part_of, documents, discovered_while_investigating, verifies,
depends_on, blocks, duplicate_of, related
```

Plus the inverse pairs (handled by INVERSE_MAP, not separate names):

```
depended_by, blocked_by, fixed_by, implemented_by,
has_duplicate, superseded_by
```

Total distinct user-facing names: ~14 + ~6 inverses = ~20 strings in the graph builder's INVERSE_MAP, but only ~14 keys the user must type.

### Canonical container: `part_of`

`part_of` is symmetric: a child entry `part_of` its parent means the same as the parent `part_of` the child in reverse. INVERSE_MAP['part_of'] = 'part_of' (or document explicitly that the relation is its own inverse for graph traversal purposes).

Dropped:
- `epic` (now `part_of` from a feature to its parent feature)
- `contains` (alias for `part_of`, removed)
- `parent` / `children` (alias for `part_of`, removed)

### Migration of relations

Existing entries with `RELATIONS.epic: [EPIC-XXX]` get a new entry with `RELATIONS.part_of: [FEAT-XXX]` (where the original EPIC-XXX has been migrated to FEAT-XXX in the same migration pass).

## Consequences

### Breaking changes

- New entries MUST use one of 4 types.
- New entries MUST use one of ~14 relation names.
- Existing epic/doc entries migrated; old references continue to work via the audit trail.

### Compatibility

Validator tolerates unknown relation names (warning, not error) for forward compatibility. Dropped relation names (`epic`, `contains`, `parent`) become unknown on existing entries after migration; validator warns but does not error.

### Risks

- A long-running project with hundreds of epic entries gets a large one-time migration. Append-only design keeps this safe.
- Users who learned `epic` as a top-level concept lose vocabulary; the tag preserves intent.

## Implementation

Phase 3 of schema v4 rollout:

1. Update `VALID_TYPES` (drop epic, doc).
2. Update `TYPE_PREFIXES` (drop EPIC, DOC).
3. Update `TYPE_TO_FOLDER` and `FOLDER_TO_TYPES` (drop epics, docs folders).
4. Update `VALID_RELATION_TYPES` (drop epic, contains, parent).
5. Update `INVERSE_MAP` (drop entries; add `part_of` self-inverse if needed).
6. Validator prefix tuple update (line 128 in services/validator.py).
7. New `cmd_migrate` for type/relation conversion.
8. Update existing tests that use `create_entry(td, 'epic', ...)` or `create_entry(td, 'doc', ...)`.

## Verification

- All Phase 2 tests pass.
- `tests/test_migrate.py::test_migrate_converts_epic_to_feature` - create an epic entry, run `tracker migrate`, verify a feature entry supersedes with tag=epic.
- `tests/test_migrate.py::test_migrate_converts_doc_to_task` - same for doc.
- `tests/test_migrate.py::test_migrate_is_idempotent` - run twice, no duplicate successors.
- Manual smoke on project's own .tracker/: 0 epic entries, 0 doc entries after migration; all validator checks pass.

## Follow-up

- Consider warning on `part_of` cycles in graph traversal (currently permitted but suspect).
- Consider sub-types via tags only (no `TYPE` extension in the future).

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
