---
SCHEMA: 4
FORMAT: project-tracker
ID: FEAT-01M2HH6PED57RVZP4G566BR6GY
TYPE: feature
STATUS: IN_PROGRESS
PRIORITY: null
SEVERITY: null
EFFORT: L
OWNER: null
CONFIDENCE: Medium
TAGS:
- monorepo
- migration
RELATIONS: null
AFFECTS:
  files:
    - README.md
    - AGENTS.md
    - package.json
    - install.sh
    - packages/graph/
    - packages/opencode/
    - packages/pi/
    - scripts/check-generated-assets.py
    - history/
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-09-15T03:19:09.517294+00:00'
UPDATED_AT: '2026-09-15T03:19:09.517294+00:00'
---

# Migrate tracker components into the unified monorepo

## Background

Import the graph, skill, and canonical Pi integration histories into packages/graph, packages/opencode, and packages/pi; add root tooling, compatibility documentation, and verification.

## Investigation

The source worktrees were clean. Local graph and skill branches contained
unpublished commits, so the migration used local clones rather than public
remotes. The Pi package was imported from the newer `pi-extensions` history;
older skill copies were retained as provenance.

## Decision

Use `packages/graph`, `packages/opencode`, and `packages/pi` as the active
package boundaries. Keep the active monorepo tracker at the root and archive
the split repositories' tracker directories under `history/`.

## Implementation

Created a new local repository at `/home/riasat/Projects/project-tracker`,
merged the three filtered histories, added root tooling and documentation,
deduplicated the active skill/plugin layout, and aligned the skill with the
schema-4 CLI.

## Verification

Root tracker initialization succeeded and all three OpenCode plugin copies
currently have matching content. Automated dependency-backed tests are next.

## Follow-up

Install JavaScript dependencies, run Python and Pi tests, add CI, and validate
the installers from a clean consumer fixture.
