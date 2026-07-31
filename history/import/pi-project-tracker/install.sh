#!/usr/bin/env bash
set -euo pipefail

# Bootstraps the `tracker` CLI (project-tracker-graph) that pi-project-tracker
# depends on. The pi extension is just lifecycle hooks — without this Python CLI
# on PATH it does nothing.

PY="python3"

echo "=== Installing tracker CLI (project-tracker-graph) ==="

if ! "$PY" -c "import yaml, ulid" 2>/dev/null; then
  echo "Installing Python deps (pyyaml, python-ulid)..."
  "$PY" -m pip install pyyaml python-ulid
fi

GRAPH_DIR="${PROJECT_TRACKER_GRAPH_DIR:-$HOME/Projects/project-tracker-graph}"
if [ ! -d "$GRAPH_DIR" ]; then
  echo "Cloning project-tracker-graph to $GRAPH_DIR..."
  mkdir -p "$(dirname "$GRAPH_DIR")"
  git clone git@github.com:riasat-mahbub/project-tracker-graph.git "$GRAPH_DIR"
fi

echo "Installing project-tracker-graph (pip install -e)..."
"$PY" -m pip install -e "$GRAPH_DIR"

if ! command -v tracker >/dev/null 2>&1; then
  echo "WARN: 'tracker' not found on PATH after install. Ensure ~/.local/bin (or the script's bin dir) is on your PATH."
  exit 1
fi

echo "✓ tracker CLI ready:"
tracker --help >/dev/null 2>&1 && echo "  tracker --help OK"
