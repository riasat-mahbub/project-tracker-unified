---
SCHEMA: 4
FORMAT: project-tracker
ID: FEAT-01M016CNCHJ9YR73FR6VQ3G0D2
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
  - FEAT-01KYN3VHX53SJFFVHQ1GGM6SM7
  part_of:
  - FEAT-01M0141PJTDQGGR7R17HFYZPM2
  implements:
  - ADR-01KYN3VHWP9AF17J3J2VF1Y8F8
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.145065+00:00'
UPDATED_AT: '2026-08-14T22:30:56.145065+00:00'
---

# FEAT-003

## Implementation

Hand-rolled BM25F searcher. Two fields with weights: frontmatter 3.0,
body 1.0. Tokenizes query into terms with regex [a-z0-9]+. IDF
computed per query term from the live corpus at search time. Multi-word
queries use OR-match with higher scores for matching more terms.