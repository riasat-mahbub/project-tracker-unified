---
SCHEMA: 3
FORMAT: project-tracker
ID: TASK-01KYXCADD2QHSGD2MXPFWSWWQS
TYPE: task
STATUS: PROPOSED
PRIORITY: Medium
SEVERITY: null
EFFORT: S
OWNER: null
CONFIDENCE: Medium
TAGS:
- testing
RELATIONS: null
AFFECTS:
  files:
  - packages/pi-project-tracker/project-tracker.test.ts
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-01T00:41:54.338723+00:00'
UPDATED_AT: '2026-08-01T00:41:54.338723+00:00'
---

# Unit tests for pi-project-tracker

## Background

project-tracker.test.ts: 11 cases — session_start rebuild->validate ordering + swallowed failures; tool_call write/Write/edit/Edit casing + path/filePath/file_path keys, new-file existsSync skip, empty-output no-notify, exec failure swallow; agent_settled rebuild-fail early return, validate-fail still commits, empty porcelain no commit, pathspec -- tracker/ + gpgsign=false (BUG-01KYX8RK9JJTKPBPY2CJ4RQEN6 regression), TRACKER_DIR env.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
