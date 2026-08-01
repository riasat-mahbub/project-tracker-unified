# pi-project-tracker

Vendored [project-tracker](https://github.com/riasat-mahbub/project-tracker-skill) extension for [pi](https://pi.dev) — a file-based project knowledge graph.

Lifecycle hooks that drive the `tracker` CLI:

- **session_start** — `tracker rebuild` + `validate` on every session load
- **tool_call** — before a `write`/`edit`, shows tracker entries that affect the target file
- **agent_settled** — rebuild, validate, and auto-commit `tracker/` changes (`tracker: auto-sync [skip ci]`)

The bundled `SKILL.md` is the shared agent guidance (kept in sync with the shared entry at `~/.agents/skills/project-tracker`).

## Prerequisites

The `tracker` CLI must be on PATH. Run `install.sh` — it handles everything,
including PEP 668 (externally-managed) Python environments and SSH-clone
failures (falls back to HTTPS):

```bash
bash install.sh
```

Installing manually on a plain (non-PEP 668) Python:

```bash
pip install pyyaml python-ulid
git clone git@github.com:riasat-mahbub/project-tracker-graph.git ~/Projects/project-tracker-graph
# or, if SSH is blocked:
#   git clone https://github.com/riasat-mahbub/project-tracker-graph.git ~/Projects/project-tracker-graph
pip install -e ~/Projects/project-tracker-graph
```

On PEP 668 systems (Debian/Ubuntu 23.04+) the installer creates a venv at
`~/Projects/project-tracker-graph/.venv` — make sure the venv's `bin` dir is on
your persistent PATH or the extension's hooks will silently no-op.

Then add the AGENTS.md block to a project that uses the tracker:

```markdown
## Required skill: project-tracker

This project uses a file-based project knowledge graph in tracker/.
- Before editing: search for related entries (`tracker search <topic>`)
- After editing: update entries and rebuild (`tracker update <id> --status ... --note "..."`, `tracker rebuild && tracker validate`)
```

## Development

```bash
npx tsc --noEmit          # typecheck
pi -e packages/pi-project-tracker/index.ts   # smoke test
```

## License

MIT
