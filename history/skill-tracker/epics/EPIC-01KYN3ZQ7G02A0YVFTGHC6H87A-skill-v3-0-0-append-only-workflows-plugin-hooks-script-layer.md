---
SCHEMA: 3
FORMAT: project-tracker
ID: EPIC-01KYN3ZQ7G02A0YVFTGHC6H87A
TYPE: epic
STATUS: DONE
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS:
  contains:
  - FEAT-01KYN3ZQ9VRAZ9H5VJ3NRD9ERF
  - FEAT-01KYN3ZQC68S7PVJ8HGH22CSNB
  - FEAT-01KYN3ZQEDN29KK3NEA5PXPJT6
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:42:19.888349+00:00'
UPDATED_AT: '2026-07-28T19:42:19.888349+00:00'
---

# Skill v3.0.0 — append-only workflows, plugin hooks, script layer

## Background

Update SKILL.md from mutation-based workflows (edit entry file in place, per-command rebuild) to append-only workflows (tracker update/close/reopen/history). Add migration workflow section for v2->v3 agent-driven migration. Update manifest.yaml with v3 commands (update, reopen, history) and remove migrate. Create OpenCode plugin (plugin/project-tracker.js) with lifecycle hooks: session.created (rebuild+validate), tool.execute.before (inject tracker affects), session.idle (auto-commit tracker changes).

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
