---
SCHEMA: 4
FORMAT: project-tracker
ID: FEAT-01M016CNCF0H5PDWZZCRENV3FT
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
  - FEAT-01KYN3VHWZYA9XK2MPV1S669C0
  part_of:
  - FEAT-01M0141PJTDQGGR7R17HFYZPM2
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.143646+00:00'
UPDATED_AT: '2026-08-14T22:30:56.143646+00:00'
---

# FEAT-001

## Implementation

Centralized find_tracker_root() in tracker/_utils.py, used by all
command files. Added TRACKER_DIR env var and --tracker-dir CLI flag.
tracker init respects get_tracker_dir_name() for the default path.