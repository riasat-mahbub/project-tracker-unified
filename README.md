# project-tracker

Unified monorepo for the project-tracker knowledge graph and its coding-agent integrations.

## Packages

- `packages/graph/` — Python CLI and library. The published package remains
  `project-tracker-graph`, and the executable remains `tracker`.
- `packages/opencode/` — OpenCode plugin, manifest, installer, and the
  canonical shared `SKILL.md`.
- `packages/pi/` — Pi extension and its tests. It uses the shared skill from
  `packages/opencode/SKILL.md`.

The old tracker records are retained under `history/` for provenance. The
active monorepo knowledge graph lives in `tracker/`.

## Development

Install the Python package in editable mode:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e "packages/graph[dev]"
```

Initialize or verify the monorepo tracker:

```bash
tracker init
tracker rebuild
tracker validate
```

Install JavaScript/TypeScript tooling and run the integration checks:

```bash
npm install
npm test
npm run typecheck
```

Install the agent integrations with `./install.sh` or run the platform
installers in `packages/opencode/` and `packages/pi/` separately.

## Compatibility

The package and command names remain compatible with the split repositories.
The previous repositories are preserved locally and should remain available as
read-only migration references until the unified repository is published.
