#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_NAME="project-tracker"
SKILL_TARGET="$HOME/.pi/agent/skills/$SKILL_NAME/SKILL.md"
SETTINGS_FILE="$HOME/.pi/agent/settings.json"

echo "==> Installing $SKILL_NAME extension + skill for pi ..."

# Pi discovers skills from ~/.pi/agent/skills/ (not ~/.agents/skills/).
# The shared ~/.agents/skills/ directory is used by the OpenCode version
# (via ~/.opencode/skills -> ~/.agents/skills). Both coexist without conflict
# because each tool only scans its own platform-specific skill directory.

# Symlink SKILL.md so pi discovers it as a skill
mkdir -p "$HOME/.pi/agent/skills/$SKILL_NAME"
ln -sf "$SCRIPT_DIR/SKILL.md" "$SKILL_TARGET"
echo "  Symlinked SKILL.md => $SKILL_TARGET"

# 2. Add to pi settings.json so the extension loads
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

echo ""
echo "==> Done. Restart pi to load the extension and skill."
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
