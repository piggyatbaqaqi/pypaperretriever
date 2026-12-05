"""Tests for build_deb.sh's version: a build counter as the Debian revision.

The .deb version used to be the wheel version alone (1.0.1.post7), so
rebuilding without bumping pyproject.toml gave a second, different .deb
with the same version: dpkg treats it as already installed, and nothing
records which build is on production.  skol's own build scripts keep a
``.build-number`` counter (skol Trello #506, 2026-12-04).

Here the counter becomes the Debian revision: the .deb is
``<wheel version>-<build number>`` (1.0.1.post7-1), so the wheel and the
.deb's upstream version stay in sync, and dpkg orders every rebuild after
the last (``1.0.1.post7-1`` > ``1.0.1.post7``, which skol-django's
``python3-pypaperretriever-skol (>= 1.0.1.post7)`` still accepts).

These read the script's text: running it would build a wheel, call fpm
and bump the counter.

Run with: python -m pytest tests/test_build_deb.py -v
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "build_deb.sh"
XFAIL = pytest.mark.xfail(strict=True,
                          reason="build_deb.sh has no build counter yet")


def _code() -> str:
    """The script without comment lines."""
    return "\n".join(line for line in SCRIPT.read_text().splitlines()
                     if not line.lstrip().startswith("#"))


def _fpm_call() -> str:
    match = re.search(r"^fpm\b.*?(?<!\\)\n", SCRIPT.read_text(),
                      flags=re.M | re.S)
    assert match, "no fpm call in build_deb.sh"
    return match.group(0)


@XFAIL
def test_the_counter_file_is_tracked() -> None:
    """Seeded at 0 so the first counted build is -1; committed with
    each build, as skol's are."""
    counter = ROOT / ".build-number"
    assert counter.read_text().strip().isdigit()
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", ".build-number"],
        cwd=ROOT, capture_output=True)
    assert tracked.returncode == 0


@XFAIL
def test_the_counter_is_read_incremented_and_written() -> None:
    code = _code()
    assert re.search(r'BUILD_NUMBER_FILE="\.build-number"', code)
    assert re.search(r"BUILD_NUMBER=\$\(\(\s*BUILD_NUMBER \+ 1\s*\)\)",
                     code)
    assert re.search(r'echo "\$BUILD_NUMBER" > "\$BUILD_NUMBER_FILE"',
                     code)


@XFAIL
def test_the_deb_version_carries_the_revision() -> None:
    assert re.search(r'DEB_VERSION="\$\{VERSION\}-\$\{BUILD_NUMBER\}"',
                     _code())
    assert re.search(r'--version\s+"\$DEB_VERSION"', _fpm_call())


@XFAIL
def test_the_deb_file_is_named_by_the_deb_version() -> None:
    assert re.search(
        r'DEB="deb_dist/\$\{PACKAGE\}_\$\{DEB_VERSION\}_all\.deb"',
        _code())


def test_the_wheel_keeps_the_pyproject_version() -> None:
    """No revision in the wheel: it is what pip installs."""
    assert re.search(
        r'WHEEL="pypaperretriever-\$\{VERSION\}-py3-none-any\.whl"',
        _code())


@XFAIL
def test_the_counter_is_bumped_only_after_the_clean_tree_check() -> None:
    """A refused build (uncommitted code) must not use up a number."""
    code = _code()
    assert code.index("git status --porcelain") < code.index(
        '> "$BUILD_NUMBER_FILE"')


@pytest.mark.skipif(shutil.which("dpkg") is None, reason="needs dpkg")
def test_dpkg_orders_a_revision_after_the_bare_version() -> None:
    newer = subprocess.run(["dpkg", "--compare-versions", "1.0.1.post7-1",
                            "gt", "1.0.1.post7"])
    assert newer.returncode == 0
