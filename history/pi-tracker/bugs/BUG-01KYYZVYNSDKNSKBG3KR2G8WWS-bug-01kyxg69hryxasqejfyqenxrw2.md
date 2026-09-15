---
SCHEMA: 3
FORMAT: project-tracker
ID: BUG-01KYYZVYNSDKNSKBG3KR2G8WWS
TYPE: bug
STATUS: DONE
PRIORITY: Medium
SEVERITY: null
EFFORT: S
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS:
  supersedes:
  - BUG-01KYXG69HRYXASQEJFYQENXRW2
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-01T15:42:46.457790+00:00'
UPDATED_AT: '2026-08-01T15:42:46.457790+00:00'
---

# BUG-01KYXG69HRYXASQEJFYQENXRW2

## Background

install.sh now detects when tracker only exists inside a PEP 668 venv that dies with the install subshell, warns with an explicit PATH fix, and exits 1 instead of silently no-op'ing in the parent.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
