---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN3ZQEDN29KK3NEA5PXPJT6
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
CREATED_AT: '2026-07-28T19:42:20.109786+00:00'
UPDATED_AT: '2026-07-28T19:42:20.109786+00:00'
---

# Updated manifest.yaml for v3 commands

## Background

manifest.yaml bumped to version 3.0.0 with updated command declarations. Added update (superseding entry creation), close (append-only DONE), reopen (append-only IN_PROGRESS), history (chain walking). Removed migrate (replaced by skill workflow). Updated rebuild description (graph.json only, no index files). All commands have proper read_only/modifies_entries/modifies_generated_only flags.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
