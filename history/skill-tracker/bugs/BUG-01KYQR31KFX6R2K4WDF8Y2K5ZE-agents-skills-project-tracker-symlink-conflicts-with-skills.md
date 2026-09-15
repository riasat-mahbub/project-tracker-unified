---
SCHEMA: 3
FORMAT: project-tracker
ID: BUG-01KYQR31KFX6R2K4WDF8Y2K5ZE
TYPE: bug
STATUS: PROPOSED
PRIORITY: High
SEVERITY: null
EFFORT: S
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS:
  supersedes: []
AFFECTS:
  files:
    - opencode/install.sh
    - pi/install.sh
    - README.md
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-29T20:12:09.200149+00:00'
UPDATED_AT: '2026-07-29T20:12:09.200149+00:00'
---

# ~/.agents/skills/project-tracker symlink conflicts with skills

## Background

Shared ~/.agents/skills/ symlink points to opencode/ but Pi also scans ~/.agents/skills/, causing a conflict. Incompatible SKILL.md frontmatter between OpenCode (runAs: inline) and Pi (name/description). Must remove from ~/.agents/ and use platform-specific directories only.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
