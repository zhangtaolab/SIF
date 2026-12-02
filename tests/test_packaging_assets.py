"""Static guards: no GGUF weights are shipped or committed (CTR-03).

The LFM3 GGUF is an optional, user-supplied experiment arm. It must never be
packaged into the wheel/sdist, copied under ``src/sif``, or committed to the
repository, so these guards fail the suite if any of those boundaries is
crossed. They inspect only tracked files, so a user's local model directory
outside the repository cannot affect them.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_no_gguf_files_under_src() -> None:
    """No model weights live under the package source tree."""
    gguf = sorted(
        str(path.relative_to(REPO_ROOT)) for path in (REPO_ROOT / "src/sif").rglob("*.gguf")
    )
    assert gguf == [], f"GGUF weights must not live under src/sif: {gguf}"


def test_pyproject_ships_no_gguf() -> None:
    """The build configuration must not declare or include any ``.gguf`` asset."""
    text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert ".gguf" not in text.lower(), "pyproject.toml must not reference .gguf assets"


def test_repo_root_has_no_committed_gguf() -> None:
    """No GGUF file is tracked; a local untracked model is out of scope."""
    if shutil.which("git") is None:
        pytest.skip("git not available")
    completed = subprocess.run(
        ["git", "ls-files", "--", "*.gguf"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert completed.stdout.strip() == "", (
        f"GGUF weights must never be committed: {completed.stdout.strip()}"
    )


def _search_algorithms_text() -> str:
    """Return the user-facing search docs with wrapping whitespace collapsed."""
    text = (REPO_ROOT / "docs/search-algorithms.md").read_text(encoding="utf-8")
    return " ".join(text.split())


def test_user_docs_state_the_lfm_license_terms() -> None:
    """CTR-03: the LFM license notice and revenue threshold are disclosed."""
    text = _search_algorithms_text()

    assert "LFM Open License v1.0" in text
    assert re.search(r"USD\s*10\s*million|\$10\s*M\b|10,000,000", text)
    assert "redistribution" in text.lower()
    assert "NOTICE" in text
    assert re.search(r"not bundled in the wheel or sdist|never downloaded", text)


def test_user_docs_document_the_vocabulary_guard_default_and_deviation() -> None:
    """ANC-05: the guard's default-off state and paper deviation are disclosed."""
    text = _search_algorithms_text()

    assert "SIF_ANCHOR_VOCAB_GUARD" in text
    assert "off by default" in text
    assert "deviation" in text.lower()
