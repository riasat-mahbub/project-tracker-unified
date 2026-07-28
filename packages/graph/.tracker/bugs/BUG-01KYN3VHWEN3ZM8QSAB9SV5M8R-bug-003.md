---
SCHEMA: 3
FORMAT: project-tracker
ID: BUG-01KYN3VHWEN3ZM8QSAB9SV5M8R
TYPE: bug
STATUS: DONE
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS:
  epic:
  - EPIC-01KYN3VHWWZENZPT736CGK9FGP
  fixed_by:
  - FEAT-01KYN3VHXDH51G4GXZMVDPFEQX
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:40:03.342118+00:00'
UPDATED_AT: '2026-07-28T19:40:03.342118+00:00'
---

# BUG-003

## Background

V1 migration always prepended the source type prefix regardless of
whether the value already had a known prefix. depends-on=FEAT-018
became BUG-FEAT-018 when migrating a bug entry.

## Resolution

Check if the value already has a known TYPE_PREFIXES prefix before
prepending. If found, use the value as-is.