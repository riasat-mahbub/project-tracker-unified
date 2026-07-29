# project-tracker-skill

A **file-based project knowledge graph** for AI coding assistants.
Every bug, feature, decision (ADR), task, and epic lives as a Markdown file
with YAML frontmatter. `tracker rebuild` generates a JSON adjacency graph
with automatic backlinks.

Supports **OpenCode** and **Pi** coding agents via platform-specific
extensions.

## Prerequisites

The `tracker` CLI tool is required by both versions:

```bash
pip install pyyaml python-ulid
git clone git@github.com:riasat-mahbub/project-tracker-graph.git ~/Projects/project-tracker-graph
pip install -e ~/Projects/project-tracker-graph
```

Verify:

    tracker --help

### Skill directory architecture

`~/.opencode/skills` is typically a symlink to `~/.agents/skills/` (the
agentskills.io shared directory). The OpenCode version creates its entry
at `~/.opencode/skills/project-tracker` → `opencode/`, which also appears
in `~/.agents/skills/project-tracker`.

The Pi version uses its **own** platform-specific path
`~/.pi/agent/skills/project-tracker/`. Pi does **not** scan `~/.agents/skills/`,
so the OpenCode entry there is invisible to Pi. Each tool discovers skills
only from its own designated directory — no conflict arises.

---

## OpenCode version

Location: [`opencode/`](opencode/) — plugin + skill

### Layers

- **Plugin** (`opencode/plugin/project-tracker.js`) — lifecycle hooks:
  auto-rebuild on session start, `affects` prompts before file writes,
  auto-commit tracker changes on idle
- **Skill** (`opencode/SKILL.md`) — inline agent instructions: type
  selection guide, workflows, command reference

### Install

```bash
./opencode/install.sh
```

Or manually:

```bash
# Skill (required for agent guidance)
ln -sfn "$(pwd)/opencode" ~/.opencode/skills/project-tracker

# Plugin (required for automation)
cp opencode/plugin/project-tracker.js .opencode/plugins/
```

Restart OpenCode to load the extension. See [`opencode/SKILL.md`](opencode/SKILL.md) for workflow docs.

---

## Pi version

Location: [`pi/`](pi/) — extension + skill

### Layers

- **Extension** (`pi/index.ts`) — lifecycle hooks via `ExtensionAPI`:
  `session_start` rebuild/validate, `tool_call` affects prompts,
  `agent_settled` auto-commit
- **Skill** (`pi/SKILL.md`) — agent instructions: type selection guide,
  workflows, command reference

### Install

```bash
./pi/install.sh
```

This symlinks `SKILL.md` to `~/.pi/agent/skills/project-tracker/` and adds
the extension path to `~/.pi/agent/settings.json`.

Then add the AGENTS.md block to your project:

```bash
cat >> AGENTS.md << 'TRACKER_EOF'

## Required skill: project-tracker

This project uses a file-based project knowledge graph in tracker/.
- Before editing: search for related entries (`tracker search <topic>`)
- After editing: update entries and rebuild (`tracker update <id> --status ... --note "..."`, `tracker rebuild && tracker validate`)
TRACKER_EOF
```

Restart pi to load the extension. See [`pi/SKILL.md`](pi/SKILL.md) for workflow docs.

---

## Usage

1. **Initialize** — `cd my-project && tracker init` (scaffolds tracker/)
2. **Create entries** — `tracker new bug "..." --description "..."`
3. **Update entries** — `tracker update <id> --status DONE --note "..."`
4. **Rebuild graph** — `tracker rebuild && tracker validate`

Entry types: `bug`, `feature`, `adr`, `task`, `epic`, `doc`

Auto-rebuild and auto-commit run on session start, file writes, and idle.

Full workflow reference: [`opencode/SKILL.md`](opencode/SKILL.md) · [`pi/SKILL.md`](pi/SKILL.md)
