---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN3VHX70SDNBXDNX6KGX1GF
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
  - EPIC-01KYN3VHWWZENZPT736CGK9FGP
  implements:
  - ADR-01KYN3VHWSE1M8ZFWGEE415KF2
  depends_on:
  - FEAT-01KYN3VHXFHP45W210GV81Z0S3
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:40:03.367897+00:00'
UPDATED_AT: '2026-07-28T19:40:03.367897+00:00'
---

# FEAT-004

## Implementation

New tracker affects <path> CLI command finds entries that affect a
file. Uses commit_files as primary source (intersection of commit hashes
from commit_files and entry_commits) with AFFECTS.files as legacy
fallback. Corresponding Tracker.affects(path) API method.