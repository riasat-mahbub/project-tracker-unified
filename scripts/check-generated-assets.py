#!/usr/bin/env python3
"""Verify the standalone CLI asset matches the canonical OpenCode plugin."""

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "packages" / "opencode" / "plugin" / "project-tracker.js"
GENERATED = ROOT / "packages" / "graph" / "assets" / "project-tracker.js"


def main() -> int:
    if not CANONICAL.exists() or not GENERATED.exists():
        print("missing canonical or generated plugin asset", file=sys.stderr)
        return 1
    if CANONICAL.read_bytes() != GENERATED.read_bytes():
        print(
            "plugin asset drift: packages/graph/assets/project-tracker.js "
            "must match packages/opencode/plugin/project-tracker.js",
            file=sys.stderr,
        )
        return 1
    print("generated OpenCode plugin asset is in sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
