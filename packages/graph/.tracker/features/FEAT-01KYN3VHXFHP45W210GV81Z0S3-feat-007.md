---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN3VHXFHP45W210GV81Z0S3
TYPE: feature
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
CREATED_AT: '2026-07-28T19:40:03.375986+00:00'
UPDATED_AT: '2026-07-28T19:40:03.375986+00:00'
---

# FEAT-007

## Implementation

New commit_resolver service runs git diff-tree for each unique commit
hash in LINKS.commits across all entries during graph build. Stores
commit_files (hash -> file list) and entry_commits (entry ID -> commits)
in graph.json. Validator warns when AFFECTS.files lists a path not in
any linked commit.