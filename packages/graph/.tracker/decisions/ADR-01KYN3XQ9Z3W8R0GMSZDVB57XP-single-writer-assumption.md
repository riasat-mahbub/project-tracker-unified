---
SCHEMA: 3
FORMAT: project-tracker
ID: ADR-01KYN3XQ9Z3W8R0GMSZDVB57XP
TYPE: adr
STATUS: DONE
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS:
  supersedes:
  - ADR-01KYN3VHWGWY8DMQ6WQWWB6WJF
  related:
  - ADR-01KYN3X88J6KZATVVJEC3PKENB
  epic:
  - EPIC-01KYN3WKC7PH7Q54DDETJBT8TW
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:41:14.431514+00:00'
UPDATED_AT: '2026-07-28T19:41:14.431514+00:00'
---

# Single-writer assumption

## Background

Superseded by ADR-01KYN3X88J6KZATVVJEC3PKENB. The append-only architecture with ULID IDs replaces the single-writer assumption. Multiple agents can now concurrently create entries without lock contention — ULID prevents ID collision, append-only files prevent edit conflicts, and git-based isolation handles multi-machine workflows.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
