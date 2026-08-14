---
SCHEMA: 4
FORMAT: project-tracker
ID: ADR-01M016CNCCNCNNEE4B6T097099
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
  - ADR-01KYN3VHWSE1M8ZFWGEE415KF2
  part_of:
  - FEAT-01M0141PJTDQGGR7R17HFYZPM2
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.140348+00:00'
UPDATED_AT: '2026-08-14T22:30:56.140348+00:00'
---

# ADR-004

## Background

AFFECTS.files required agents to manually list which source files an
entry touched. The same information already existed in LINKS.commits --
git diff-tree can extract it automatically. Requiring agents to
maintain both meant AFFECTS.files would inevitably drift.

## Options considered

1. Conservative over-broad: commit_files maps every file in a commit
to ALL entries that link that commit. If a commit serves multiple
entries, all entries are returned for any file in the commit. Stale
AFFECTS.files is a fallback. Chosen -- never false negatives.
2. Sub-commit scoping: LINKS.commits entries include per-entry file
lists. More precise but reintroduces the data-integrity problem.
3. Conventional commit messages: parse commit messages for file scoping.
Depends on agent writing structured messages.

## Decision

Conservative over-broad. Git diff-tree runs during rebuild to cache
commit_files in graph.json. tracker affects uses commit_files as
primary source, AFFECTS.files as legacy fallback. Validator warns when
AFFECTS.files lists a path not in linked commits.