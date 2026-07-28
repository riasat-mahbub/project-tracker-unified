---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN3VHXA3CTGFW4KCHGRZCND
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
  - EPIC-01KYN3VHWWZENZPT736CGK9FGP
  implements:
  - ADR-01KYN3VHWKYB768YXBDM85458J
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:40:03.370486+00:00'
UPDATED_AT: '2026-07-28T19:40:03.370486+00:00'
---

# FEAT-005

## Implementation

GraphBuilder.build() walks relations once, pushes both forward relations
and reverse edges onto each target node. Removed inverse_edges dict and
compute_backlinks(). graph.json nodes now include reverse key. Removed
_inject_computed from DashboardBuilder. format_entry/write_entry no
longer take computed parameter. Rebuild writes zero .md files.