#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_NAME="project-tracker"
SKILL_TARGET="$HOME/.opencode/skills/$SKILL_NAME"

echo "==> Installing $SKILL_NAME skill for OpenCode ..."

# Note: ~/.opencode/skills is typically a symlink to ~/.agents/skills/,
# so the symlink created below also appears in ~/.agents/skills/. This is
# intentional — both agentskills.io-compatible tools resolve skills from
# ~/.agents/skills/. The Pi extension in this monorepo uses the same skill.

# Symlink the skill directory so OpenCode discovers SKILL.md
mkdir -p "$HOME/.opencode/skills"
if [ -L "$SKILL_TARGET" ] || [ ! -e "$SKILL_TARGET" ]; then
  ln -sfn "$SCRIPT_DIR" "$SKILL_TARGET"
  echo "  Symlinked skill => $SKILL_TARGET"
else
  echo "  WARNING: $SKILL_TARGET already exists (not a symlink). Skipping."
fi

# 2. Deploy plugin to the current project (optional, opt-in)
if [ -d ".opencode/plugins" ]; then
  echo "  Project .opencode/plugins/ found."
  read -rp "  Deploy plugin to .opencode/plugins/? [y/N] " REPLY
  if [[ "$REPLY" =~ ^[Yy]$ ]]; then
    cp "$SCRIPT_DIR/plugin/project-tracker.js" ".opencode/plugins/"
    echo "  Plugin deployed."
  fi
else
  echo ""
  echo "  To deploy the plugin to your project later, run:"
  echo "    cp $SCRIPT_DIR/plugin/project-tracker.js .opencode/plugins/"
fi

echo ""
echo "==> Done. Restart your OpenCode session to load the skill."
