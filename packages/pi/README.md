# pi-project-tracker

Pi extension for the unified project-tracker monorepo — a file-based project
knowledge graph for [pi](https://pi.dev).

Lifecycle hooks that drive the `tracker` CLI:

- **session_start** — `tracker rebuild` + `validate` on every session load
- **tool_call** — before a `write`/`edit`, shows tracker entries that affect the target file
- **agent_settled** — rebuild, validate, and auto-commit `tracker/` changes (`tracker: auto-sync [skip ci]`)

The shared agent guidance lives at `packages/opencode/SKILL.md`; this package
does not carry a second copy.

## Prerequisites

The `tracker` CLI must be on PATH. Run the repository-level `install.sh` — it handles everything,
including PEP 668 (externally-managed) Python environments and SSH-clone
failures (falls back to HTTPS):

```bash
bash ./install.sh
```

Installing manually on a plain (non-PEP 668) Python:

```bash
pip install pyyaml python-ulid
pip install -e packages/graph
```

On PEP 668 systems (Debian/Ubuntu 23.04+) the installer creates a venv at
If the installer creates a venv, make sure that venv's `bin` directory is on
your persistent PATH or the extension's hooks will silently no-op.

Then add the AGENTS.md block from `packages/opencode/SKILL.md` to a project that uses the tracker:

```markdown
## Required skill: project-tracker

This project uses a file-based project knowledge graph in tracker/.
- Before editing: search for related entries (`tracker search <topic>`)
- After editing: update entries and rebuild (`tracker update <id> --status ... --note "..."`, `tracker rebuild && tracker validate`)
```

## Development

```bash
npm run typecheck         # typecheck
npm run test              # integration tests
pi -e packages/pi/index.ts # smoke test
```

## License

MIT
