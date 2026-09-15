#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

"$SCRIPT_DIR/packages/opencode/install.sh"
"$SCRIPT_DIR/packages/pi/install.sh"
