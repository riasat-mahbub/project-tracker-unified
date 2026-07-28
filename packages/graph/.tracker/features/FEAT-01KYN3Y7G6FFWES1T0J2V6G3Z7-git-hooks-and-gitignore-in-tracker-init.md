---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN3Y7G6FFWES1T0J2V6G3Z7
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
  - EPIC-01KYN3WKC7PH7Q54DDETJBT8TW
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:41:31.014435+00:00'
UPDATED_AT: '2026-07-28T19:41:31.014435+00:00'
---

# Git hooks and .gitignore in tracker init

## Background

tracker init now auto-writes tracker/.gitignore (ignores graph.json) and installs post-merge and post-checkout git hooks when the project is a git repo. Hooks run tracker rebuild on checkout/merge, ensuring graph.json is always current. Generated files (index.md, README.md) removed — DashboardBuilder simplified to write graph.json only. _install_git_hooks() checks for .git/hooks directory and creates hooks with chmod 0755.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
