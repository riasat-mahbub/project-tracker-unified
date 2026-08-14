---
SCHEMA: 4
FORMAT: project-tracker
ID: FEAT-01M016CNC87H6B2JHC2RYZB3V5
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
  - EPIC-01KYN3VHWWZENZPT736CGK9FGP
  part_of:
  - ADR-01KYN3VHWGWY8DMQ6WQWWB6WJF
  - ADR-01KYN3VHWKYB768YXBDM85458J
  - ADR-01KYN3VHWP9AF17J3J2VF1Y8F8
  - ADR-01KYN3VHWSE1M8ZFWGEE415KF2
  - FEAT-01KYN3VHWZYA9XK2MPV1S669C0
  - FEAT-01KYN3VHX23Z18FKMZM7AM6F28
  - FEAT-01KYN3VHX53SJFFVHQ1GGM6SM7
  - FEAT-01KYN3VHX70SDNBXDNX6KGX1GF
  - FEAT-01KYN3VHXA3CTGFW4KCHGRZCND
  - FEAT-01KYN3VHXDH51G4GXZMVDPFEQX
  - FEAT-01KYN3VHXFHP45W210GV81Z0S3
  - BUG-01KYN3VHW7AYR626TSHQ98793V
  - BUG-01KYN3VHWBNZ53R4FXQ3R435NQ
  - BUG-01KYN3VHWEN3ZM8QSAB9SV5M8R
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.136323+00:00'
UPDATED_AT: '2026-08-14T22:30:56.136323+00:00'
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