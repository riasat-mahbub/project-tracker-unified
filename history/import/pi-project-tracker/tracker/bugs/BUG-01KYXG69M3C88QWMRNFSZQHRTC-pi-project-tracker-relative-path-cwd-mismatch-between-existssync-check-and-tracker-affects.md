---
SCHEMA: 3
FORMAT: project-tracker
ID: BUG-01KYXG69M3C88QWMRNFSZQHRTC
TYPE: bug
STATUS: PROPOSED
PRIORITY: Low
SEVERITY: null
EFFORT: S
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS: null
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-01T01:49:33.699932+00:00'
UPDATED_AT: '2026-08-01T01:49:33.699932+00:00'
---

# pi-project-tracker: relative-path cwd mismatch between existsSync check and tracker affects

## Background

index.ts:48 existsSync(filePath) resolves relative paths against pi's process cwd, while 'tracker affects' runs with cwd: ctx.cwd (index.ts:51-54); if the process cwd differs from the session cwd, a relative path is skipped (hint never fires) or checked against the wrong directory.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
