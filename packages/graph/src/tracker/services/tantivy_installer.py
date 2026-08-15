"""Lazy installer for the bundled tantivy wheel.

Runs only during `tracker init`. If tantivy is already importable (PyPI install
on glibc/macOS/Windows, or pre-installed), this is a no-op. Otherwise, looks
for a matching bundled wheel in `src/tracker/_bundled/tantivy-wheels/` and
installs it into the active Python environment.

Safety:
- Only mutates a venv (`sys.prefix != sys.base_prefix`). System Python
  installations get a loud error directing the user to set up a venv first.
- File lock with age timeout (5 minutes): prevents deadlock from crashed
  concurrent installs.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path


BUNDLED_DIR = Path(__file__).parent.parent / "_bundled" / "tantivy-wheels"
LOCK_FILE = BUNDLED_DIR / ".install.lock"
LOCK_TIMEOUT_SECONDS = 300
LOCK_POLL_INTERVAL = 1.0


def _is_venv() -> bool:
    """Return True if running inside a Python virtual environment."""
    return sys.prefix != sys.base_prefix


def _python_tag() -> str:
    """Return the Python tag (cp310, cp311, ...) for sys.version_info."""
    return f"cp{sys.version_info.major}{sys.version_info.minor}"


def find_bundled_wheel() -> Path | None:
    """Return the path of a bundled wheel matching this Python version, or None."""
    if not BUNDLED_DIR.is_dir():
        return None
    tag = _python_tag()
    for whl in sorted(BUNDLED_DIR.glob("tantivy-*.whl")):
        # Wheel filenames: tantivy-0.26.0-cp310-cp310-linux_x86_64.whl
        parts = whl.stem.split("-")
        if len(parts) >= 2 and parts[1] == tag:
            return whl
    return None


def read_manifest_version() -> str | None:
    """Return the tantivy version recorded in MANIFEST.json, or None."""
    manifest = BUNDLED_DIR / "MANIFEST.json"
    if not manifest.is_file():
        return None
    try:
        data = json.loads(manifest.read_text())
        return data.get("tantivy_version")
    except (OSError, json.JSONDecodeError):
        return None


def _lock_path_age_seconds() -> float | None:
    """Return the age in seconds of the install lock file, or None if absent."""
    try:
        mtime = LOCK_FILE.stat().st_mtime
    except FileNotFoundError:
        return None
    return time.time() - mtime


@contextmanager
def acquire_install_lock():
    """Acquire the bundled-install lock with age timeout.

    If the lock is held and is younger than LOCK_TIMEOUT_SECONDS, waits.
    If the lock is older than the timeout, takes it over (assumes the prior
    installer crashed).
    """
    BUNDLED_DIR.mkdir(parents=True, exist_ok=True)
    waited = 0.0
    while True:
        age = _lock_path_age_seconds()
        if age is None:
            try:
                LOCK_FILE.touch()
                LOCK_FILE.write_text(
                    f"pid={os.getpid()}\nstarted={time.time()}\n", encoding="utf-8"
                )
                try:
                    yield
                finally:
                    try:
                        LOCK_FILE.unlink()
                    except FileNotFoundError:
                        pass
                return
            except FileExistsError:
                age = 0.0
        if age >= LOCK_TIMEOUT_SECONDS:
            # Stale lock — take it over.
            try:
                LOCK_FILE.unlink()
            except FileNotFoundError:
                pass
            continue
        time.sleep(LOCK_POLL_INTERVAL)
        waited += LOCK_POLL_INTERVAL
        if waited >= LOCK_TIMEOUT_SECONDS + 60:
            raise TimeoutError(
                f"bundled tantivy install lock held for > {LOCK_TIMEOUT_SECONDS}s; aborting"
            )


def _install_bundled_wheel(wheel_path: Path) -> bool:
    """Run pip install for a bundled wheel. Returns True on success."""
    cmd = [
        sys.executable, "-m", "pip", "install",
        str(wheel_path), "--no-deps", "--no-index", "--quiet",
    ]
    try:
        result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    except OSError as e:
        print(f"error: failed to launch pip: {e}", file=sys.stderr)
        return False
    if result.returncode != 0:
        print(
            f"error: pip install failed for {wheel_path.name}: {result.stderr.strip()}",
            file=sys.stderr,
        )
        return False
    return True


def ensure_tantivy(verbose: bool = True) -> bool:
    """Ensure tantivy is importable. Installs bundled wheel if needed.

    Returns True if tantivy is importable at exit (already installed or just
    installed by this call). Returns False if installation was refused or
    failed.
    """
    try:
        import tantivy  # noqa: F401
        return True
    except ImportError:
        pass

    if not _is_venv():
        print(
            "error: tantivy not importable and not running in a virtual environment.\n"
            "       bundled wheel install refuses to mutate system Python.\n"
            "       set up a venv first: `python -m venv .venv && source .venv/bin/activate && pip install project-tracker-graph`",
            file=sys.stderr,
        )
        return False

    wheel = find_bundled_wheel()
    if wheel is None:
        if verbose:
            print(
                f"warning: no bundled tantivy wheel matches {_python_tag()} on this platform; "
                f"tantivy remains unavailable",
                file=sys.stderr,
            )
        return False

    with acquire_install_lock():
        try:
            import tantivy  # noqa: F401
            return True
        except ImportError:
            pass
        if verbose:
            print(f"installing bundled tantivy wheel: {wheel.name}", file=sys.stderr)
        if not _install_bundled_wheel(wheel):
            return False

    try:
        import tantivy  # noqa: F401
        if verbose:
            print(f"tantivy installed successfully from {wheel.name}", file=sys.stderr)
        return True
    except ImportError:
        print(
            f"error: bundled wheel {wheel.name} installed but `import tantivy` still fails",
            file=sys.stderr,
        )
        return False
