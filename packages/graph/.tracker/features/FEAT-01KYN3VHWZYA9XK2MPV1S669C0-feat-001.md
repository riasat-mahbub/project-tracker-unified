---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN3VHWZYA9XK2MPV1S669C0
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
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:40:03.359800+00:00'
UPDATED_AT: '2026-07-28T19:40:03.359800+00:00'
---

# FEAT-001

## Implementation

Centralized find_tracker_root() in tracker/_utils.py, used by all
command files. Added TRACKER_DIR env var and --tracker-dir CLI flag.
tracker init respects get_tracker_dir_name() for the default path.