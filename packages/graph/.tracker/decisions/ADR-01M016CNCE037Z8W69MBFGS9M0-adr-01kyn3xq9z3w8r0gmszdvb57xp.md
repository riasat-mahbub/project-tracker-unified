---
SCHEMA: 4
FORMAT: project-tracker
ID: ADR-01M016CNCE037Z8W69MBFGS9M0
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
  - ADR-01KYN3XQ9Z3W8R0GMSZDVB57XP
  related:
  - ADR-01KYN3X88J6KZATVVJEC3PKENB
  part_of:
  - FEAT-01M0141PKVBB8APMQASZTRFRDM
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.142951+00:00'
UPDATED_AT: '2026-08-14T22:30:56.142951+00:00'
---

# Single-writer assumption

## Background

Superseded by ADR-01KYN3X88J6KZATVVJEC3PKENB. The append-only architecture with ULID IDs replaces the single-writer assumption. Multiple agents can now concurrently create entries without lock contention — ULID prevents ID collision, append-only files prevent edit conflicts, and git-based isolation handles multi-machine workflows.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
