---
SCHEMA: 4
FORMAT: project-tracker
ID: ADR-01M016CNCDWFVAHX394FBE4G1V
TYPE: adr
STATUS: DONE
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS:
- relations-migrated-v4
RELATIONS:
  supersedes:
  - ADR-01KYN3X88J6KZATVVJEC3PKENB
  part_of:
  - FEAT-01M0141PKVBB8APMQASZTRFRDM
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.141665+00:00'
UPDATED_AT: '2026-08-14T22:30:56.141665+00:00'
---

# Append-only architecture with supersedes chains

## Background

Every state change (status update, close, reopen) creates a new entry file linked to the old one via RELATIONS.supersedes. Old entries are never mutated — they serve as immutable snapshots in time. This eliminates all write conflicts: two agents updating the same logical issue create separate files (potential fork, non-fatal). The supersedes chain provides a full audit trail from creation to closure. New commands: tracker update <id> --status <s> --note '...', tracker close <id> --resolution '...', tracker reopen <id> --reason '...', tracker history <id>. All operate on chains via ID prefix matching. Chain_heads computed during rebuild map root entries to their current head for stats deduplication. Previous model (in-place mutation with per-command rebuild) is removed.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
