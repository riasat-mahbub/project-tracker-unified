---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN3ZQ9VRAZ9H5VJ3NRD9ERF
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
CREATED_AT: '2026-07-28T19:42:19.963148+00:00'
UPDATED_AT: '2026-07-28T19:42:19.963148+00:00'
---

# OpenCode plugin with lifecycle hooks

## Background

New plugin/project-tracker.js provides automated tracker lifecycle hooks for OpenCode. session.created: runs tracker rebuild && tracker validate. tool.execute.before: for write/edit/apply_patch tools, runs tracker affects <file> and injects results via client.session.prompt(noReply: true). session.idle: runs tracker rebuild && tracker validate, then auto-commits tracker/ changes. Plugin gracefully handles missing tracker (skips if not initialized).

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
