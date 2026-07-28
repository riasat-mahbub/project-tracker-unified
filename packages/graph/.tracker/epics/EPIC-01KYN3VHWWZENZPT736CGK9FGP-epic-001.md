---
SCHEMA: 3
FORMAT: project-tracker
ID: EPIC-01KYN3VHWWZENZPT736CGK9FGP
TYPE: epic
STATUS: DONE
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS: null
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:40:03.356342+00:00'
UPDATED_AT: '2026-07-28T19:40:03.356342+00:00'
---

# EPIC-001

## Background

Project-tracker-graph v1.0.0 had several limitations: literal-substring
search returned false negatives, rebuild caused unnecessary file churn
via COMPUTED block injection, AFFECTS.files drifted from the canonical
source in LINKS.commits, no timestamps, and no reverse file lookup.

## Scope

Four ADRs, seven features, and three bug fixes. Tool bumped to 2.0.0.
SCHEMA stays at 2 (no frontmatter format change). Skill repo updated to
reflect new commands, dual-edge graph format, and timestamp fields.