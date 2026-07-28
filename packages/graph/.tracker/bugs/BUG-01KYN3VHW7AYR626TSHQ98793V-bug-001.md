---
SCHEMA: 3
FORMAT: project-tracker
ID: BUG-01KYN3VHW7AYR626TSHQ98793V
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
  - FEAT-01KYN3VHX53SJFFVHQ1GGM6SM7
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:40:03.336064+00:00'
UPDATED_AT: '2026-07-28T19:40:03.336064+00:00'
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