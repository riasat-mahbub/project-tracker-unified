#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_NAME="project-tracker"
SKILL_TARGET="$HOME/.opencode/skills/$SKILL_NAME"
STALE_AGENTS_LINK="$HOME/.agents/skills/$SKILL_NAME"

echo "==> Installing $SKILL_NAME skill for OpenCode ..."

# 0. Clean up stale ~/.agents/skills/project-tracker from pre-restructure layout
#    OpenCode and Pi use incompatible SKILL.md frontmatter, so they must live in
#    separate platform-specific directories (not the shared ~/.agents/skills/).
if [ -L "$STALE_AGENTS_LINK" ] || [ -f "$STALE_AGENTS_LINK" ]; then
  echo "  Removing stale $STALE_AGENTS_LINK (shared ~/.agents/ is not used; "
  echo "           installers place skills in platform-specific directories)"
  rm -f "$STALE_AGENTS_LINK"
fi

# 1. Symlink the skill directory so OpenCode discovers SKILL.md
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
  echo "    cp opencode/plugin/project-tracker.js .opencode/plugins/"
fi

echo ""
echo "==> Done. Restart your OpenCode session to load the skill."
