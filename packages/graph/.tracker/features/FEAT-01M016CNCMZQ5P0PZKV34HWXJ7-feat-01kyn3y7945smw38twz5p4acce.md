---
SCHEMA: 4
FORMAT: project-tracker
ID: FEAT-01M016CNCMZQ5P0PZKV34HWXJ7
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
  - FEAT-01KYN3Y7945SMW38TWZ5P4ACCE
  part_of:
  - FEAT-01M0141PKVBB8APMQASZTRFRDM
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.148428+00:00'
UPDATED_AT: '2026-08-14T22:30:56.148428+00:00'
---

# Update, reopen, and history commands

## Background

New tracker commands operating on append-only chains via ID prefix matching. tracker update <id> --status <s> --note '...' creates new entry superseding the matched one, copying metadata from parent. tracker close <id> --resolution '...' creates DONE entry superseding matched. tracker reopen <id> --reason '...' creates IN_PROGRESS entry superseding matched. tracker history <id> walks supersedes chain backward to root, prints chronological table. All commands use resolve_id_prefix() for short-ID matching.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
