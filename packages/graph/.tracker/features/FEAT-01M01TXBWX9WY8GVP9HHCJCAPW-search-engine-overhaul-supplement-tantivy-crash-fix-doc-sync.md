---
SCHEMA: 4
FORMAT: project-tracker
ID: FEAT-01M01TXBWX9WY8GVP9HHCJCAPW
TYPE: feature
STATUS: DONE
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS:
- search
- tantivy
- docs
- audit
- crash-fix
- supplement
RELATIONS:
  supersedes:
  - FEAT-01M01C3JT4FJXRG8KBY7D2R9VJ
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-15T04:29:35.005156+00:00'
UPDATED_AT: '2026-08-15T04:29:35.005156+00:00'
---

# Search engine overhaul — supplement: tantivy crash fix + doc sync

## Background

Supplements FEAT-01M01C3JT4FJXRG8KBY7D2R9VJ. Adds: _strip_invalid_field_tokens helper in searcher.py to gracefully handle unknown field tokens (e.g. tag:auth singular, was crashing); SCHEMA 4 in default init template and assets/_template.md; AGENTS.md test count, CI line, services list, ADR cross-refs, and tags:auth field-scoping example; 6 new regression tests (147 passed, 2 skipped).

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
