---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN6R98WK0PM4G1V7TKVE1RR
TYPE: feature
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
CREATED_AT: '2026-07-28T20:30:41.948986+00:00'
UPDATED_AT: '2026-07-28T20:30:41.948986+00:00'
---

# Plugin respects TRACKER_DIR env var

## Background

Fixed all three hooks (session.created, tool.execute.before, session.idle) to read process.env.TRACKER_DIR and pass --tracker-dir flag. Fixes issue where plugin only worked with default 'tracker/' directory name.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
