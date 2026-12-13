"""The PyMuPDF requirement is >=1.28,<3: skol moves to 2.2 (E6-1a-5)
while 1.28 installs keep working."""

import tomllib
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet

ROOT = Path(__file__).resolve().parent.parent


def _pymupdf(lines: list[str]) -> SpecifierSet:
    reqs = [Requirement(line) for line in lines]
    return next(r for r in reqs if r.name.lower() == 'pymupdf').specifier


def _pyproject() -> SpecifierSet:
    deps = tomllib.loads((ROOT / 'pyproject.toml').read_text())[
        'project']['dependencies']
    return _pymupdf(deps)


_PENDING = pytest.mark.xfail(strict=True,
                             reason='PyMuPDF still >=1.24.3,<2.0')


@pytest.mark.parametrize('version, allowed', [
    pytest.param('1.27.2', False, marks=_PENDING),
    ('1.28.0', True), ('1.28.2', True),
    pytest.param('2.2', True, marks=_PENDING),
    ('3.0', False)])
def test_pyproject_pymupdf_range(version: str, allowed: bool) -> None:
    assert _pyproject().contains(version) is allowed


def test_requirements_txt_matches_pyproject() -> None:
    lines = [line.split('#')[0].strip() for line in
             (ROOT / 'requirements.txt').read_text().splitlines()]
    assert _pymupdf([line for line in lines if line]) == _pyproject()
