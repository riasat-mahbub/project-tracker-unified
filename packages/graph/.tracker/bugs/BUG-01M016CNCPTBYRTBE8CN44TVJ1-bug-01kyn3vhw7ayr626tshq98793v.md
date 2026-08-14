---
SCHEMA: 4
FORMAT: project-tracker
ID: BUG-01M016CNCPTBYRTBE8CN44TVJ1
TYPE: bug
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
  - BUG-01KYN3VHW7AYR626TSHQ98793V
  part_of:
  - FEAT-01M0141PJTDQGGR7R17HFYZPM2
  fixed_by:
  - FEAT-01KYN3VHX53SJFFVHQ1GGM6SM7
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.150932+00:00'
UPDATED_AT: '2026-08-14T22:30:56.150932+00:00'
---

# BUG-001

## Background

Search used q in value.lower() -- literal substring matching treated
the entire query as one string. tracker search "login race condition"
returned nothing when the entry said "race condition on login" -- the
words appeared but not as a contiguous substring.

## Resolution

BM25F search splits the query into independent terms with OR-match.
Each term contributes to the score independently. Same query now finds
the entry and scores it by how many terms appear and where (frontmatter
matches carry 3x weight over body matches).