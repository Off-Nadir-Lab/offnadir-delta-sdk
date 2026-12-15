"""The shipped examples must type-check against this SDK (OFF-293).

The examples are published as-is to the public examples repo. A call the SDK no longer
accepts, or a union the example does not narrow (``analyst()`` returning
``AnalystJobPending`` on a long run), fails only when a reader runs it — so check here.
"""

import os
from pathlib import Path

import pytest

mypy_api = pytest.importorskip("mypy.api")

PACKAGE = Path(__file__).resolve().parent.parent
EXAMPLES = PACKAGE / "examples"


def test_examples_type_check() -> None:
    files = sorted(str(p) for p in EXAMPLES.glob("*.py"))
    assert files, "no examples found"
    stdout, stderr, status = mypy_api.run(
        [
            "--config-file",
            str(PACKAGE / "pyproject.toml"),
            "--cache-dir",
            os.devnull,
            "--no-error-summary",
            *files,
        ]
    )
    assert status == 0, stdout + stderr
