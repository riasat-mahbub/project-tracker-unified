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

### Single shared skill — how it works

Both agents share a **single** `project-tracker` skill entry. No separate
Pi-specific skill file is needed.

- `~/.opencode/skills` → `~/.agents/skills/` (agentskills.io standard dir)
- `opencode/install.sh` creates `~/.opencode/skills/project-tracker` → `opencode/`
- Pi discovers skills from `~/.agents/skills/` by default, so it finds the
  same entry. The `SKILL.md` frontmatter is format-neutral — `runAs: inline`
  is ignored by Pi.
- The Pi extension (`pi/index.ts`) provides only lifecycle hooks; no
  Pi-specific skill file is loaded, so there is no name collision.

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

Location: [`pi/`](pi/) — extension only (skill is shared)

### Layers

- **Extension** (`pi/index.ts`) — lifecycle hooks via `ExtensionAPI`:
  `session_start` rebuild/validate, `tool_call` affects prompts,
  `agent_settled` auto-commit
- **Skill** — uses the shared entry at `~/.agents/skills/project-tracker`
  (installed by `opencode/install.sh`). No separate Pi skill file.

### Install

1. Install the shared skill first:
   ```bash
   ./opencode/install.sh
   ```
2. Install the Pi extension:
   ```bash
   ./pi/install.sh
   ```

`pi/install.sh` adds the extension path to `~/.pi/agent/settings.json`.

Then add the AGENTS.md block to your project:

```bash
cat >> AGENTS.md << 'TRACKER_EOF'

## Required skill: project-tracker

This project uses a file-based project knowledge graph in tracker/.
- Before editing: search for related entries (`tracker search <topic>`)
- After editing: update entries and rebuild (`tracker update <id> --status ... --note "..."`, `tracker rebuild && tracker validate`)
TRACKER_EOF
```

Restart pi to load the extension. The skill is auto-discovered from
`~/.agents/skills/project-tracker/`. See [`opencode/SKILL.md`](opencode/SKILL.md)
for workflow docs.

---

## Usage

1. **Initialize** — `cd my-project && tracker init` (scaffolds tracker/)
2. **Create entries** — `tracker new bug "..." --description "..."`
3. **Update entries** — `tracker update <id> --status DONE --note "..."`
4. **Rebuild graph** — `tracker rebuild && tracker validate`

Entry types: `bug`, `feature`, `adr`, `task`, `epic`, `doc`

Auto-rebuild and auto-commit run on session start, file writes, and idle.

Full workflow reference: [`opencode/SKILL.md`](opencode/SKILL.md) (shared by both agents)
