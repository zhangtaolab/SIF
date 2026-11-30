"""Real-CLI smoke for the anchor arm (Phase 26, ANC-01/ANC-03/D-03/D-12).

These drive the actual ``cli`` entry point through ``CliRunner`` over a real
temporary BM25 index. No sibling test module is imported, so the file stands
alone in a red-derivation overlay. The ANCHOR route is pure BM25: it loads no
embedder and downloads no model.

The corpus has one strong match, two anchor-reachable notes, and one unrelated
document. ``machine learning`` derives rule anchors including
``statistical learning`` and ``机器学习``, so the anchored query widens recall
to those two notes while never fetching the unrelated one.
"""

from __future__ import annotations

import json
from collections.abc import Generator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from sif.cli.main import cli
from sif.config.settings import get_settings


_QUERY = "machine learning"
_STRONG = "ml.md"
_ANCHORED = ("stats.md", "zh.md")
_UNRELATED = "other.md"

# This module is imported by a red-derivation gate in an overlay that carries
# only this file beside the package, so it imports no sibling test module.


@pytest.fixture(autouse=True)
def _isolated_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[None, None, None]:
    """Isolate cached settings and keep the embedding cache in tmp_path."""
    monkeypatch.setenv("SIF_CACHE_DIR", str(tmp_path / "cache"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _write_corpus(root: Path) -> None:
    """Write the four-note probe corpus under ``root``."""
    root.mkdir(parents=True)
    (root / "ml.md").write_text("# ML\n\nmachine learning basics\n", encoding="utf-8")
    (root / "stats.md").write_text("# Stats\n\nstatistical learning notes\n", encoding="utf-8")
    (root / "zh.md").write_text("# 机器学习\n\n机器学习 入门\n", encoding="utf-8")
    (root / "other.md").write_text("# Other\n\nunrelated banana document\n", encoding="utf-8")


def _indexed(tmp_path: Path) -> Path:
    """Add and index the probe corpus into a temporary database; return its path."""
    corpus = tmp_path / "corpus"
    _write_corpus(corpus)
    index = tmp_path / "sif.db"
    runner = CliRunner()
    added = runner.invoke(
        cli, ["--index", str(index), "collection", "add", str(corpus), "--name", "probe"]
    )
    assert added.exit_code == 0, added.output
    updated = runner.invoke(cli, ["--index", str(index), "index", "update"])
    assert updated.exit_code == 0, updated.output
    return index


def _rows(result: Any) -> list[dict[str, Any]]:
    """Parse a ``--json`` search payload into a plain list of result rows."""
    payload = json.loads(result.stdout)
    return payload["results"] if isinstance(payload, dict) else payload


def _query(runner: CliRunner, index: Path, query: str, *flags: str) -> list[dict[str, Any]]:
    """Run ``search query`` with the given query text and flags; return JSON rows."""
    result = runner.invoke(
        cli,
        [
            "--index",
            str(index),
            "search",
            "query",
            *flags,
            query,
            "--json",
            "-n",
            "10",
        ],
    )
    assert result.exit_code == 0, result.output
    return _rows(result)


def _bm25_baseline(runner: CliRunner, index: Path) -> list[dict[str, Any]]:
    """Run the BM25-only ``search search`` baseline and return its JSON rows."""
    result = runner.invoke(
        cli,
        [
            "--index",
            str(index),
            "search",
            "search",
            _QUERY,
            "-c",
            "probe",
            "--no-refresh",
            "--json",
            "-n",
            "10",
        ],
    )
    assert result.exit_code == 0, result.output
    return _rows(result)


def test_anchor_flag_widens_recall_over_the_bm25_baseline(tmp_path: Path) -> None:
    """ANC-01: ``--anchor`` is a strict superset of the plain BM25 baseline."""
    runner = CliRunner()
    index = _indexed(tmp_path)

    baseline_names = {Path(row["path"]).name for row in _bm25_baseline(runner, index)}
    anchored_names = {Path(row["path"]).name for row in _query(runner, index, _QUERY, "--anchor")}

    assert baseline_names, "BM25 baseline returned no documents"
    assert baseline_names < anchored_names
    assert _STRONG in baseline_names
    for name in _ANCHORED:
        assert name in anchored_names
    assert _UNRELATED not in anchored_names


def test_anchor_flag_equals_the_anchor_prefix(tmp_path: Path) -> None:
    """D-03: ``--anchor`` and the ``anchor:`` prefix return identical pages."""
    runner = CliRunner()
    index = _indexed(tmp_path)

    by_flag = [
        (row["path"], row["score"], row["rank"])
        for row in _query(runner, index, _QUERY, "--anchor")
    ]
    by_prefix = [
        (row["path"], row["score"], row["rank"])
        for row in _query(runner, index, f"anchor:{_QUERY}")
    ]

    assert by_flag
    assert by_flag == by_prefix


def test_anchor_route_runs_without_loading_an_embedder(tmp_path: Path) -> None:
    """ANC-01/D-12: the anchor route loads no embedder and keeps JSON pure."""
    runner = CliRunner()
    index = _indexed(tmp_path)

    with patch(
        "sif.embedding.manager.EmbeddingManager.from_settings",
        side_effect=AssertionError("embedder must not load on the anchor route"),
    ):
        result = runner.invoke(
            cli,
            [
                "--index",
                str(index),
                "search",
                "query",
                "--anchor",
                _QUERY,
                "--explain",
                "--json",
            ],
        )

    assert result.exit_code == 0, result.output
    rows = _rows(result)
    assert rows, "anchored --explain --json returned no rows"
    assert not any("anchor" in key for key in rows[0])
    anchor_lines = [line for line in result.stderr.splitlines() if line.startswith("anchor:")]
    assert anchor_lines == ["anchor: backend=rules calls=0 hits=0 fallback=none"]
