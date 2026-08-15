"""Tests for the bundled tantivy wheel install (Phase 1)."""
from __future__ import annotations

import json
import re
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
