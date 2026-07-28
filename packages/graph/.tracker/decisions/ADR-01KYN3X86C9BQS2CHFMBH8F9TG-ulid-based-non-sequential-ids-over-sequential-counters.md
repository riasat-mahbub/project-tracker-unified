---
SCHEMA: 3
FORMAT: project-tracker
ID: ADR-01KYN3X86C9BQS2CHFMBH8F9TG
TYPE: adr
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
CREATED_AT: '2026-07-28T19:40:58.956500+00:00'
UPDATED_AT: '2026-07-28T19:40:58.956500+00:00'
---

# ULID-based non-sequential IDs over sequential counters

## Background

Replace sequential counter ID generation (_next_id scanning all entries for max number) with ULID. Each ID encodes a UTC millisecond timestamp (48-bit) plus 80-bit random component — collision probability effectively zero, no shared state needed. Crockford base32 encoding makes IDs compact (26 chars), sortable as raw strings (lexicographic = chronological), and typo-resistant (no I/L/O/U ambiguous characters). Single dependency: python-ulid (zero transitive deps). Prefix matching allows short ID references in CLI commands (tracker close BUG-01J5Q matches the unique entry starting with that prefix).

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
