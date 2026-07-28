---
SCHEMA: 3
FORMAT: project-tracker
ID: ADR-01KYN3X8ASVZ6XQ972WNYXM646
TYPE: adr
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
CREATED_AT: '2026-07-28T19:40:59.097263+00:00'
UPDATED_AT: '2026-07-28T19:40:59.097263+00:00'
---

# Git-based isolation over advisory locks

## Background

Generated files (graph.json) are derived artifacts, not source of truth — they are gitignored and never committed. Only entry files (YAML-frontmatter Markdown) are tracked in git. tracker init auto-writes tracker/.gitignore and installs post-merge/post-checkout git hooks that run tracker rebuild on checkout/merge. Multi-writer safety: ULID IDs prevent collision, append-only files prevent edit conflicts, YAML Markdown merges cleanly in git. Git-based isolation works across machines without advisory file locks — each clone/worktree runs independently, merging entry files through standard git workflows.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
