---
SCHEMA: 3
FORMAT: project-tracker
ID: FEAT-01KYN3VHX53SJFFVHQ1GGM6SM7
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
  - ADR-01KYN3VHWP9AF17J3J2VF1Y8F8
AFFECTS: null
LINKS: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-07-28T19:40:03.365227+00:00'
UPDATED_AT: '2026-07-28T19:40:03.365227+00:00'
---

# FEAT-003

## Implementation

Hand-rolled BM25F searcher. Two fields with weights: frontmatter 3.0,
body 1.0. Tokenizes query into terms with regex [a-z0-9]+. IDF
computed per query term from the live corpus at search time. Multi-word
queries use OR-match with higher scores for matching more terms.