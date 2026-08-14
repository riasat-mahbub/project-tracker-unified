---
SCHEMA: 3
FORMAT: project-tracker
ID: ADR-01M013JR8HTSY30V7SR2MFYCQP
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
CREATED_AT: '2026-08-14T21:41:49.969478+00:00'
UPDATED_AT: '2026-08-14T21:41:49.969478+00:00'
---

# Verb consolidation (close/reopen/new fold into update --flags)

## Background

## Background

The project currently exposes `tracker new`, `tracker close`, and `tracker reopen` as separate CLI verbs. `update` exists alongside them but is underused.

Problems:
- Three verbs for what is conceptually one operation (append a new entry that supersedes an existing one with a different status).
- `close` and `reopen` embed assumptions about DONE and IN_PROGRESS that bypass the `update` machinery.
- New users must learn three verbs to do what `update --status X` covers.
- Audit trails: `close` and `reopen` create entries that are structurally identical to `update` outputs but use a different code path, hiding bugs from shared logic (e.g. empty-body guard, relation defaults).

## Decision

Adopt `tracker update --flags` as the universal command for state transitions and relation mutations. Fold the three specialized verbs into it:

| Old command | New canonical form |
|---|---|
| `tracker new bug "X" --description "..."` | `tracker create bug "X" --description "..."` |
| `tracker close <id> --resolution "..."` | `tracker update <id> --status DONE --resolution "..."` |
| `tracker reopen <id> --reason "..."` | `tracker update <id> --status IN_PROGRESS --note "..."` |

Implementation details:

- `tracker create` is renamed from `tracker new`. `tracker new` still works but emits a deprecation warning to stderr.
- `tracker close` and `tracker reopen` keep working but each prints a deprecation warning pointing to the `update` form. No silent fallback; warnings always go to stderr.
- Status transitions that go through `update` use the same code path as `close`/`reopen`: shared helper `_apply_status_transition` that creates an entry with `supersedes=parent_id`.
- `--status DONE` triggers actor resolution (see ADR-011).
- `--status WONTFIX|CANCELLED|ABANDONED` requires `--note` (added in Phase 1).

Deprecation cadence: warning only, no removal in v4. Removal is a future ADR.

## Consequences

### Benefits

- Single source of truth for state transitions.
- One code path for empty-body guard, relation defaults, ID generation, validator integration.
- New agents learn one verb (`update`) instead of three.
- Audit trail quality improves because all transitions get the same metadata.

### Costs

- Three old commands stay around (warnings, not errors). Users have to read the warning to migrate.
- CLI help text grows longer (need to point to `update`).

### Risks

- A user with muscle memory for `close`/`reopen` may not notice the warning. Mitigation: warning text names the exact replacement form.
- Existing scripts that call `tracker close` keep working but log noise. Acceptable; deprecation is a feature.

## Implementation

Phase 2 of schema v4 rollout:

1. Extract `_apply_status_transition` helper from `cmd_close`/`cmd_reopen`.
2. Wire `cmd_update` through the helper for DONE and reopen (IN_PROGRESS) paths.
3. Add `--resolution` to `cmd_update`.
4. Add actor resolution on `--status DONE` (see ADR-011).
5. Add DUPLICATE reopen stale-relation warning (see ADR-011).
6. Add `cmd_create` mirroring `cmd_new`.
7. Deprecation warnings on `new`, `close`, `reopen`.

## Verification

- All existing tests pass.
- `tracker update <id> --status DONE --resolution "..."` with TRACKER_ACTOR set produces entry with `verified_by: <actor>`.
- `tracker close <id> --resolution "..."` still works but prints warning to stderr.
- New `tests/test_statuses.py` covers auto-verify, --no-verify, --verified-by, and reopen stale-relation paths.

## Follow-up

- After 90 days of warnings, evaluate removal of old verbs in v5.
- Consider unifying `tracker new` and `tracker create` flag surface (today: identical).

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
