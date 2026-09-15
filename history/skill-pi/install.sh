#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SETTINGS_FILE="$HOME/.pi/agent/settings.json"

echo "==> Installing project-tracker extension for pi ..."

# The project-tracker skill lives at ~/.agents/skills/project-tracker (installed
# by opencode/install.sh, since ~/.opencode/skills -> ~/.agents/skills).
# Pi discovers skills from ~/.agents/skills/ by default (agentskills.io standard),
# so there is no need for a separate Pi-specific symlink. The single shared
# SKILL.md is format-neutral and works for both agents.

# Add to pi settings.json so the extension loads
PACKAGE_PATH="$(realpath "$SCRIPT_DIR")"
if [ -f "$SETTINGS_FILE" ]; then
  if grep -qF "$PACKAGE_PATH" "$SETTINGS_FILE" 2>/dev/null; then
    echo "  Extension already in settings.json"
  else
    node -e "
      const fs = require('fs');
      const s = JSON.parse(fs.readFileSync('$SETTINGS_FILE','utf-8'));
      s.packages = s.packages || [];
      if (!s.packages.includes('$PACKAGE_PATH')) s.packages.push('$PACKAGE_PATH');
      fs.writeFileSync('$SETTINGS_FILE', JSON.stringify(s, null, 2) + '\n');
    "
    echo "  Added package to settings.json"
  fi
else
  mkdir -p "$(dirname "$SETTINGS_FILE")"
  printf '{\n  "packages": ["%s"]\n}\n' "$PACKAGE_PATH" > "$SETTINGS_FILE"
  echo "  Created settings.json with package"
fi

# Ensure the shared skill symlink exists (relies on opencode installer)
SKILL_SYMLINK="$HOME/.opencode/skills/project-tracker"
AGENTS_LINK="$HOME/.agents/skills/project-tracker"
if [ ! -L "$SKILL_SYMLINK" ] && [ ! -d "$AGENTS_LINK" ]; then
  echo ""
  echo "  WARNING: project-tracker skill not found in ~/.agents/skills/."
  echo "  Run 'opencode/install.sh' first to install the shared skill."
fi

echo ""
echo "==> Done. Restart pi to load the extension."
echo ""
echo "    The skill is auto-discovered from ~/.agents/skills/project-tracker."
echo "    Run opencode/install.sh if it is not yet installed."
echo ""
echo "    Also add the AGENTS.md block to your project:"
echo "      cat >> AGENTS.md << 'TRACKER_EOF'"
echo ""
echo "    ## Required skill: project-tracker"
echo ""
echo "    This project uses a file-based project knowledge graph in tracker/."
echo "    - Before editing: search for related entries (\`tracker search <topic>\`)"
echo "    - After editing: update entries and rebuild (\`tracker update <id> --status ... --note \"...\"\`, \`tracker rebuild && tracker validate\`)"
echo "    TRACKER_EOF"
