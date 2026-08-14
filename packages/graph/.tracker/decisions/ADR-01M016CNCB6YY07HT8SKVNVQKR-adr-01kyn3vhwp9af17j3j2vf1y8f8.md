---
SCHEMA: 4
FORMAT: project-tracker
ID: ADR-01M016CNCB6YY07HT8SKVNVQKR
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
  - ADR-01KYN3VHWP9AF17J3J2VF1Y8F8
  part_of:
  - FEAT-01M0141PJTDQGGR7R17HFYZPM2
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-14T22:30:56.139697+00:00'
UPDATED_AT: '2026-08-14T22:30:56.139697+00:00'
---

# ADR-003

## Background

Search used literal substring matching ("q in value.lower()"). A
query like "login race condition" only matched if that exact phrase
appeared verbatim; "race condition on login" returned zero results.
This silently told agents "no related work exists" when the truth was
"your search syntax was wrong."

## Decision

Hand-rolled BM25F (no new dependencies). Two fields with weights:
frontmatter 3.0, body 1.0. Query split into terms with OR-match and
bonus for matching more terms. IDF and per-field scores computed live
at search time (no persisted index).

## Verification

8 search tests pass. "login race condition" matches "race condition
on login" with frontmatter hits outranking body-only matches.