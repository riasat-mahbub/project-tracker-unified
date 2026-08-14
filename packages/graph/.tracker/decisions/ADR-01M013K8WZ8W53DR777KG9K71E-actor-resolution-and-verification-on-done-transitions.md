---
SCHEMA: 3
FORMAT: project-tracker
ID: ADR-01M013K8WZ8W53DR777KG9K71E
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
CREATED_AT: '2026-08-14T21:42:07.007886+00:00'
UPDATED_AT: '2026-08-14T21:42:07.007886+00:00'
---

# Actor resolution and verification on DONE transitions

## Background

## Background

Audit revealed that DONE transitions currently happen with no actor attribution. The entry's frontmatter records the new ID, the supersedes chain, the resolution text, but not who verified the work.

Consequences of missing actor:
- Audit trails don't show who closed what.
- CI logs and agent transcripts can't be tied to specific entry closures.
- Drift between `git config user.name` and `tracker close` attribution is invisible.

Some environments (CI, ephemeral agents) have no `git config user.name`. Silent fallback to "anonymous" or null hides the gap.

## Decision

### Resolution order

When `tracker update <id> --status DONE` is called, resolve an actor in this order:

1. `--verified-by <name>` flag (explicit override for any caller).
2. `TRACKER_ACTOR` environment variable (project convention, matches `TRACKER_DIR`).
3. `git config user.name` in the tracker parent directory (read via `subprocess.run(['git', 'config', 'user.name'], capture_output=True, text=True)` in `tracker_dir.parent`).

The first non-empty value wins.

### Loud failure

If the user requests DONE (or any verification-required terminal status, see below) AND none of the resolution steps produced a name AND no `--no-verify` flag is set, the command MUST fail with this exact error:

```
Cannot mark DONE without an actor. Set TRACKER_ACTOR, pass --verified-by, or use --no-verify.
```

No silent fallback to anonymous. No silent `verified_by: null`. The audit trail must reflect intent.

### `--no-verify` flag

For agents that genuinely cannot identify themselves (or when the user accepts unverified closure), `--no-verify` skips the resolution check and records `verified_by: null` in the new entry. The validator treats unverified DONE entries as a soft warning, not an error.

### `--verified-by` flag

Explicit override for callers that have actor info not available via env or git. Common case: a CI runner knows its pipeline ID but isn't configured as a git user.

### Storage

The new entry records `verified_by: <actor>` (or `null`) in its frontmatter. This is a new OPTIONAL field, additive to SCHEMA 4. Validator does not require it.

### Verification-required transitions

Only `DONE` requires an actor today. Future ADRs can add others if needed. The mechanism is in place: extend the gate list in the helper.

## Consequences

### Benefits

- Every DONE entry has an attributable actor (or explicit null).
- `git log` and `tracker history` can be cross-referenced.
- Loud failure prevents silent attribution drift.

### Costs

- One extra env var convention (`TRACKER_ACTOR`) for users to know.
- CI setups that previously 'just worked' now need to set TRACKER_ACTOR or pass --no-verify explicitly.

### Risks

- Loud failure in CI without git config. Mitigation: document TRACKER_ACTOR and --no-verify prominently in the README.

## Implementation

Phase 2 of schema v4 rollout:

1. Add `--verified-by` and `--no-verify` flags to `cmd_update`.
2. Resolve actor in helper before calling `create_entry`.
3. Pass `verified_by=<actor>` kwarg through to `create_entry` (which adds it to frontmatter).
4. Add DUPLICATE reopen stale-relation warning (separate flag `--sever-relation`, `--sever-stale`).

## Verification

- `tests/test_statuses.py::test_update_done_requires_actor` - unset TRACKER_ACTOR, ensure git config unset (fixture), expect ValueError.
- `tests/test_statuses.py::test_update_done_with_no_verify_succeeds` - same setup + `--no-verify`, expect success, entry has `verified_by: null`.
- `tests/test_statuses.py::test_update_done_with_verified_by_overrides` - `--verified-by alice`, expect entry has `verified_by: 'alice'`.
- `tests/test_statuses.py::test_update_done_with_tracker_actor` - set TRACKER_ACTOR=alice, expect `verified_by: 'alice'`.

## Follow-up

- Consider auto-resolving actor from `git log -1 --format=%an` when status is DONE (most recent commit on the chain's branch).
- Consider validating `verified_by` against a known actors list (for organizations with membership).

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
