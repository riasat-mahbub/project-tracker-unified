---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN3ZQC68S7PVJ8HGH22CSNB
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
  - EPIC-01KYN3ZQ7G02A0YVFTGHC6H87A
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:42:20.038637+00:00'
UPDATED_AT: '2026-07-28T19:42:20.038637+00:00'
---

# Updated SKILL.md for append-only v3 workflows

## Background

Rewrote SKILL.md workflows from v2 mutation-based model to v3 append-only. Removed per-command rebuild instructions (rebuild now only at session boundaries via plugin). Added tracker update/reopen/history command documentation. Added migration workflow section: agent-driven v2->v3 conversion using tracker new/tracker close. Updated prerequisites to include python-ulid. Updated graph.json example to show chain_heads and ULID-based IDs.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
