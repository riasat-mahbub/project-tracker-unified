---
SCHEMA: 4
FORMAT: project-tracker
ID: ADR-01M016CNCE037Z8W69MBFGS9KZ
TYPE: adr
STATUS: DONE
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS:
- relations-migrated-v4
RELATIONS:
  supersedes:
  - ADR-01KYN3X8ASVZ6XQ972WNYXM646
  part_of:
  - FEAT-01M0141PKVBB8APMQASZTRFRDM
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.142321+00:00'
UPDATED_AT: '2026-08-14T22:30:56.142321+00:00'
---

# Git-based isolation over advisory locks

## Background

Generated files (graph.json) are derived artifacts, not source of truth — they are gitignored and never committed. Only entry files (YAML-frontmatter Markdown) are tracked in git. tracker init auto-writes tracker/.gitignore and installs post-merge/post-checkout git hooks that run tracker rebuild on checkout/merge. Multi-writer safety: ULID IDs prevent collision, append-only files prevent edit conflicts, YAML Markdown merges cleanly in git. Git-based isolation works across machines without advisory file locks — each clone/worktree runs independently, merging entry files through standard git workflows.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
