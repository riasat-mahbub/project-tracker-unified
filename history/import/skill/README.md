# project-tracker-skill

An OpenCode **plugin + skill** for maintaining a file-based project
knowledge graph. Every bug, feature, decision (ADR), task, and epic lives
as a Markdown file with YAML frontmatter. A `tracker rebuild` generates
dashboards, a JSON adjacency graph, and automatic backlinks.

It works in two layers:
- **Plugin** — lifecycle hooks: auto-rebuild on session start, `affects`
  prompts before file writes, auto-commit tracker changes on idle
- **Skill** — inline agent instructions: type selection guide, workflows
  for creating/updating/closing entries, command reference

**The `tracker` CLI tool is a required dependency. Neither layer can run
without it.**

## Install the CLI tool

```bash
git clone git@github.com:riasat-mahbub/project-tracker-graph.git ~/Projects/project-tracker-graph
pip install -e ~/Projects/project-tracker-graph
```

Verify:

    tracker --help

## Install the plugin

### Per-project (recommended — via `tracker init`)

Run `tracker init` in your project. It automatically deploys the plugin
into `.opencode/plugins/project-tracker.js`.

    cd my-project && tracker init

The plugin auto-loads on every OpenCode session.

### Per-project (manual — via `opencode.json`)

Add to your project's `opencode.json`:

```json
{
  "plugin": ["./path/to/project-tracker-skill"]
}
```

### Global (via npm local install)

```bash
cd /path/to/project-tracker-skill && npm link
```

Then add to `~/.config/opencode/opencode.json`:

```json
{
  "plugin": ["project-tracker-skill"]
}
```

## Install the skill (optional)

The skill provides agent instructions (type selection, workflows). Install
alongside the plugin for the full experience:

```bash
ln -sfn $(pwd) ~/.opencode/skills/project-tracker
```

Restart your agent session to discover the skill.

## Usage

See [SKILL.md](SKILL.md) for workflows, type selection guide, and command reference.
