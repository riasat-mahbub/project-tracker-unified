"""Tests for the bundled tantivy wheel installer (Phase 3)."""
from __future__ import annotations

import json
import os
import re
import threading
import time
import tomllib
from pathlib import Path

import pytest
from packaging.version import Version


BUNDLED_DIR = Path(__file__).parent.parent / "src" / "tracker" / "_bundled" / "tantivy-wheels"


def test_manifest_matches_pyproject_pin() -> None:
    """MANIFEST.json tantivy_version satisfies pyproject.toml pin."""
    manifest = json.loads((BUNDLED_DIR / "MANIFEST.json").read_text())
    bundled_version = manifest["tantivy_version"]
    pin = manifest["pyproject_pin"]
    m = re.match(r"^tantivy>=(?P<lo>\d+\.\d+),<(?P<hi>\d+\.\d+)$", pin)
    assert m, f"unexpected pin format: {pin}"
    lo, hi = m.group("lo"), m.group("hi")
    assert Version(lo) <= Version(bundled_version) < Version(hi), (
        f"bundled version {bundled_version} not in range [{lo}, {hi})"
    )


def test_bundled_wheels_present() -> None:
    """At least one bundled wheel exists, each > 1MB."""
    wheels = list(BUNDLED_DIR.glob("tantivy-*.whl"))
    assert wheels, "no bundled wheels found"
    for whl in wheels:
        size_mb = whl.stat().st_size / (1024 * 1024)
        assert size_mb > 1.0, f"wheel {whl.name} suspiciously small: {size_mb:.2f}MB"


def test_license_file_present() -> None:
    """LICENSE file present and contains MIT attribution."""
    license_text = (BUNDLED_DIR / "LICENSE").read_text()
    assert "MIT" in license_text
    assert "Permission is hereby granted" in license_text


def test_pyproject_includes_tantivy_dependency() -> None:
    """pyproject.toml declares tantivy as a hard dependency."""
    pyproject_path = Path(__file__).parent.parent / "pyproject.toml"
    data = tomllib.loads(pyproject_path.read_text())
    deps = data["project"]["dependencies"]
    assert any(d.startswith("tantivy") for d in deps), f"tantivy not in deps: {deps}"


def test_pyproject_includes_package_data_for_bundled_wheels() -> None:
    """pyproject.toml setuptools.package-data declares the bundled wheels."""
    pyproject_path = Path(__file__).parent.parent / "pyproject.toml"
    data = tomllib.loads(pyproject_path.read_text())
    package_data = data["tool"]["setuptools"]["package-data"]["tracker"]
    assert any("_bundled/tantivy-wheels/" in entry for entry in package_data), (
        f"bundled wheels not declared in package-data: {package_data}"
    )


def test_find_bundled_wheel_matches_python_version() -> None:
    """find_bundled_wheel returns the wheel for the current Python minor."""
    from tracker.services import tantivy_installer
    wheel = tantivy_installer.find_bundled_wheel()
    if wheel is None:
        pytest.skip("no bundled wheels available on this platform/python")
    tag = tantivy_installer._python_tag()
    assert f"-{tag}-" in wheel.name, f"wheel {wheel.name} does not match python tag {tag}"


def test_find_bundled_wheel_returns_none_for_unavailable_python(monkeypatch) -> None:
    """find_bundled_wheel returns None when sys.version_info is mocked high."""
    from tracker.services import tantivy_installer

    class FakeVersion:
        major = 3
        minor = 99

    monkeypatch.setattr(tantivy_installer.sys, "version_info", FakeVersion)
    assert tantivy_installer.find_bundled_wheel() is None


def test_ensure_tantivy_idempotent_when_importable() -> None:
    """ensure_tantivy returns True immediately when tantivy is importable."""
    from tracker.services.tantivy_installer import ensure_tantivy
    assert ensure_tantivy(verbose=False) is True


def test_is_venv_recognizes_venv_state(monkeypatch) -> None:
    """_is_venv returns True when prefixes differ, False when they match."""
    from tracker.services import tantivy_installer

    base, prefix = tantivy_installer.sys.base_prefix, tantivy_installer.sys.prefix
    try:
        monkeypatch.setattr(tantivy_installer.sys, "prefix", "/custom/venv")
        monkeypatch.setattr(tantivy_installer.sys, "base_prefix", "/usr")
        assert tantivy_installer._is_venv() is True

        monkeypatch.setattr(tantivy_installer.sys, "prefix", tantivy_installer.sys.base_prefix)
        assert tantivy_installer._is_venv() is False
    finally:
        monkeypatch.setattr(tantivy_installer.sys, "prefix", prefix)
        monkeypatch.setattr(tantivy_installer.sys, "base_prefix", base)


def test_install_lock_age_timeout_takes_over_stale_lock(monkeypatch, tmp_path: Path) -> None:
    """acquire_install_lock takes over a stale lock (> LOCK_TIMEOUT_SECONDS old)."""
    from tracker.services import tantivy_installer

    bundled = tmp_path / "bundled"
    bundled.mkdir()
    monkeypatch.setattr(tantivy_installer, "BUNDLED_DIR", bundled)
    monkeypatch.setattr(tantivy_installer, "LOCK_FILE", bundled / ".install.lock")
    monkeypatch.setattr(tantivy_installer, "LOCK_TIMEOUT_SECONDS", 5)

    lock = bundled / ".install.lock"
    lock.touch()
    old_time = time.time() - 1000
    os.utime(lock, (old_time, old_time))

    with tantivy_installer.acquire_install_lock():
        assert lock.exists()
    assert not lock.exists()


def test_install_lock_blocks_concurrent_acquire(monkeypatch, tmp_path: Path) -> None:
    """acquire_install_lock serializes concurrent installers."""
    from tracker.services import tantivy_installer

    bundled = tmp_path / "bundled"
    bundled.mkdir()
    monkeypatch.setattr(tantivy_installer, "BUNDLED_DIR", bundled)
    monkeypatch.setattr(tantivy_installer, "LOCK_FILE", bundled / ".install.lock")
    monkeypatch.setattr(tantivy_installer, "LOCK_POLL_INTERVAL", 0.05)
    monkeypatch.setattr(tantivy_installer, "LOCK_TIMEOUT_SECONDS", 30)

    results: list[str] = []

    def worker(name: str, hold: float) -> None:
        with tantivy_installer.acquire_install_lock():
            results.append(f"{name}-enter")
            time.sleep(hold)
            results.append(f"{name}-exit")

    t1 = threading.Thread(target=worker, args=("A", 0.3))
    t1.start()
    t2 = threading.Thread(target=worker, args=("B", 0.05))
    time.sleep(0.1)
    t2.start()
    t1.join()
    t2.join()
    assert results.index("A-enter") < results.index("B-enter")
    assert results.index("B-enter") > results.index("A-exit")


def test_read_manifest_version() -> None:
    """read_manifest_version returns the bundled tantivy version."""
    from tracker.services.tantivy_installer import read_manifest_version
    assert read_manifest_version() == "0.26.0"
