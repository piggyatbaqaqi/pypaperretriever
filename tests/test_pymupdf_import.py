"""Importing the package writes nothing to stdout.

PyMuPDF prints a deprecation warning to stdout when it is imported under
its legacy name ``fitz``; that line corrupts the JSON any caller writes
to stdout (seen in skol's ocr_bakeoff_handcheck --format json).
"""

import subprocess
import sys

import pytest

_todo = pytest.mark.xfail(strict=True,
                          reason='import fitz -> import pymupdf: fix follows')


def _stdout_of_import(module: str) -> str:
    result = subprocess.run([sys.executable, '-c', f'import {module}'],
                            capture_output=True, text=True, check=True)
    return result.stdout


@_todo
@pytest.mark.parametrize('module', [
    'pypaperretriever',
    'pypaperretriever.paper_retriever',
    'pypaperretriever.image_extractor',
])
def test_import_writes_nothing_to_stdout(module: str) -> None:
    assert _stdout_of_import(module) == ''
