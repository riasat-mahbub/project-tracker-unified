---
SCHEMA: 3
FORMAT: project-tracker
ID: BUG-01KYN3VHWBNZ53R4FXQ3R435NQ
TYPE: bug
STATUS: DONE
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS:
  epic:
  - EPIC-01KYN3VHWWZENZPT736CGK9FGP
  fixed_by:
  - FEAT-01KYN3VHXDH51G4GXZMVDPFEQX
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:40:03.339413+00:00'
UPDATED_AT: '2026-07-28T19:40:03.339413+00:00'
---

# BUG-002

## Background

existing[k].extend(v for v_ in v if v_ not in existing[k]) yielded v
(the full list) instead of v_ (each element). This caused RELATIONS
values to be nested lists like [[FEAT-018]] instead of [FEAT-018],
breaking GraphBuilder iteration.

## Resolution

Changed to extend(v_ for v_ in v if v_ not in existing[k]).
Discovered by test_migrator.py.