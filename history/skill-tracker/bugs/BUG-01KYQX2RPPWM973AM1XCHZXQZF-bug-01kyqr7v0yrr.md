---
SCHEMA: 3
FORMAT: project-tracker
ID: BUG-01KYQX2RPPWM973AM1XCHZXQZF
TYPE: bug
STATUS: DONE
PRIORITY: High
SEVERITY: null
EFFORT: S
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS:
  supersedes:
  - BUG-01KYQR7V0YRR3AHTPM44648QYW
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-29T21:39:22.966453+00:00'
UPDATED_AT: '2026-07-29T21:39:22.966453+00:00'
---

# BUG-01KYQR7V0YRR

## Background

Final fix: removed Pi-specific skill symlink from ~/.pi/agent/skills/. Both agents now share the single opencode/SKILL.md at ~/.agents/skills/project-tracker (installed by opencode/install.sh). Pi discovers it from there — no separate skill, no collision.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
