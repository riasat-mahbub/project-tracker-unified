# Unified project-tracker monorepo

This repository contains the Python tracker CLI plus OpenCode and Pi
integrations. Keep the package boundaries intact: `packages/graph` is the
Python distribution, `packages/opencode` owns the canonical skill and
OpenCode plugin, and `packages/pi` owns the Pi extension.

The active monorepo knowledge graph is in `tracker/`. The directories under
`history/` and `packages/graph/.tracker/` are imported provenance or
package-local history; do not add new monorepo decisions there.

## Required skill: project-tracker

This project uses a file-based project knowledge graph in `tracker/`.

- Before editing: search related entries with `tracker search <topic>` and
  check affected files with `tracker affects <path>`.
- After editing: create or update the appropriate append-only entry, then run
  `tracker rebuild && tracker validate`.

## Verification

- Python: `pip install -e "packages/graph[dev]"` and `python -m pytest`
- JavaScript/TypeScript: `npm install`, `npm test`, and `npm run typecheck`
- Generated plugin asset: `npm run check:assets`
