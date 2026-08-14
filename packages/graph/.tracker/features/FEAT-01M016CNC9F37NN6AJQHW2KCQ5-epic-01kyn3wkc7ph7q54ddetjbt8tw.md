---
SCHEMA: 4
FORMAT: project-tracker
ID: FEAT-01M016CNC9F37NN6AJQHW2KCQ5
TYPE: feature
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
  - EPIC-01KYN3WKC7PH7Q54DDETJBT8TW
  part_of:
  - ADR-01KYN3X86C9BQS2CHFMBH8F9TG
  - ADR-01KYN3X88J6KZATVVJEC3PKENB
  - ADR-01KYN3X8ASVZ6XQ972WNYXM646
  - FEAT-01KYN3Y7945SMW38TWZ5P4ACCE
  - FEAT-01KYN3Y7BDY90QHVYHJ0M2W12D
  - FEAT-01KYN3Y7DT9691R6E8SPRW6ZKN
  - FEAT-01KYN3Y7G6FFWES1T0J2V6G3Z7
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.137469+00:00'
UPDATED_AT: '2026-08-14T22:30:56.137469+00:00'
---

# v3.0.0 append-only architecture

## Background

Replace sequential IDs with ULID-based generation (python-ulid, Crockford base32, concurrency-safe). Implement append-only architecture where every state change creates a new entry file linked via supersedes. Remove generated index.md and README.md files — rebuild writes only graph.json. Add update, reopen, and history commands. Introduce git-based isolation: .gitignore for graph.json, auto-install post-merge/post-checkout hooks in tracker init. Add fork detection and chain integrity to validator. Deduplicate stats to chain heads only. Tool decoupled from skill; skill provides OpenCode plugin with lifecycle hooks.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
