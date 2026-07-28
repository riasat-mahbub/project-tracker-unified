---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN3Y7945SMW38TWZ5P4ACCE
TYPE: feature
STATUS: DONE
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS:
  epic:
  - EPIC-01KYN3WKC7PH7Q54DDETJBT8TW
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:41:30.788529+00:00'
UPDATED_AT: '2026-07-28T19:41:30.788529+00:00'
---

# Update, reopen, and history commands

## Background

New tracker commands operating on append-only chains via ID prefix matching. tracker update <id> --status <s> --note '...' creates new entry superseding the matched one, copying metadata from parent. tracker close <id> --resolution '...' creates DONE entry superseding matched. tracker reopen <id> --reason '...' creates IN_PROGRESS entry superseding matched. tracker history <id> walks supersedes chain backward to root, prints chronological table. All commands use resolve_id_prefix() for short-ID matching.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
