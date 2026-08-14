---
SCHEMA: 4
FORMAT: project-tracker
ID: ADR-01M016CNCA0KM4X9DQ6FD3M50C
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
  - ADR-01KYN3VHWKYB768YXBDM85458J
  part_of:
  - FEAT-01M0141PJTDQGGR7R17HFYZPM2
  related:
  - ADR-01KYN3VHWGWY8DMQ6WQWWB6WJF
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.138990+00:00'
UPDATED_AT: '2026-08-14T22:30:56.138990+00:00'
---

# ADR-002

## Background

Rebuild injected COMPUTED backlinks into every .md file, causing
file churn, mtime updates, and git diff noise on every cycle. The
inverse_edges dict and compute_backlinks() materialized relations on
demand instead of storing them persistently.

## Decision

Store both forward relations and incoming reverse edges on each node
in graph.json. One-pass build pushes reverse onto targets during the
relations walk. COMPUTED block injection is removed entirely --
graph.json is the single source of truth. Rebuild writes zero .md files.

## Verification

22 tests pass, rebuild idempotent (same MD5 before/after), graph.json
has reverse key on every node.