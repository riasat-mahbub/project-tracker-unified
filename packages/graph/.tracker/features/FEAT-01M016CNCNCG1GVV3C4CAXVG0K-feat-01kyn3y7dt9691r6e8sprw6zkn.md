---
SCHEMA: 4
FORMAT: project-tracker
ID: FEAT-01M016CNCNCG1GVV3C4CAXVG0K
TYPE: feature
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
  - FEAT-01KYN3Y7DT9691R6E8SPRW6ZKN
  part_of:
  - FEAT-01M0141PKVBB8APMQASZTRFRDM
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.149671+00:00'
UPDATED_AT: '2026-08-14T22:30:56.149671+00:00'
---

# Stats chain-head deduplication

## Background

tracker stats now deduplicates to chain heads only. Entries superseded by another entry (appearing in someone's RELATIONS.supersedes) are counted in the base totals but also tracked separately. Active counts (active.by_type, active.by_status) show only chain heads — one entry per logical issue regardless of how many versions exist. Prevents double-counting when entries go through IN_PROGRESS → DONE transitions.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
