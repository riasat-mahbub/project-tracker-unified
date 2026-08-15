---
SCHEMA: 4
FORMAT: project-tracker
ID: TASK-01M01W3THQEGK9Y6H7JSR49CRX
TYPE: task
STATUS: DONE
PRIORITY: null
SEVERITY: null
EFFORT: null
OWNER: null
CONFIDENCE: Medium
TAGS:
- search
- tantivy
- grammar
- query-parser
- similar
- mlt
RELATIONS: null
AFFECTS: null
LINKS: null
VERIFIED_BY: null
CREATED_BY: null
UPDATED_BY: null
CREATED_AT: '2026-08-15T04:50:35.191426+00:00'
UPDATED_AT: '2026-08-15T04:50:35.191426+00:00'
---

# TIER 2: search grammar redesign — shared parser, OR/NOT, similar command

## Background

Implements local://search-grammar-redesign-plan.md. Replaces raw tantivy query strings + DEPRECATED CLI shims with a unified grammar: shared query_parser module, 11 inline filter tokens, OR/NOT keywords, is:open semantic, 4 modes (plain/phrase/regex/fuzzy), and a new tracker similar FILE command using MLT. Backward-compat CLI flags removed entirely (argparse exit 2 on use).

## Investigation


## Decision


## Implementation


## Verification


## Follow-up
