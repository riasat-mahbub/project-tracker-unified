---
SCHEMA: 4
FORMAT: project-tracker
ID: ADR-01M2HH6PAE3XMBYCB60YXB4JBB
TYPE: adr
STATUS: PLANNED
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS:
  implements:
    - FEAT-01M2HH6PED57RVZP4G566BR6GY
AFFECTS:
  files:
    - packages/graph/
    - packages/opencode/
    - packages/pi/
    - tracker/
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-09-15T03:19:09.391082+00:00'
UPDATED_AT: '2026-09-15T03:19:09.391082+00:00'
---

# Adopt a unified history-preserving monorepo

## Background

Keep the Python tracker CLI, OpenCode integration, shared schema-4 skill, and Pi integration in one repository while preserving existing package identities and retaining imported tracker histories as provenance.

## Investigation

The existing split is recorded in the imported skill history as ADR-001. The
graph repository is the schema-4 CLI source, while the skill repository holds
the OpenCode integration and shared guidance. The Pi implementation in
`pi-extensions/packages/pi-project-tracker` contains fixes that are newer than
the earlier skill copy. The OpenCode plugin and skill are otherwise shared
artifacts, so keeping them in separate repositories creates avoidable drift.

## Decision

Use one Git monorepo with independently installable packages. Keep the
published Python package identity (`project-tracker-graph`) and `tracker`
command. Make `packages/opencode/SKILL.md` the canonical agent guidance,
preserve the newer Pi integration, and keep old tracker records under
`history/` until a later schema-aware migration.

## Implementation

The graph, skill, and Pi histories were imported with path-preserving Git
history rewrites. Root development metadata, installers, a schema-4 skill,
asset-drift checks, and an active root tracker were added.

## Verification

Initial structure and plugin assets are present. Full Python and TypeScript
dependency/test verification remains in progress.

## Follow-up

Add CI and release workflows, run the complete test matrix, publish a staging
release, and only then deprecate the split repositories.
