#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_NAME="project-tracker"
SKILL_TARGET="$HOME/.pi/agent/skills/$SKILL_NAME/SKILL.md"
STALE_AGENTS_LINK="$HOME/.agents/skills/$SKILL_NAME"
SETTINGS_FILE="$HOME/.pi/agent/settings.json"

echo "==> Installing $SKILL_NAME extension + skill for pi ..."

# 0. Clean up stale ~/.agents/skills/project-tracker from pre-restructure layout
#    OpenCode and Pi use incompatible SKILL.md frontmatter, so they must live in
#    separate platform-specific directories (not the shared ~/.agents/skills/).
if [ -L "$STALE_AGENTS_LINK" ] || [ -f "$STALE_AGENTS_LINK" ]; then
  echo "  Removing stale $STALE_AGENTS_LINK (shared ~/.agents/ is not used; "
  echo "           installers place skills in platform-specific directories)"
  rm -f "$STALE_AGENTS_LINK"
fi

# 1. Symlink SKILL.md so pi discovers it as a skill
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
