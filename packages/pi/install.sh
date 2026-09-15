#!/usr/bin/env bash
set -euo pipefail

# Bootstraps the `tracker` CLI (project-tracker-graph) that pi-project-tracker
# depends on. The pi extension is just lifecycle hooks — without this Python CLI
# on PATH it does nothing.

PY="python3"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
GRAPH_DIR="${PROJECT_TRACKER_GRAPH_DIR:-$REPO_ROOT/packages/graph}"
if [ ! -f "$GRAPH_DIR/pyproject.toml" ]; then
  GRAPH_DIR="${PROJECT_TRACKER_GRAPH_DIR:-$HOME/Projects/project-tracker-graph}"
fi

# Detect an externally-managed Python (PEP 668: Debian/Ubuntu 23.04+ refuse
# bare pip installs). Prefer a venv in the graph dir; fall back to --user.
if "$PY" -m pip --version >/dev/null 2>&1; then
  if "$PY" -m pip install --dry-run pyyaml >/dev/null 2>&1; then
    PIP_ARGS=()
  elif "$PY" -m pip install --user --dry-run pyyaml >/dev/null 2>&1; then
    PIP_ARGS=(--user)
  else
    VENV_DIR="${PROJECT_TRACKER_VENV_DIR:-$GRAPH_DIR/.venv}"
    echo "PEP 668 environment detected — creating venv at $VENV_DIR"
    "$PY" -m venv "$VENV_DIR"
    # shellcheck disable=SC1091
    source "$VENV_DIR/bin/activate"
    PIP_ARGS=()
  fi
else
  PIP_ARGS=()
fi

echo "=== Installing tracker CLI (project-tracker-graph) ==="

if ! "$PY" -c "import yaml, ulid" 2>/dev/null; then
  echo "Installing Python deps (pyyaml, python-ulid)..."
  "$PY" -m pip install "${PIP_ARGS[@]}" pyyaml python-ulid
fi

if [ ! -d "$GRAPH_DIR" ]; then
  echo "Cloning project-tracker-graph to $GRAPH_DIR..."
  mkdir -p "$(dirname "$GRAPH_DIR")"
  if ! git clone git@github.com:riasat-mahbub/project-tracker-graph.git "$GRAPH_DIR" 2>/dev/null; then
    echo "SSH clone failed — falling back to HTTPS..."
    git clone https://github.com/riasat-mahbub/project-tracker-graph.git "$GRAPH_DIR"
  fi
fi

echo "Installing project-tracker-graph (pip install -e)..."
"$PY" -m pip install "${PIP_ARGS[@]}" -e "$GRAPH_DIR"

# The check must reflect the PARENT shell, not this subshell: with a PEP 668
# venv the activation above puts $VENV_DIR/bin on PATH here, so `command -v
# tracker` succeeds — but when this subshell exits the venv is gone and the
# hooks silently no-op. Detect that case and tell the user how to fix PATH.
if [ -n "${VENV_DIR:-}" ] && [ -x "$VENV_DIR/bin/tracker" ]; then
  case ":$PATH:" in
    *":$VENV_DIR/bin:"*)
      # Only reachable if the user sourced the venv outside — genuinely on PATH.
      ;;
    *)
      echo "WARN: tracker was installed into the venv at $VENV_DIR/bin/tracker,"
      echo "      but that directory is NOT on your persistent PATH (the venv"
      echo "      activation dies with this install subshell)."
      echo "      Add it to your shell profile, e.g.:"
      echo "        echo 'export PATH=\"$VENV_DIR/bin:\$PATH\"' >> ~/.bashrc"
      echo "      or install with a non-venv pip (--user) so the CLI lands in"
      echo "      ~/.local/bin instead."
      exit 1
      ;;
  esac
fi

if ! command -v tracker >/dev/null 2>&1; then
  echo "WARN: 'tracker' not found on PATH after install. Ensure ~/.local/bin (or the script's bin dir) is on your PATH."
  exit 1
fi

echo "✓ tracker CLI ready:"
tracker --help >/dev/null 2>&1 && echo "  tracker --help OK"
