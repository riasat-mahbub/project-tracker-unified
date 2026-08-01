---
SCHEMA: 3
FORMAT: project-tracker
ID: BUG-01KYXG69HRYXASQEJFYQENXRW2
TYPE: bug
STATUS: PROPOSED
PRIORITY: Medium
SEVERITY: null
EFFORT: S
OWNER: null
CONFIDENCE: Medium
TAGS: null
RELATIONS: null
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-01T01:49:33.624132+00:00'
UPDATED_AT: '2026-08-01T01:49:33.624132+00:00'
---

# pi-project-tracker install: venv CLI not on parent PATH after install subshell exits

## Background

packages/pi-project-tracker/install.sh:18-23 + 49-52: after 'source $VENV_DIR/bin/activate' the tracker CLI is found only inside the install subshell; when root install.sh's (cd "$dst" && bash install.sh) exits, the venv is gone from PATH so the hooks silently no-op on PEP 668 systems. The --user path (:15-16) warns and exits 1 when ~/.local/bin isn't on PATH, but the venv path never warns.

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
