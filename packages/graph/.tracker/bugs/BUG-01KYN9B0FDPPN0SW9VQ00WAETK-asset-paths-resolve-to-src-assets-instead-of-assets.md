---
SCHEMA: 3
FORMAT: project-tracker
ID: BUG-01KYN9B0FDPPN0SW9VQ00WAETK
TYPE: bug
STATUS: PROPOSED
PRIORITY: High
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
CREATED_AT: '2026-07-28T21:15:52.685627+00:00'
UPDATED_AT: '2026-07-28T21:15:52.685627+00:00'
---

# Asset paths resolve to src/assets/ instead of assets/

## Background

init.py used .parent.parent.parent (3 hops) which resolves to src/assets/. The assets/ directory is at the repo root, requiring 4 hops (.parent.parent.parent.parent). This meant the bundled _template.md and project-tracker.js were never loaded — only the hardcoded fallback template was used. Fixed both paths.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
