"""Unit battery for the Phase 27 four-arm anchor evidence runbook (EVL-01..05).

Pure-function and committed-track tests. Nothing here loads a real model or
runs the ``sif`` CLI: the committed fixture track runs in-process on the
deterministic ``ConceptEmbedder`` substrate, and every artifact write targets a
``tmp_path``. The real ARTIFACT_PATH is never written.
"""

from __future__ import annotations

import contextlib
import copy
import csv
import importlib.util
import inspect
import json
import math
import sqlite3
import sys
import uuid
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import click

REPO_ROOT = Path(__file__).resolve().parents[3]


def _phase_file(phase_dir: str, rel: str) -> Path:
    """Resolve a phase artifact from the live tree or, once shipped, its archive.

    The v1.3 phase directories move to .planning/milestones/v1.3-phases/ when the
    milestone is archived; the evidence itself is unchanged by the move.
    """
    live = REPO_ROOT / ".planning" / "phases" / phase_dir / rel
    if live.exists():
        return live
    return REPO_ROOT / ".planning" / "milestones" / "v1.3-phases" / phase_dir / rel
import pytest

import sif.cli.commands.eval as sif_eval
from sif.cli import error_handling
from sif.search import personal_bench
from sif.search.anchor import AnchorResolver
from sif.search.benchmark import ndcg_at_k
from sif.search.personal_bench import (
    GateResult,
    SavedQueryRecord,
    SavedRun,
    corpus_fingerprint,
    load_document_metadata,
    write_saved_run,
)


REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "scripts"

ARM_NAMES = {"lex", "anchor", "hybrid", "hybrid+anchor", "vec+anchor"}
SNAPSHOT_SHA256 = "c1777d192284b27eb5e4cbc19459fb7a6e121e18564cc6b7e8d79df7b705db1b"

EXPECTED_MEAN_NDCG = {
    "tuning": {
        "lex": 0.75,
        "anchor": 0.8772458846280674,
        "hybrid": 0.8655132742603384,
        "hybrid+anchor": 0.9122211219186437,
        "vec+anchor": 0.7699672581571549,
    },
    "heldout": {
        "lex": 0.75,
        "anchor": 0.7916995616199074,
        "hybrid": 0.8120158986791898,
        "hybrid+anchor": 0.8485623623894849,
        "vec+anchor": 0.6642901553223765,
    },
}

EXPECTED_MEAN_RECALL_HELDOUT = {
    "lex": 0.75,
    "anchor": 0.8,
    "hybrid": 0.825,
    "hybrid+anchor": 0.875,
    "vec+anchor": 0.725,
}

EXPECTED_MEAN_HIT_HELDOUT = {
    "lex": 0.75,
    "anchor": 0.8,
    "hybrid": 0.85,
    "hybrid+anchor": 0.9,
    "vec+anchor": 0.85,
}

EXPECTED_COLUMNS = [
    "query",
    "category",
    "split",
    "lex_ndcg_at_10",
    "anchor_ndcg_at_10",
    "hybrid_ndcg_at_10",
    "hybrid_anchor_ndcg_at_10",
    "vec_anchor_ndcg_at_10",
    "delta_anchor_minus_lex",
    "helped",
    "hurt",
    "unchanged",
    "lex_recall_at_10",
    "anchor_recall_at_10",
    "hybrid_recall_at_10",
    "hybrid_anchor_recall_at_10",
    "vec_anchor_recall_at_10",
    "lex_hit_at_10",
    "anchor_hit_at_10",
    "hybrid_hit_at_10",
    "hybrid_anchor_hit_at_10",
    "vec_anchor_hit_at_10",
    "anchors",
]

GATE_KEYS = set(
    GateResult(
        n=0,
        baseline_mean=0.0,
        current_mean=0.0,
        mean_delta=0.0,
        ci_low=0.0,
        ci_high=0.0,
        helped=0,
        hurt=0,
        unchanged=0,
        noise_floor=0.0,
        winner=False,
        regression=False,
        sufficient=False,
    ).to_dict()
)


def _load_module(name: str) -> Any:
    """Load one scripts module by file location, registering it in sys.modules."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


harrier_eval = _load_module("harrier_eval")
four_arm_eval = _load_module("four_arm_eval")


@pytest.fixture(scope="module")
def committed_artifact() -> dict[str, Any]:
    """One committed-track evaluation shared by the whole module."""
    _code, artifact = four_arm_eval.committed_artifact()
    return artifact


def _any_ms_key(value: Any) -> bool:
    """True when a dict subtree contains any key ending in ``_ms``."""
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(key, str) and key.endswith("_ms"):
                return True
            if _any_ms_key(item):
                return True
        return False
    if isinstance(value, list):
        return any(_any_ms_key(item) for item in value)
    return False


def test_committed_heldout_gate_is_structurally_unadmissible(committed_artifact):
    committed = committed_artifact["tracks"]["committed_fixture"]
    gate = committed["main_pair"]["heldout"]
    assert set(gate) == GATE_KEYS
    assert gate["n"] == 20
    assert gate["noise_floor"] == pytest.approx(0.05, abs=1e-9)
    assert gate["winner"] is False
    assert gate["sufficient"] is True
    assert gate["mean_delta"] == pytest.approx(0.04169955, abs=1e-9)
    assert gate["ci_low"] == pytest.approx(0.0, abs=1e-9)
    assert gate["ci_high"] == pytest.approx(0.12509865, abs=1e-9)
    assert (gate["helped"], gate["hurt"], gate["unchanged"]) == (1, 0, 19)
    assert committed["admissible_for_adopt"] is False
    assert committed["diagnostic_only"] is True

    verdict = four_arm_eval.decide_anchor_default(committed=committed, personal=None)
    assert verdict.decision == "keep-default"
    assert verdict.evidence_status == "insufficient"
    assert list(verdict.reasons) == ["personal_track_not_run"]
    assert verdict.defaults_changed is False


def test_artifact_and_csv_are_same_source(tmp_path):
    assert four_arm_eval.main(["--track", "committed", "--out-dir", str(tmp_path)]) == 3
    json_path = tmp_path / "anchor-verdict.json"
    csv_path = tmp_path / "four-arm-delta.csv"
    report_path = tmp_path / "27-VERDICT.md"
    assert json_path.is_file()
    assert csv_path.is_file()
    assert report_path.is_file()

    artifact = json.loads(json_path.read_text(encoding="utf-8"))
    rows = artifact["tracks"]["committed_fixture"]["rows"]
    with open(csv_path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames
        csv_rows = list(reader)
    assert fieldnames == EXPECTED_COLUMNS
    assert len(four_arm_eval.CSV_COLUMNS) == 23
    assert len(csv_rows) == len(rows) == 56
    for csv_row, row in zip(csv_rows, rows, strict=True):
        for column in EXPECTED_COLUMNS:
            value = row[column]
            if isinstance(value, bool):
                expected = str(value).lower()
            elif isinstance(value, float):
                expected = f"{value:.6f}"
            else:
                expected = str(value)
            assert csv_row[column] == expected

    assert artifact["min_heldout_for_epsilon_win"] == 101
    assert artifact["defaults_changed"] is False
    json_text = json_path.read_text(encoding="utf-8")
    assert "/Users/" not in json_text
    assert "/home/" not in json_text

    report_text = report_path.read_text(encoding="utf-8")
    assert "GENERATED" in report_text.splitlines()[0]
    assert "/Users/" not in report_text
    assert "/home/" not in report_text
    assert str(tmp_path) not in report_text
    assert "<out-dir>/anchor-verdict.json" in report_text
    assert "<out-dir>/four-arm-delta.csv" in report_text
    assert "<out-dir>/27-VERDICT.md" in report_text

    assert four_arm_eval.artifact_paths() == (
        four_arm_eval.ARTIFACT_PATH,
        four_arm_eval.CSV_PATH,
        four_arm_eval.REPORT_PATH,
    )
    assert four_arm_eval.REPORT_PATH == four_arm_eval.PHASE_DIR / "27-VERDICT.md"
    assert four_arm_eval.ARTIFACT_PATH.parent == four_arm_eval.PHASE_DIR / "bench"
    assert four_arm_eval.CSV_PATH.parent == four_arm_eval.PHASE_DIR / "bench"
    assert four_arm_eval.build_parser().parse_args([]).out_dir is None
    assert (
        four_arm_eval.display_path(four_arm_eval.ARTIFACT_PATH)
        == ".planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json"
    )
    assert not _any_ms_key(artifact["tracks"])


def test_overwrite_guard_refuses_different_track(tmp_path, monkeypatch, committed_artifact):
    base = copy.deepcopy(committed_artifact)
    base["tracks"]["personal_corpus"] = four_arm_eval.not_run_personal_block()
    four_arm_eval.write_committed_artifact(base, out_dir=tmp_path)

    ran1 = copy.deepcopy(base)
    ran1["tracks"]["personal_corpus"] = {
        "status": "ran",
        "role": "verdict_track",
        "admissible_for_adopt": True,
        "reason": None,
        "detail": None,
        "corpus": {"fingerprint": "fp1"},
    }
    four_arm_eval.write_committed_artifact(ran1, out_dir=tmp_path)
    four_arm_eval.write_committed_artifact(copy.deepcopy(ran1), out_dir=tmp_path)

    rerun_saved = copy.deepcopy(ran1)
    rerun_saved["tracks"]["personal_corpus"]["saved_run_sha256"] = "a" * 64
    with pytest.raises(RuntimeError, match="--force"):
        four_arm_eval.write_committed_artifact(rerun_saved, out_dir=tmp_path)

    rerun_qset = copy.deepcopy(ran1)
    rerun_qset["tracks"]["personal_corpus"]["query_set_fingerprint"] = "qs2"
    with pytest.raises(RuntimeError, match="--force"):
        four_arm_eval.write_committed_artifact(rerun_qset, out_dir=tmp_path)

    ran2 = copy.deepcopy(ran1)
    ran2["tracks"]["personal_corpus"]["corpus"]["fingerprint"] = "fp2"
    with pytest.raises(RuntimeError, match="--force"):
        four_arm_eval.write_committed_artifact(ran2, out_dir=tmp_path)

    monkeypatch.setattr(four_arm_eval, "committed_artifact", lambda: (3, copy.deepcopy(ran2)))
    assert four_arm_eval.main(["--track", "committed", "--out-dir", str(tmp_path)]) == 2

    four_arm_eval.write_committed_artifact(ran2, out_dir=tmp_path, force=True)

    not_run = copy.deepcopy(base)
    with pytest.raises(RuntimeError, match="--force"):
        four_arm_eval.write_committed_artifact(not_run, out_dir=tmp_path)
    four_arm_eval.write_committed_artifact(not_run, out_dir=tmp_path, force=True)

    def _raise_value(**_kwargs: Any) -> Any:
        raise ValueError("boom")

    def _raise_runtime(**_kwargs: Any) -> Any:
        raise RuntimeError("boom")

    monkeypatch.setattr(four_arm_eval, "committed_artifact", _raise_value)
    assert four_arm_eval.main(["--track", "committed", "--out-dir", str(tmp_path)]) == 1
    monkeypatch.setattr(four_arm_eval, "committed_artifact", _raise_runtime)
    assert four_arm_eval.main(["--track", "committed", "--out-dir", str(tmp_path)]) == 2

    assert four_arm_eval.sha256_file(four_arm_eval.FIXTURE_PATH) == four_arm_eval.FIXTURE_SHA256


def test_committed_four_arms_evaluate_on_frozen_fixture(committed_artifact):
    committed = committed_artifact["tracks"]["committed_fixture"]
    arms = committed["arms"]
    assert set(arms["tuning"]) == ARM_NAMES
    assert set(arms["heldout"]) == ARM_NAMES
    for split in ("tuning", "heldout"):
        for arm, expected in EXPECTED_MEAN_NDCG[split].items():
            assert arms[split][arm]["mean_ndcg_at_10"] == pytest.approx(expected, abs=1e-9)
    for arm, expected in EXPECTED_MEAN_RECALL_HELDOUT.items():
        assert arms["heldout"][arm]["mean_recall_at_10"] == pytest.approx(expected, abs=1e-9)
    for arm, expected in EXPECTED_MEAN_HIT_HELDOUT.items():
        assert arms["heldout"][arm]["mean_hit_at_10"] == pytest.approx(expected, abs=1e-9)
    rows = committed["rows"]
    assert len(rows) == 56
    for row in rows:
        for arm in ARM_NAMES:
            key = arm.replace("+", "_")
            assert f"{key}_ndcg_at_10" in row
            assert f"{key}_recall_at_10" in row
            assert f"{key}_hit_at_10" in row
    assert four_arm_eval.sha256_file(four_arm_eval.FIXTURE_PATH) == four_arm_eval.FIXTURE_SHA256


def test_recall_at_10_uses_positive_grade_denominator(committed_artifact):
    rows = committed_artifact["tracks"]["committed_fixture"]["rows"]
    rival_rows = [row for row in rows if row["split"] == "heldout" and row["category"] == "rival"]
    assert rival_rows
    perfect = [
        row for row in rival_rows if row["lex_recall_at_10"] == pytest.approx(1.0, abs=1e-12)
    ]
    assert perfect, "expected a rival row with both positive docs in the top-10"
    # The 0-grade rival neighbor is judged but not relevant: the denominator is 2, not 3.
    assert perfect[0]["lex_recall_at_10"] != pytest.approx(2 / 3, abs=1e-6)
    for row in rows:
        for arm in ARM_NAMES:
            assert row[f"{arm.replace('+', '_')}_recall_at_10"] <= 1.0 + 1e-12

    conn = four_arm_eval.build_committed_db()
    try:
        functions, _ = four_arm_eval.build_committed_arms(conn)
        result = four_arm_eval.evaluate_arm("heldout", functions["lex"])
    finally:
        conn.close()
    mean_recall = four_arm_eval.arm_summary(result)["mean_recall_at_10"]
    assert mean_recall == pytest.approx(0.75, abs=1e-9)
    assert mean_recall == pytest.approx(result.report.legacy_metrics["recall@10"], abs=1e-12)


def test_diagnostic_arm_gain_gap(committed_artifact):
    gap = committed_artifact["diagnostics"]["vec_anchor_gain_gap"]
    assert gap["role"] == "diagnostic"
    assert gap["enters_decision"] is False
    assert gap["heldout"]["absolute"] == pytest.approx(0.18427220706710845, abs=1e-9)
    assert gap["tuning"]["absolute"] == pytest.approx(0.14225386376148874, abs=1e-9)
    assert gap["heldout"]["gate"]["mean_delta"] == pytest.approx(0.18427215, abs=1e-9)
    assert gap["tuning"]["gate"]["mean_delta"] == pytest.approx(0.14225380555555556, abs=1e-9)

    conn = four_arm_eval.build_committed_db()
    try:
        from sif.core.models import SearchOptions
        from sif.search.hybrid import SearchPipeline
        from tests.support.bench import EMBEDDING_DIM, ConceptEmbedder

        functions, _ = four_arm_eval.build_committed_arms(conn)
        pipeline = SearchPipeline(conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM)
        options = SearchOptions(limit=10, include_content=False, include_highlights=False)
        diagnostic = four_arm_eval.evaluate_arm("heldout", functions["vec+anchor"])
        pure = four_arm_eval.evaluate_arm(
            "heldout", lambda query: pipeline.search(f"vec:{query}", options)
        )
    finally:
        conn.close()
    assert [e.ndcg_at_10 for e in diagnostic.evaluations] == [
        e.ndcg_at_10 for e in pure.evaluations
    ]


def test_per_language_is_insufficient_and_costs_are_zero(committed_artifact):
    committed = committed_artifact["tracks"]["committed_fixture"]
    assert committed["per_language"]["status"] == "insufficient"
    per_leg = committed["per_leg"]
    assert per_leg["grouping"] == "category"
    categories = {"keyword", "synonym", "multilingual", "rival"}
    for split in ("tuning", "heldout"):
        assert set(per_leg[split]) == categories
    for category in categories:
        heldout_gate = per_leg["heldout"][category]
        assert heldout_gate["sufficient"] is False
        assert heldout_gate["n"] == 5

    costs = committed["costs"]
    for arm in ("anchor", "hybrid+anchor", "vec+anchor"):
        assert costs[arm]["backend"] == "rules"
        assert costs[arm]["generator_calls"] == 0
        assert costs[arm]["cache_hits"] == 0
        assert costs[arm]["cache_hit_rate"] is None
        assert costs[arm]["fallback_reason"] is None
    for arm in ("lex", "hybrid"):
        assert costs[arm]["backend"] is None
    assert costs["anchor"]["anchor_source"] == (
        "SearchPipeline.last_anchor_resolution (anchor: route)"
    )


def test_latency_fields_are_present_and_non_negative(committed_artifact):
    latency = committed_artifact["latency"]
    assert latency["reproducible"] is False
    expected_n = {"tuning": 36, "heldout": 20}
    for split in ("tuning", "heldout"):
        blocks = latency["committed_fixture"][split]
        assert set(blocks) == ARM_NAMES
        for block in blocks.values():
            for field in ("p50_ms", "p95_ms"):
                value = block[field]
                assert math.isfinite(value)
                assert value >= 0
            cold_start = block["cold_start_ms"]
            assert cold_start is None or (math.isfinite(cold_start) and cold_start >= 0)
            assert block["samples"] == expected_n[split]
    mutated = copy.deepcopy(committed_artifact)
    mutated["latency"]["committed_fixture"]["heldout"]["lex"]["p50_ms"] = 999.0
    assert four_arm_eval.content_digest(mutated) == four_arm_eval.content_digest(committed_artifact)


def test_tuning_rank_tie_rule_is_strict_at_epsilon(committed_artifact):
    assert four_arm_eval.tuning_screen([0.5] * 36, [0.509999] * 36)["passed"] is False
    assert four_arm_eval.tuning_screen([0.5] * 36, [0.51] * 36)["passed"] is True

    ranked = four_arm_eval.rank_arms(
        {"best": 0.60, "lower": 0.59, "same": 0.60, "near": 0.590001},
        ("best", "lower", "same", "near"),
    )
    by_arm = {row["arm"]: row for row in ranked["arms"]}
    assert by_arm["lower"]["in_tie_group"] is False
    assert by_arm["near"]["in_tie_group"] is True
    # Equal means keep the declared arm order; the strict tie rule sorts by rank.
    assert [row["arm"] for row in ranked["arms"]][:2] == ["best", "same"]
    assert ranked["tie_group"] == ["best", "same", "near"]
    assert ranked["winner_declared"] is False

    ranking = committed_artifact["tracks"]["committed_fixture"]["tuning_ranking"]
    assert [row["arm"] for row in ranking["arms"]] == [
        "hybrid+anchor",
        "anchor",
        "hybrid",
        "lex",
    ]
    assert ranking["tie_group"] == ["hybrid+anchor"]
    assert ranking["candidate"] == "anchor"
    assert ranking["candidate_rank_among_all_arms"] == 2
    assert ranking["candidate_rank_among_promotable"] == 1
    assert ranking["screen"]["passed"] is True


def test_tuning_adequacy_matches_the_phase_26_signal():
    conn = four_arm_eval.build_committed_db()
    try:
        adequacy = four_arm_eval.tuning_adequacy(conn)
    finally:
        conn.close()

    assert adequacy["passed"] is True
    assert adequacy["n"] == 36
    assert adequacy["mean_delta"] == pytest.approx(0.1272458611, abs=1e-9)
    assert adequacy["helped"] == 6
    assert adequacy["hurt"] == 0
    assert adequacy["unchanged"] == 30
    assert adequacy["heldout_read"] is False
    phase25_path = _phase_file("25-contract-freeze-feasibility-spike", "bench/spike-verdict.json")
    phase25 = json.loads(phase25_path.read_text(encoding="utf-8"))
    assert adequacy["phase25_reference_delta"] == phase25["delta"]["mean"]

    assert four_arm_eval.adequacy_passed({"mean_delta": 0.1, "helped": 2, "hurt": 0}) is True
    assert four_arm_eval.adequacy_passed({"mean_delta": 0.0, "helped": 2, "hurt": 0}) is False
    assert four_arm_eval.adequacy_passed({"mean_delta": 0.1, "helped": 1, "hurt": 1}) is False
    assert four_arm_eval.adequacy_passed({"mean_delta": -0.1, "helped": 0, "hurt": 1}) is False


def test_gate_boundaries_at_n_100_and_n_101(committed_artifact):
    table = [
        (9, 0.6, False, False),
        (10, 0.7, True, True),
        (20, 0.52, True, False),
        (100, 0.51, True, False),
        (101, 0.51, True, True),
    ]
    for n, candidate, sufficient, winner in table:
        baseline = [SimpleNamespace(ndcg_at_10=0.5) for _ in range(n)]
        current = [SimpleNamespace(ndcg_at_10=candidate) for _ in range(n)]
        result = four_arm_eval.gate(baseline, current)
        assert result["sufficient"] is sufficient, n
        assert result["winner"] is winner, n
    assert committed_artifact["min_heldout_for_epsilon_win"] == 101


def test_committed_track_can_never_adopt(committed_artifact):
    committed = copy.deepcopy(committed_artifact["tracks"]["committed_fixture"])
    committed["main_pair"]["heldout"]["winner"] = True
    committed["main_pair"]["heldout"]["n"] = 200
    committed["main_pair"]["heldout"]["noise_floor"] = 0.005

    verdict = four_arm_eval.decide_anchor_default(committed=committed, personal=None)
    assert verdict.decision == "keep-default"
    assert verdict.evidence_status == "insufficient"
    assert four_arm_eval.REASON_PERSONAL_NOT_RUN in verdict.reasons
    assert verdict.defaults_changed is False


def test_tuning_preflight_never_evaluates_heldout(tmp_path, monkeypatch, capsys):
    requested: list[str] = []
    original = four_arm_eval.split_fixture

    def recorder(fixture: dict, split: str) -> dict:
        requested.append(split)
        return original(fixture, split)

    monkeypatch.setattr(four_arm_eval, "split_fixture", recorder)
    code = four_arm_eval.main(
        ["--track", "committed", "--preflight-only", "--out-dir", str(tmp_path)]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is True
    assert requested == ["tuning"]
    assert not (tmp_path / "anchor-verdict.json").exists()


def _iter_floats(value: Any):
    """Yield every float in a nested artifact structure (booleans excluded)."""
    if isinstance(value, bool):
        return
    if isinstance(value, float):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _iter_floats(item)
    elif isinstance(value, list):
        for item in value:
            yield from _iter_floats(item)


def test_default_hybrid_arm_reproduces_snapshot(committed_artifact):
    committed = committed_artifact["tracks"]["committed_fixture"]
    proof = committed["default_proof"]
    snapshot = json.loads(four_arm_eval.SNAPSHOT_PATH.read_text(encoding="utf-8"))
    heldout = snapshot["heldout"]
    assert proof["matches"] is True
    assert proof["baseline"] == "tests/fixtures/bench/heldout_defaults.json"
    assert proof["hybrid_arm_heldout_ndcg_at_10"] == pytest.approx(heldout["ndcg_at_10"], abs=1e-9)
    assert proof["snapshot_ndcg_at_10"] == pytest.approx(heldout["ndcg_at_10"], abs=1e-9)
    assert abs(proof["abs_diff"]) <= 1e-9
    assert proof["hybrid_arm_heldout_hit_at_10"] == pytest.approx(0.85, abs=1e-9)
    assert proof["snapshot_hit_at_10"] == pytest.approx(0.85, abs=1e-9)
    assert four_arm_eval.sha256_file(four_arm_eval.SNAPSHOT_PATH) == SNAPSHOT_SHA256

    mutated = copy.deepcopy(snapshot)
    mutated["heldout"]["ndcg_at_10"] = 0.9
    fake = {
        "heldout": {
            "hybrid": SimpleNamespace(
                report=SimpleNamespace(
                    ndcg_at_10=heldout["ndcg_at_10"], hit_at_10=heldout["hit_at_10"]
                )
            )
        }
    }
    assert four_arm_eval.default_proof(fake, snapshot=mutated)["matches"] is False


def test_anchor_route_equals_literal_anchor_terms():
    from sif.core.models import SearchOptions
    from sif.search.hybrid import SearchPipeline
    from tests.support.bench import EMBEDDING_DIM, ConceptEmbedder

    conn = four_arm_eval.build_committed_db()
    try:
        prefix_arms, _pipelines = four_arm_eval.build_committed_arms(conn)
        literal_arms = four_arm_eval.build_literal_arms(
            conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM
        )
        mismatches = [
            item["query"]
            for item in four_arm_eval.load_fixture()["queries"]
            if [r.document_id for r in prefix_arms["anchor"](item["query"])]
            != [r.document_id for r in literal_arms["anchor"](item["query"])]
        ]
        assert not mismatches, mismatches

        options = SearchOptions(limit=10, include_content=False, include_highlights=False)
        prefix_pipeline = SearchPipeline(conn, embedder=None, embedding_dim=EMBEDDING_DIM)
        with pytest.raises(RuntimeError, match="embedder"):
            prefix_pipeline.search("vec: kelpri protocol", options)
        literal_pipeline = SearchPipeline(
            conn,
            embedder=None,
            embedding_dim=EMBEDDING_DIM,
            default_search_type="bm25",
            parse_prefix=False,
        )
        # Literal mode never routes: no RuntimeError, no vector leg. The bare
        # "vec" token is absent from the corpus, so the AND-chain is empty; a
        # colon-bearing text whose tokens ARE indexed still returns rows.
        assert literal_pipeline.search("vec: kelpri protocol", options) == []
        assert literal_pipeline.search("kelpri: protocol", options)
    finally:
        conn.close()


def test_constants_match_shipped_product_values():
    from sif.search import benchmark, embedder_verdict, personal_bench

    assert four_arm_eval.EPSILON == benchmark.EPSILON == 0.01
    assert four_arm_eval.BOOTSTRAP_RESAMPLES == personal_bench.BOOTSTRAP_RESAMPLES == 10_000
    assert four_arm_eval.SUPPRESS_BELOW == personal_bench.SUPPRESS_BELOW == 10
    assert four_arm_eval.MIN_HELDOUT_FOR_EPSILON_WIN == 101
    assert four_arm_eval.MIN_HELDOUT_FOR_EPSILON_WIN == embedder_verdict.MIN_HELDOUT_FOR_EPSILON_WIN
    assert four_arm_eval.EVAL_K == benchmark.DEFAULT_K == 10
    seed_default = inspect.signature(personal_bench.paired_bootstrap).parameters["seed"].default
    assert seed_default == four_arm_eval.BOOTSTRAP_SEED == 0
    assert four_arm_eval.sha256_file(four_arm_eval.FIXTURE_PATH) == four_arm_eval.FIXTURE_SHA256


def test_display_means_use_fsum_and_agree_with_the_gate(committed_artifact):
    committed = committed_artifact["tracks"]["committed_fixture"]
    for split in ("tuning", "heldout"):
        assert committed["arms"][split]["anchor"]["mean_ndcg_at_10"] == pytest.approx(
            committed["main_pair"][split]["current_mean"], abs=1e-9
        )
        assert committed["arms"][split]["lex"]["mean_ndcg_at_10"] == pytest.approx(
            committed["main_pair"][split]["baseline_mean"], abs=1e-9
        )
    for value in _iter_floats(committed_artifact):
        assert round(value, 9) == value
    round_tripped = json.loads(json.dumps(committed_artifact))
    assert four_arm_eval.content_digest(round_tripped) == four_arm_eval.content_digest(
        committed_artifact
    )


def test_committed_rerun_has_identical_content_digest(committed_artifact):
    _code_a, first = four_arm_eval.committed_artifact()
    _code_b, second = four_arm_eval.committed_artifact()
    assert (
        first["reproducibility"]["content_sha256"]
        == second["reproducibility"]["content_sha256"]
        == committed_artifact["reproducibility"]["content_sha256"]
    )
    assert (
        first["tracks"]["committed_fixture"]["rows"]
        == second["tracks"]["committed_fixture"]["rows"]
    )


def test_committed_artifact_matches_its_recorded_digest_limitation_and_csv():
    """The on-disk authoritative artifact, its digest, limitation and CSV agree (WR-13).

    The instrument hash is deliberately not re-asserted here: editing the script
    legitimately stales it until the committed evidence is regenerated, and that
    regeneration is a documented operator step, not a unit-test side effect.
    """
    artifact_path = _phase_file("27-evidence-gate-verdict", "bench/anchor-verdict.json")
    csv_path = _phase_file("27-evidence-gate-verdict", "bench/four-arm-delta.csv")
    assert artifact_path.is_file()
    loaded = json.loads(artifact_path.read_text(encoding="utf-8"))
    assert four_arm_eval.content_digest(loaded) == loaded["reproducibility"]["content_sha256"]

    committed = loaded["tracks"]["committed_fixture"]
    assert loaded["limitation"] == four_arm_eval.build_limitation(committed["queries"]["heldout"])
    assert four_arm_eval.render_csv(committed["rows"]) == csv_path.read_text(
        encoding="utf-8"
    )
    report_path = _phase_file("27-evidence-gate-verdict", "27-VERDICT.md")
    assert loaded["limitation"] in report_path.read_text(encoding="utf-8")


def test_personal_latency_never_enters_the_content_digest(committed_artifact):
    """The nested personal latency is stripped before hashing (WR-01)."""
    with_latency = copy.deepcopy(committed_artifact)
    block = four_arm_eval.insufficient_personal_block("no_approved_corpus")
    block["latency"] = {"p50_ms": 1.0}
    with_latency["tracks"]["personal_corpus"] = block
    other_latency = copy.deepcopy(with_latency)
    other_latency["tracks"]["personal_corpus"]["latency"]["p50_ms"] = 2.0

    assert four_arm_eval.content_digest(with_latency) == four_arm_eval.content_digest(other_latency)

    other_reason = copy.deepcopy(with_latency)
    other_reason["tracks"]["personal_corpus"]["reason"] = "stage_failed"
    assert four_arm_eval.content_digest(with_latency) != four_arm_eval.content_digest(other_reason)


def _bench_saved_run(conn) -> SavedRun:
    """Build a bench-corpus SavedRun whose targets are the highest-grade path.

    ``build_bench_db`` assigns ids ``doc-NNN`` in sorted relative-path order,
    so the fixture's corpus-relative path maps straight onto the document id
    the same way ``resolve_saved_targets`` will find it.
    """
    root = four_arm_eval.CORPUS_ROOT.resolve()
    metadata = load_document_metadata(conn, None)
    path_to_id = {Path(doc.path).resolve().relative_to(root).as_posix(): doc.id for doc in metadata}
    records: list[SavedQueryRecord] = []
    for item in four_arm_eval.load_fixture()["queries"]:
        target_rel = max(item["relevance"].items(), key=lambda pair: (pair[1], pair[0]))[0]
        target_id = path_to_id[target_rel]
        category = item["category"]
        records.append(
            SavedQueryRecord(
                query=item["query"],
                target_path=target_rel,
                target_doc_id=target_id,
                leg="title" if category in ("keyword", "synonym") else "body",
                language="zh" if category == "multilingual" else "en",
                length_bucket="short",
                split=item["split"],
                retrieved=[target_rel],
                retrieved_doc_ids=[target_id],
            )
        )
    return SavedRun(
        version=1,
        created_at="2026-12-01T00:00:00+00:00",
        top_k=10,
        corpus={
            "fingerprint": corpus_fingerprint(metadata),
            "documents": len(metadata),
            "sampled": len(metadata),
        },
        retrieval="bm25",
        model={"model_name": "ConceptEmbedder", "model_type": "local", "dimension": 32},
        queries=records,
        replay={"available": False, "queries": []},
    )


def _literal_arms(conn) -> dict[str, Any]:
    from tests.support.bench import EMBEDDING_DIM, ConceptEmbedder

    return four_arm_eval.build_literal_arms(
        conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM
    )


def _synthesized(saved: SavedRun) -> list[Any]:
    from sif.search.personal_bench import SynthesizedQuery

    return [
        SynthesizedQuery(
            query=record.query,
            target_doc_id=record.target_doc_id,
            target_path=record.target_path,
            leg=record.leg,
            language=record.language,
            length_bucket=record.length_bucket,
            split=record.split,
        )
        for record in saved.queries
    ]


class _FakeGenerator:
    """Scripted anchor generator: one generation per unique query."""

    model_id = "fake-1"

    def __init__(self) -> None:
        self.calls = 0

    def generate(self, _prompt: str) -> str:
        self.calls += 1
        return "alpha\nbeta\n"


def test_personal_stage_commands_save_the_run_with_min_heldout_101(tmp_path, monkeypatch):
    monkeypatch.delenv("SIF_CACHE_DIR", raising=False)
    db_path = tmp_path / "personal.db"
    commands = four_arm_eval.build_personal_commands(
        sys.executable, db_path, (tmp_path / "one", tmp_path / "two")
    )

    base = [sys.executable, "-m", "sif.cli.main", "-q", "--index", str(db_path)]
    assert [command.stage for command in commands[:2]] == ["collection_add_1", "collection_add_2"]
    assert commands[0].argv == [
        *base,
        "collection",
        "add",
        str(tmp_path / "one"),
        "--name",
        "phase27-1",
    ]
    assert commands[1].argv == [
        *base,
        "collection",
        "add",
        str(tmp_path / "two"),
        "--name",
        "phase27-2",
    ]
    index_update = next(command for command in commands if command.stage == "index_update")
    assert index_update.argv == [*base, "index", "update"]
    embed = next(command for command in commands if command.stage == "index_embed")
    assert embed.argv == [*base, "index", "embed", "--chunk-strategy", "auto"]
    assert "--force" not in embed.argv

    final = commands[-1]
    assert final.stage == "eval"
    for token in ("eval", "--personal", "--all", "--min-heldout", "101", "--json"):
        assert token in final.argv
    assert "--no-save" not in final.argv
    for command in commands:
        for key in (
            "SIF_API_KEY",
            "SIF_API_BASE",
            "SIF_DB_PATH",
            "SIF_MODEL_TYPE",
            "SIF_MODEL_NAME",
        ):
            assert key not in command.env
        assert command.env["SIF_RRF_K"] == "60"
        assert "SIF_CACHE_DIR" not in command.env


def _seed_collections(db_path: Path, rows: dict[str, str]) -> None:
    """Create a minimal scratch collections table with the given name -> path rows."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute("CREATE TABLE collections (name TEXT UNIQUE NOT NULL, path TEXT NOT NULL)")
        conn.executemany("INSERT INTO collections (name, path) VALUES (?, ?)", list(rows.items()))


def test_personal_collection_probe_reads_the_scratch_index(tmp_path):
    """The resume probe reads a scratch collection's root, or reports it absent (WR-05)."""
    db_path = tmp_path / "personal.db"
    assert four_arm_eval._existing_collection_path(db_path, "phase27-1") is None

    _seed_collections(db_path, {"phase27-1": "/corpus/one"})
    assert four_arm_eval._existing_collection_path(db_path, "phase27-1") == "/corpus/one"
    assert four_arm_eval._existing_collection_path(db_path, "phase27-2") is None


def test_resumed_personal_stages_skip_an_existing_collection(
    tmp_path, monkeypatch, committed_artifact
):
    """A reused scratch DB resumes: an add for the same root is skipped (WR-05)."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    root = _seed_personal_corpus(tmp_path)
    scratch = tmp_path / "scratch"
    _seed_collections(scratch / "personal.db", {"phase27-1": str(root.resolve())})
    stages: list[str] = []

    def runner(command: Any, timeout: int) -> Any:
        assert timeout > 0
        stages.append(command.stage)
        return SimpleNamespace(returncode=0, stderr="", stdout="{}")

    monkeypatch.setattr(harrier_eval, "run_command", runner)
    code, artifact = four_arm_eval.run_personal_track(
        out_dir=tmp_path,
        scratch_root=scratch,
        corpus=(root,),
        run_stages=True,
    )

    assert code == 3
    assert stages == ["index_update", "index_embed", "eval"]
    assert artifact["tracks"]["personal_corpus"]["reason"] == "stage_failed"


def test_resumed_personal_stages_refuse_a_collection_bound_to_another_root(
    tmp_path, monkeypatch, committed_artifact
):
    """A reused collection name bound to a different root is refused, not indexed (WR-05)."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    root = _seed_personal_corpus(tmp_path)
    scratch = tmp_path / "scratch"
    _seed_collections(scratch / "personal.db", {"phase27-1": "/some/other/corpus"})

    def boom(_command: Any, _timeout: int) -> Any:
        raise AssertionError("a conflicting collection must refuse before any stage runs")

    monkeypatch.setattr(harrier_eval, "run_command", boom)
    code, artifact = four_arm_eval.run_personal_track(
        out_dir=tmp_path,
        scratch_root=scratch,
        corpus=(root,),
        run_stages=True,
    )

    assert code == 3
    personal = artifact["tracks"]["personal_corpus"]
    assert personal["reason"] == "stage_failed"
    assert "different root" in personal["detail"]
    assert "fresh --scratch-root" in personal["detail"]


def test_personal_replay_grades_by_document_id():
    conn = four_arm_eval.build_committed_db()
    try:
        saved = _bench_saved_run(conn)
        arms = _literal_arms(conn)
        block = four_arm_eval.replay_personal_track(
            conn=conn, saved=saved, search_fns=arms, corpus_label="bench"
        )
        metadata = load_document_metadata(conn, None)

        assert block["status"] == "ran"
        assert block["corpus"]["fingerprint"] == corpus_fingerprint(metadata)
        assert block["queries"] == {"tuning": 36, "heldout": 20}
        assert block["admissible_for_adopt"] is False
        assert block["adequacy"]["heldout_n"] == 20

        first = saved.queries[0]
        results = arms["anchor"](first.query)
        grades = [1 if result.document_id == first.target_doc_id else 0 for result in results]
        expected = ndcg_at_k(grades, [1], 10)
        series_ndcg, _series_hit = four_arm_eval.personal_series(
            _synthesized(saved), arms["anchor"]
        )
        assert series_ndcg[0] == pytest.approx(expected, abs=1e-12)

        heldout = block["main_pair"]["heldout"]
        assert heldout["helped"] + heldout["hurt"] + heldout["unchanged"] == 20
        heldout_indices = [
            index for index, record in enumerate(saved.queries) if record.split == "heldout"
        ]
        expected_mean = math.fsum(series_ndcg[index] for index in heldout_indices) / len(
            heldout_indices
        )
        assert block["arms"]["heldout"]["anchor"]["mean_ndcg_at_10"] == pytest.approx(
            expected_mean, abs=1e-9
        )

        assert set(block["per_leg"]) == {"title", "body"}
        assert set(block["per_language"]) == {"en", "zh"}
        names = set(block["insufficient_groups"])
        for mapping, prefix in ((block["per_leg"], "leg"), (block["per_language"], "language")):
            for key, gate in mapping.items():
                if gate["n"] < 10:
                    assert gate["sufficient"] is False
                    assert f"{prefix}={key}" in names
        for leg, languages in block["per_leg_language"].items():
            for language, gate in languages.items():
                if gate["n"] < 10:
                    assert gate["sufficient"] is False
                    assert f"leg={leg}/language={language}" in names
    finally:
        conn.close()


def test_personal_replay_refuses_a_corpus_fingerprint_mismatch():
    conn = four_arm_eval.build_committed_db()
    try:
        saved = _bench_saved_run(conn)
        arms = _literal_arms(conn)
        mismatched = replace(saved, corpus={**saved.corpus, "fingerprint": "deadbeefdeadbeef"})
        with pytest.raises(ValueError, match="Corpus fingerprint mismatch") as excinfo:
            four_arm_eval.replay_personal_track(
                conn=conn, saved=mismatched, search_fns=arms, corpus_label="bench"
            )
        message = str(excinfo.value)
        assert "deadbeefdeadbeef" in message
        assert corpus_fingerprint(load_document_metadata(conn, None)) in message
    finally:
        conn.close()


def test_personal_replay_is_aggregate_only():
    conn = four_arm_eval.build_committed_db()
    try:
        saved = _bench_saved_run(conn)
        arms = _literal_arms(conn)
        block = four_arm_eval.replay_personal_track(
            conn=conn, saved=saved, search_fns=arms, corpus_label="bench", scope_labels=("bench",)
        )
    finally:
        conn.close()

    text = json.dumps(block)
    for record in saved.queries:
        assert record.query not in text
        assert record.target_path not in text
        assert record.target_doc_id not in text
    assert "/Users/" not in text
    assert "/home/" not in text


def test_personal_llm_diagnostic_arm_is_labelled_and_isolated(committed_artifact):
    conn = four_arm_eval.build_committed_db()
    try:
        saved = _bench_saved_run(conn)
        arms = _literal_arms(conn)
        resolver = AnchorResolver(
            conn,
            SimpleNamespace(anchor_backend="gguf"),
            generator=(fake := _FakeGenerator()),
        )
        block = four_arm_eval.replay_personal_track(
            conn=conn,
            saved=saved,
            search_fns=arms,
            corpus_label="bench",
            llm_resolver=resolver,
        )
    finally:
        conn.close()

    diagnostic = block["llm_generator_arm"]
    assert diagnostic["status"] == "ran"
    assert diagnostic["backend"] == "gguf"
    assert diagnostic["enters_decision"] is False
    assert diagnostic["costs"]["generator_calls"] == len(saved.queries)
    assert diagnostic["costs"]["cache_hit_rate"] == 0.0
    assert fake.calls == len(saved.queries)

    committed = committed_artifact["tracks"]["committed_fixture"]
    without = copy.deepcopy(block)
    without.pop("llm_generator_arm")
    with_arm = four_arm_eval.decide_anchor_default(committed=committed, personal=block)
    without_arm = four_arm_eval.decide_anchor_default(committed=committed, personal=without)
    assert with_arm.to_dict() == without_arm.to_dict()


def _adoptable_personal(committed_block: dict[str, Any]) -> dict[str, Any]:
    """Synthesize a personal block whose every adopt condition holds."""
    block = copy.deepcopy(committed_block)
    block["status"] = "ran"
    block["role"] = "verdict_track"
    block["admissible_for_adopt"] = True
    block["reason"] = None
    block["detail"] = None
    block["corpus"] = {
        "label": "bench",
        "scope_labels": ["bench"],
        "fingerprint": "0123456789abcdef",
        "documents": 150,
    }
    block["main_pair"]["heldout"] = {
        **block["main_pair"]["heldout"],
        "n": 200,
        "mean_delta": 0.02,
        "ci_low": 0.005,
        "ci_high": 0.035,
        "noise_floor": 0.005,
        "winner": True,
        "sufficient": True,
    }
    block["tuning_ranking"]["screen"]["passed"] = True
    return block


def test_absent_personal_corpus_is_insufficient(tmp_path, monkeypatch, committed_artifact):
    committed = committed_artifact["tracks"]["committed_fixture"]
    absent = four_arm_eval.decide_anchor_default(committed=committed, personal=None)
    not_run = four_arm_eval.decide_anchor_default(
        committed=committed, personal=four_arm_eval.not_run_personal_block()
    )
    insufficient = four_arm_eval.decide_anchor_default(
        committed=committed,
        personal=four_arm_eval.insufficient_personal_block("no_approved_corpus"),
    )
    for verdict in (absent, not_run, insufficient):
        assert verdict.decision == "keep-default"
        assert verdict.evidence_status == "insufficient"
        assert verdict.defaults_changed is False
    assert list(absent.reasons) == ["personal_track_not_run"]
    assert list(not_run.reasons) == ["personal_track_not_run"]
    assert list(insufficient.reasons) == ["personal_track_insufficient:no_approved_corpus"]
    assert insufficient.conditions["personal_track_ran"] is False

    unknown = four_arm_eval.decide_anchor_default(committed=committed, personal={"status": "bogus"})
    assert list(unknown.reasons) == ["personal_track_insufficient:bogus"]
    assert unknown.conditions["personal_track_ran"] is False
    assert unknown.decision == "keep-default"
    assert unknown.evidence_status == "insufficient"

    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    conn = four_arm_eval.build_committed_db()
    try:
        saved = _bench_saved_run(conn)
        mismatched = replace(saved, corpus={**saved.corpus, "fingerprint": "deadbeefdeadbeef"})
        saved_path = tmp_path / "mismatched.json"
        write_saved_run(mismatched, saved_path)

        @contextlib.contextmanager
        def fake_open(_path, _cls):
            yield SimpleNamespace(connection=conn)

        def no_embedder(*_args, **_kwargs):
            raise AssertionError("the fingerprint refusal must not load an embedder")

        monkeypatch.setattr(error_handling, "open_initialized_database", fake_open)
        monkeypatch.setattr(sif_eval, "_load_embedder", no_embedder)
        code, artifact = four_arm_eval.run_personal_track(
            out_dir=tmp_path,
            scratch_root=tmp_path / "scratch",
            saved_run=saved_path,
            db=tmp_path / "scratch" / "personal.db",
        )
    finally:
        conn.close()

    assert code == 3
    personal = artifact["tracks"]["personal_corpus"]
    assert personal["status"] == "insufficient"
    assert personal["reason"] == "corpus_fingerprint_mismatch"
    assert artifact["decision"] == "keep-default"
    assert artifact["evidence_status"] == "insufficient"


def test_adopt_requires_every_condition(committed_artifact):
    committed = committed_artifact["tracks"]["committed_fixture"]
    personal = _adoptable_personal(committed)

    verdict = four_arm_eval.decide_anchor_default(committed=committed, personal=personal)
    assert verdict.decision == "adopt"
    assert verdict.evidence_status == "sufficient"
    assert verdict.defaults_changed is False

    adequacy_bad = copy.deepcopy(committed)
    adequacy_bad["tuning_adequacy"]["passed"] = False
    n_bad = copy.deepcopy(personal)
    n_bad["main_pair"]["heldout"]["n"] = 100
    sufficient_bad = copy.deepcopy(personal)
    sufficient_bad["main_pair"]["heldout"]["sufficient"] = False
    screen_bad = copy.deepcopy(personal)
    screen_bad["tuning_ranking"]["screen"]["passed"] = False
    ci_bad = copy.deepcopy(personal)
    ci_bad["main_pair"]["heldout"]["ci_low"] = -0.001
    epsilon_bad = copy.deepcopy(personal)
    epsilon_bad["main_pair"]["heldout"]["mean_delta"] = 0.009
    floor_bad = copy.deepcopy(personal)
    floor_bad["main_pair"]["heldout"]["noise_floor"] = 0.02

    cases = [
        (adequacy_bad, personal, "tuning_adequacy_failed"),
        (committed, n_bad, "personal_heldout_below_101"),
        (committed, sufficient_bad, "heldout_below_suppress_floor"),
        (committed, screen_bad, "personal_tuning_screen_failed"),
        (committed, ci_bad, "heldout_ci_includes_zero"),
        (committed, epsilon_bad, "heldout_mean_delta_below_epsilon"),
        (committed, floor_bad, "heldout_not_strictly_above_noise_floor"),
    ]
    for committed_case, personal_case, reason in cases:
        rejected = four_arm_eval.decide_anchor_default(
            committed=committed_case, personal=personal_case
        )
        assert rejected.decision == "keep-default", reason
        assert reason in rejected.reasons, reason


def test_two_track_direction_disagreement_never_adopts(committed_artifact):
    committed = copy.deepcopy(committed_artifact["tracks"]["committed_fixture"])
    committed["main_pair"]["heldout"]["mean_delta"] = 0.0
    personal = _adoptable_personal(committed_artifact["tracks"]["committed_fixture"])

    verdict = four_arm_eval.decide_anchor_default(committed=committed, personal=personal)
    assert verdict.decision == "keep-default"
    assert verdict.evidence_status == "insufficient"
    assert "two_track_direction_disagreement" in verdict.reasons


def test_committed_heldout_positive_is_the_recorded_condition(committed_artifact):
    """The nine-condition rule names the committed held-out direction (WR-03)."""
    committed = committed_artifact["tracks"]["committed_fixture"]
    assert round(committed["main_pair"]["heldout"]["mean_delta"], 6) == 0.0417
    personal = _adoptable_personal(committed)
    personal["main_pair"]["heldout"]["mean_delta"] = 0.0

    verdict = four_arm_eval.decide_anchor_default(committed=committed, personal=personal)
    assert verdict.conditions["committed_heldout_positive"] is True
    assert len(verdict.conditions) == 9
    assert "tracks_agree_in_direction" not in verdict.conditions
    assert "two_track_direction_disagreement" not in verdict.reasons
    assert verdict.decision == "keep-default"
    assert verdict.evidence_status == "sufficient"


def test_personal_merge_requires_matching_instrument(tmp_path, committed_artifact):
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    json_path = tmp_path / "anchor-verdict.json"
    existing = json.loads(json_path.read_text(encoding="utf-8"))
    existing["reproducibility"]["instrument_sha256"] = "0" * 64
    json_path.write_text(json.dumps(existing), encoding="utf-8")

    personal = four_arm_eval.insufficient_personal_block("no_approved_corpus")
    with pytest.raises(RuntimeError, match="--track committed"):
        four_arm_eval.merge_personal(out_dir=tmp_path, personal=personal)

    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path, force=True)
    code, artifact = four_arm_eval.merge_personal(
        out_dir=tmp_path, personal=personal, personal_latency={"p50_ms": 1.0}
    )
    assert code == 3
    assert artifact["tracks"]["personal_corpus"]["reason"] == "no_approved_corpus"
    for name in ("anchor-verdict.json", "four-arm-delta.csv", "27-VERDICT.md"):
        assert (tmp_path / name).is_file()


def test_personal_merge_carries_the_committed_diagnostics_unchanged(tmp_path, committed_artifact):
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    json_path = tmp_path / "anchor-verdict.json"
    committed = json.loads(json_path.read_text(encoding="utf-8"))
    committed_diagnostics = committed["diagnostics"]
    assert "vec_anchor_gain_gap" in committed_diagnostics

    personal = four_arm_eval.insufficient_personal_block("no_approved_corpus")
    code, _artifact = four_arm_eval.merge_personal(out_dir=tmp_path, personal=personal)
    merged = json.loads(json_path.read_text(encoding="utf-8"))
    assert code == 3
    assert merged["diagnostics"] == committed_diagnostics
    assert "diagnostics" not in merged["tracks"]["committed_fixture"]
    assert merged["tracks"]["personal_corpus"]["reason"] == "no_approved_corpus"
    report = (tmp_path / "27-VERDICT.md").read_text(encoding="utf-8")
    assert "| gain gap | tuning | 0.142254 | 0.184753 | 0.142254 |" in report
    assert "| gain gap | heldout | 0.184272 | 0.277397 | 0.184272 |" in report

    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path, force=True)
    empty = json.loads(json_path.read_text(encoding="utf-8"))
    empty["diagnostics"] = {}
    json_path.write_text(json.dumps(empty), encoding="utf-8")
    _code, merged_empty = four_arm_eval.merge_personal(out_dir=tmp_path, personal=personal)
    assert merged_empty["diagnostics"] == {}


def test_committed_rerun_never_clobbers_personal_block(tmp_path, committed_artifact):
    artifact = copy.deepcopy(committed_artifact)
    artifact["tracks"]["personal_corpus"] = four_arm_eval.insufficient_personal_block(
        "no_approved_corpus"
    )
    four_arm_eval.write_committed_artifact(artifact, out_dir=tmp_path)
    before = json.loads((tmp_path / "anchor-verdict.json").read_text(encoding="utf-8"))

    assert four_arm_eval.main(["--track", "committed", "--out-dir", str(tmp_path)]) == 2
    after = json.loads((tmp_path / "anchor-verdict.json").read_text(encoding="utf-8"))
    assert after["tracks"]["personal_corpus"] == before["tracks"]["personal_corpus"]

    assert four_arm_eval.main(["--track", "committed", "--out-dir", str(tmp_path), "--force"]) == 3


def test_personal_dry_run_invokes_no_subprocess(tmp_path, monkeypatch, capsys):
    def boom(*_args, **_kwargs):
        raise AssertionError("dry-run must not spawn a subprocess")

    monkeypatch.setattr(harrier_eval.subprocess, "run", boom)
    code = four_arm_eval.main(
        [
            "--track",
            "personal",
            "--run-stages",
            "--corpus",
            str(tmp_path / "corpus"),
            "--scratch-root",
            str(tmp_path / "scratch"),
            "--dry-run",
            "--json",
        ]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["db_path"] == str(tmp_path / "scratch" / "personal.db")
    assert payload["commands"]
    for command in payload["commands"]:
        assert command["stage"]
        assert command["argv"]
        assert all(key.startswith("SIF_") for key in command["env"])


def test_personal_dry_run_never_echoes_credentials(tmp_path, monkeypatch, capsys):
    """The dry run prints only the pinned ranking keys and never credentials (CR-02)."""
    marker = uuid.uuid4().hex
    anchor_key = f"anchor-key-{marker}"
    anchor_base = f"https://user:{marker}@example.test/api"
    api_key = f"api-key-{marker}"
    monkeypatch.setenv("SIF_ANCHOR_API_KEY", anchor_key)
    monkeypatch.setenv("SIF_ANCHOR_API_BASE", anchor_base)
    monkeypatch.setenv("SIF_API_KEY", api_key)

    def boom(*_args, **_kwargs):
        raise AssertionError("dry-run must not spawn a subprocess")

    monkeypatch.setattr(harrier_eval.subprocess, "run", boom)
    code = four_arm_eval.main(
        [
            "--track",
            "personal",
            "--dry-run",
            "--run-stages",
            "--corpus",
            str(tmp_path / "corpus"),
            "--scratch-root",
            str(tmp_path / "scratch"),
            "--json",
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    for planted in (anchor_key, anchor_base, api_key):
        assert planted not in out
    payload = json.loads(out)
    for command in payload["commands"]:
        assert all(key in harrier_eval.PINNED_RANKING_ENV for key in command["env"])

    commands = four_arm_eval.build_personal_commands(
        sys.executable, tmp_path / "scratch" / "personal.db", (tmp_path / "corpus",)
    )
    for command in commands:
        assert "SIF_ANCHOR_API_KEY" not in command.env
        assert "SIF_ANCHOR_API_BASE" not in command.env


def test_personal_dry_run_prints_exactly_the_pinned_ranking_keys(tmp_path, monkeypatch, capsys):
    """Each stage's printed env is the four pinned ranking keys and nothing else (CR-02).

    The stage environment is the whole ``os.environ`` minus the removed keys, so an
    unlisted ``SIF_*`` variable from the operator's shell does reach it. The dry run
    must not echo it, and must still print the pinned keys with their pinned values.
    """
    marker = uuid.uuid4().hex
    monkeypatch.setenv("SIF_UNLISTED_SETTING", f"unlisted-{marker}")

    def boom(*_args, **_kwargs):
        raise AssertionError("dry-run must not spawn a subprocess")

    monkeypatch.setattr(harrier_eval.subprocess, "run", boom)
    code = four_arm_eval.main(
        [
            "--track",
            "personal",
            "--dry-run",
            "--run-stages",
            "--corpus",
            str(tmp_path / "corpus"),
            "--scratch-root",
            str(tmp_path / "scratch"),
            "--json",
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    assert f"unlisted-{marker}" not in out
    commands = json.loads(out)["commands"]
    assert [command["stage"] for command in commands] == [
        "collection_add_1",
        "index_update",
        "index_embed",
        "eval",
    ]
    expected = dict(harrier_eval.PINNED_RANKING_ENV)
    assert expected == {
        "SIF_BM25_WEIGHT": "1.0",
        "SIF_RERANK_CANDIDATE_LIMIT": "20",
        "SIF_RRF_K": "60",
        "SIF_VECTOR_WEIGHT": "1.0",
    }
    for command in commands:
        assert command["env"] == expected


# --- Nyquist validation gaps (Phase 27) ---


def _copy_failing_adequacy() -> dict[str, Any]:
    """Return the measured failing tuning-adequacy payload for the skipped-budget tests."""
    return {
        "ci_high": 0.23132530555555558,
        "ci_low": 0.04599397222222222,
        "heldout_read": False,
        "helped": 0,
        "hurt": 3,
        "mean_delta": -0.007695,
        "n": 36,
        "noise_floor": 0.027777777777777776,
        "note": "probe",
        "passed": False,
        "phase25_mechanism": "probe",
        "phase25_reference_delta": 0.130203,
        "rule": "probe",
        "shipped_route_mechanism": "probe",
        "unchanged": 33,
    }


def test_failed_tuning_adequacy_skips_the_four_arm_budget(tmp_path, monkeypatch):
    """A failed tuning gate must spend no four-arm budget and record the skip."""
    failing = _copy_failing_adequacy()

    def failing_adequacy(_conn: Any) -> dict[str, Any]:
        return failing

    arm_calls: list[int] = []
    original = four_arm_eval.build_committed_arms

    def spy(conn: Any) -> Any:
        arm_calls.append(1)
        return original(conn)

    monkeypatch.setattr(four_arm_eval, "tuning_adequacy", failing_adequacy)
    monkeypatch.setattr(four_arm_eval, "build_committed_arms", spy)

    code = four_arm_eval.main(["--track", "committed", "--out-dir", str(tmp_path)])

    assert code == 3
    assert arm_calls == []
    artifact = json.loads((tmp_path / "anchor-verdict.json").read_text(encoding="utf-8"))
    assert artifact["decision"] == "keep-default"
    assert artifact["evidence_status"] == "insufficient"
    assert artifact["defaults_changed"] is False
    committed = artifact["tracks"]["committed_fixture"]
    assert committed["four_arm_run"] == "skipped_tuning_adequacy_failed"
    assert committed["arms"] == {}
    assert committed["rows"] == []
    assert committed["main_pair"] is None
    assert committed["secondary_pair"] is None
    assert committed["tuning_ranking"] is None
    assert committed["default_proof"] is None
    assert committed["tuning_adequacy"]["passed"] is False
    assert committed["admissible_for_adopt"] is False
    assert len((tmp_path / "four-arm-delta.csv").read_text(encoding="utf-8").splitlines()) == 1
    report = (tmp_path / "27-VERDICT.md").read_text(encoding="utf-8")
    assert "**Reasons:** tuning_adequacy_failed, personal_track_not_run" in report
    assert "| skipped | tuning adequacy failed, so no four-arm budget was spent |" in report


def test_failed_tuning_adequacy_preflight_exits_three(tmp_path, monkeypatch, capsys):
    """Preflight with failed adequacy returns the payload and writes no artifact."""
    failing = _copy_failing_adequacy()

    def failing_adequacy(_conn: Any) -> dict[str, Any]:
        return failing

    monkeypatch.setattr(four_arm_eval, "tuning_adequacy", failing_adequacy)

    code = four_arm_eval.main(
        ["--track", "committed", "--preflight-only", "--out-dir", str(tmp_path / "out")]
    )

    assert code == 3
    assert json.loads(capsys.readouterr().out) == failing
    assert not (tmp_path / "out").exists()


def test_default_arm_snapshot_mismatch_fails_the_run(tmp_path, monkeypatch, capsys):
    """A default hybrid arm that misses the held-out snapshot refuses to write."""

    def mismatch(_split_results: Any) -> dict[str, Any]:
        return {"matches": False, "abs_diff": 1e-6}

    monkeypatch.setattr(four_arm_eval, "default_proof", mismatch)
    out = tmp_path / "out"

    code = four_arm_eval.main(["--track", "committed", "--out-dir", str(out)])

    assert code == 1
    assert (
        "default hybrid arm does not reproduce the held-out snapshot "
        "(abs diff 0.000001000000); refusing to continue" in capsys.readouterr().err
    )
    assert not out.exists()
    with pytest.raises(ValueError, match="does not reproduce the held-out snapshot"):
        four_arm_eval.run_committed_track()


def test_tampered_fixture_is_refused_before_any_write(tmp_path, monkeypatch, capsys):
    """A changed fixture hash refuses the run before writing any artifact."""
    original_path = four_arm_eval.FIXTURE_PATH
    assert four_arm_eval.sha256_file(original_path) == four_arm_eval.FIXTURE_SHA256
    tampered = tmp_path / "queries.json"
    tampered.write_bytes(original_path.read_bytes() + b" ")
    monkeypatch.setattr(four_arm_eval, "FIXTURE_PATH", tampered)

    code = four_arm_eval.main(["--track", "committed", "--out-dir", str(tmp_path / "out")])

    assert code == 2
    assert "SHA-256 changed" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()
    assert four_arm_eval.sha256_file(original_path) == four_arm_eval.FIXTURE_SHA256


def test_non_finite_floats_are_refused_and_negative_zero_is_normalized():
    """Non-finite floats are refused while negative zero serializes as positive zero."""
    for value in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError, match="non-finite"):
            four_arm_eval.round_floats({"a": value})

    negative = four_arm_eval.round_floats(-1e-12)
    assert negative == 0.0
    assert math.copysign(1.0, negative) == 1.0
    negative_zero = four_arm_eval.round_floats(-0.0)
    assert negative_zero == 0.0
    assert math.copysign(1.0, negative_zero) == 1.0
    # Tuples stay tuples: round_floats recurses without coercing container types.
    assert four_arm_eval.round_floats(
        {"a": [1.1234567890123, (2.50000000049, 3)], "b": True, "c": None, "d": "x"}
    ) == {"a": [1.123456789, (2.5, 3)], "b": True, "c": None, "d": "x"}


def test_missing_sqlite_vec_fails_clearly(monkeypatch, capsys):
    """A missing sqlite-vec extension exits 1 with an install remedy."""

    def no_spec(_name: str) -> None:
        return None

    monkeypatch.setattr(
        four_arm_eval, "importlib", SimpleNamespace(util=SimpleNamespace(find_spec=no_spec))
    )

    with pytest.raises(SystemExit) as excinfo:
        four_arm_eval.build_committed_db()

    assert excinfo.value.code == 1
    assert "sqlite-vec is required for the committed track" in capsys.readouterr().err


def _seed_personal_corpus(tmp_path: Path) -> Path:
    """Create a minimal approved corpus with one markdown note."""
    root = tmp_path / "corpus"
    (root / "notes").mkdir(parents=True)
    (root / "notes" / "a.md").write_text("# note\n", encoding="utf-8")
    return root


def test_failed_personal_stage_is_recorded_as_insufficient(
    tmp_path, monkeypatch, committed_artifact
):
    """A failing personal stage records stage_failed and never runs the eval stage."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    root = _seed_personal_corpus(tmp_path)
    stages: list[str] = []

    def failing_runner(command: Any, timeout: int) -> Any:
        assert timeout > 0
        stages.append(command.stage)
        return SimpleNamespace(
            returncode=1 if command.stage == "index_embed" else 0,
            stderr="embedding exploded",
            stdout="{}",
        )

    monkeypatch.setattr(harrier_eval, "run_command", failing_runner)

    code, artifact = four_arm_eval.run_personal_track(
        out_dir=tmp_path,
        scratch_root=tmp_path / "scratch",
        corpus=(root,),
        run_stages=True,
    )

    assert code == 3
    assert stages == ["collection_add_1", "index_update", "index_embed"]
    personal = artifact["tracks"]["personal_corpus"]
    assert personal["status"] == "insufficient"
    assert personal["reason"] == "stage_failed"
    # Details are redacted to text before serialization, including dicts.
    assert personal["detail"] == (
        "{'stage': 'index_embed', 'error': 'index_embed failed with exit 1: embedding exploded'}"
    )
    assert personal["corpus"] is None
    assert personal["main_pair"] is None
    assert personal["arms"] == {}
    assert artifact["decision"] == "keep-default"
    assert artifact["evidence_status"] == "insufficient"
    assert artifact["defaults_changed"] is False
    assert artifact["rule"]["conditions"]["personal_track_ran"] is False
    verdict_lines = (tmp_path / "27-VERDICT.md").read_text(encoding="utf-8").splitlines()
    assert "**Reasons:** personal_track_insufficient:stage_failed" in verdict_lines


def test_eval_stage_without_run_path_is_recorded_as_insufficient(
    tmp_path, monkeypatch, committed_artifact
):
    """A successful eval stage without a saved run_path is recorded as stage_failed."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    root = _seed_personal_corpus(tmp_path)
    stages: list[str] = []

    def silent_runner(command: Any, timeout: int) -> Any:
        assert timeout > 0
        stages.append(command.stage)
        return SimpleNamespace(returncode=0, stderr="", stdout=json.dumps({"ok": True}))

    monkeypatch.setattr(harrier_eval, "run_command", silent_runner)

    code, artifact = four_arm_eval.run_personal_track(
        out_dir=tmp_path,
        scratch_root=tmp_path / "scratch",
        corpus=(root,),
        run_stages=True,
    )

    assert code == 3
    assert stages == ["collection_add_1", "index_update", "index_embed", "eval"]
    personal = artifact["tracks"]["personal_corpus"]
    assert personal["status"] == "insufficient"
    assert personal["reason"] == "stage_failed"
    assert "'stage': 'eval'" in personal["detail"]
    assert "run_path" in personal["detail"]


def test_llm_anchor_gguf_must_be_an_existing_absolute_path(tmp_path, monkeypatch, capsys):
    """A relative or missing GGUF path is refused before any embedder loads."""

    def fail(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("the GGUF refusal must not load an embedder")

    monkeypatch.setattr(sif_eval, "_load_embedder", fail)

    for bad in (Path("relative.gguf"), tmp_path / "missing.gguf"):
        code, artifact = four_arm_eval.run_personal_track(
            out_dir=tmp_path,
            scratch_root=tmp_path / "scratch",
            saved_run=tmp_path / "scratch" / "saved.json",
            db=tmp_path / "scratch" / "personal.db",
            llm_anchor_gguf=bad,
        )
        assert code == 2
        assert artifact == {}
        assert "--llm-anchor-gguf must be an existing absolute path" in capsys.readouterr().err
        assert not (tmp_path / "anchor-verdict.json").exists()


def test_llm_anchor_gguf_is_refused_before_the_stage_budget(tmp_path, monkeypatch, capsys):
    """A bad --llm-anchor-gguf refuses before any personal stage runs (WR-07)."""
    root = _seed_personal_corpus(tmp_path)

    def boom(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("the GGUF refusal must not run a stage")

    monkeypatch.setattr(harrier_eval, "run_command", boom)
    code, artifact = four_arm_eval.run_personal_track(
        out_dir=tmp_path,
        scratch_root=tmp_path / "scratch",
        corpus=(root,),
        run_stages=True,
        llm_anchor_gguf=tmp_path / "missing.gguf",
    )

    assert (code, artifact) == (2, {})
    assert "--llm-anchor-gguf must be an existing absolute path" in capsys.readouterr().err
    assert not (tmp_path / "scratch").exists()


def test_unavailable_embedder_is_recorded_as_insufficient(
    tmp_path, monkeypatch, committed_artifact
):
    """A missing embedder is recorded as no_embedder without a fabricated verdict."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    conn = four_arm_eval.build_committed_db()
    saved = _bench_saved_run(conn)
    saved_path = tmp_path / "saved.json"
    write_saved_run(saved, saved_path)

    @contextlib.contextmanager
    def fake_open(_path: Any, _cls: Any) -> Any:
        yield SimpleNamespace(connection=conn)

    def no_embedder(*_args: Any, **_kwargs: Any) -> Any:
        raise click.ClickException("no embedder: model cache is empty")

    monkeypatch.setattr(error_handling, "open_initialized_database", fake_open)
    monkeypatch.setattr(sif_eval, "_load_embedder", no_embedder)
    try:
        code, artifact = four_arm_eval.run_personal_track(
            out_dir=tmp_path,
            scratch_root=tmp_path / "scratch",
            saved_run=saved_path,
            db=tmp_path / "scratch" / "personal.db",
        )
        assert code == 3
        personal = artifact["tracks"]["personal_corpus"]
        assert personal["status"] == "insufficient"
        assert personal["reason"] == "no_embedder"
        assert personal["detail"] == "no embedder: model cache is empty"
        assert artifact["decision"] == "keep-default"
        assert artifact["defaults_changed"] is False
    finally:
        conn.close()


def test_unopenable_index_is_recorded_as_a_database_failure(
    tmp_path, monkeypatch, committed_artifact
):
    """A DB-open failure is recorded as stage_failed/database_open, never no_embedder (WR-11)."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    conn = four_arm_eval.build_committed_db()
    saved = _bench_saved_run(conn)
    conn.close()
    saved_path = tmp_path / "saved.json"
    write_saved_run(saved, saved_path)

    @contextlib.contextmanager
    def broken_open(_path: Any, _cls: Any) -> Any:
        raise click.ClickException(
            "Cannot open index database at /private/tmp/x.db: permission denied"
        )
        yield  # pragma: no cover

    monkeypatch.setattr(error_handling, "open_initialized_database", broken_open)
    code, artifact = four_arm_eval.run_personal_track(
        out_dir=tmp_path,
        scratch_root=tmp_path / "scratch",
        saved_run=saved_path,
        db=tmp_path / "scratch" / "personal.db",
    )

    assert code == 3
    personal = artifact["tracks"]["personal_corpus"]
    assert personal["status"] == "insufficient"
    assert personal["reason"] == "stage_failed"
    assert "database_open" in personal["detail"]
    assert "permission denied" in personal["detail"]
    assert "/private" not in personal["detail"]


def test_dimension_mismatch_is_recorded_with_its_own_reason(
    tmp_path, monkeypatch, committed_artifact
):
    """The identity check's ClickException is not reported as no_embedder (WR-11)."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    conn = four_arm_eval.build_committed_db()
    saved = _bench_saved_run(conn)
    saved_path = tmp_path / "saved.json"
    write_saved_run(saved, saved_path)

    @contextlib.contextmanager
    def fake_open(_path: Any, _cls: Any) -> Any:
        yield SimpleNamespace(connection=conn)

    def fake_embedder(*_args: Any, **_kwargs: Any) -> Any:
        return SimpleNamespace(model=None), 32, None, object()

    def mismatch(_db: Any, _identity: Any) -> Any:
        raise click.ClickException("Embedder identity mismatch: stored width 32, current 64")

    monkeypatch.setattr(error_handling, "open_initialized_database", fake_open)
    monkeypatch.setattr(sif_eval, "_load_embedder", fake_embedder)
    monkeypatch.setattr(sif_eval, "_search_identity_check", mismatch)
    try:
        code, artifact = four_arm_eval.run_personal_track(
            out_dir=tmp_path,
            scratch_root=tmp_path / "scratch",
            saved_run=saved_path,
            db=tmp_path / "scratch" / "personal.db",
        )
    finally:
        conn.close()

    assert code == 3
    personal = artifact["tracks"]["personal_corpus"]
    assert personal["status"] == "insufficient"
    assert personal["reason"] == "embedder_identity_mismatch"
    assert "stored width 32" in personal["detail"]


def test_unresolved_saved_target_is_recorded_with_its_reason(
    tmp_path, monkeypatch, committed_artifact
):
    """A saved query target missing from the index is recorded, not guessed."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    conn = four_arm_eval.build_committed_db()
    saved = _bench_saved_run(conn)
    missing = replace(
        saved,
        queries=[
            replace(
                saved.queries[0],
                target_doc_id="__missing_target__",
                target_path="/none/__missing__.md",
            ),
            *saved.queries[1:],
        ],
    )
    missing_path = tmp_path / "missing.json"
    write_saved_run(missing, missing_path)

    @contextlib.contextmanager
    def fake_open(_path: Any, _cls: Any) -> Any:
        yield SimpleNamespace(connection=conn)

    def fail(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("an unresolved target must not load an embedder")

    monkeypatch.setattr(error_handling, "open_initialized_database", fake_open)
    monkeypatch.setattr(sif_eval, "_load_embedder", fail)
    try:
        code, artifact = four_arm_eval.run_personal_track(
            out_dir=tmp_path,
            scratch_root=tmp_path / "scratch",
            saved_run=missing_path,
            db=tmp_path / "scratch" / "personal.db",
        )
        assert code == 3
        personal = artifact["tracks"]["personal_corpus"]
        assert personal["status"] == "insufficient"
        assert personal["reason"] == "saved_target_unresolved"
        assert personal["detail"] == (
            "Saved query 0 target is missing from the current index: document id "
            "'__missing_target__' was not found and path '[abs-path]' matches no current "
            "document; refusing to guess."
        )
        assert artifact["decision"] == "keep-default"
    finally:
        conn.close()


def test_invalid_saved_run_is_recorded_with_its_reason(tmp_path, monkeypatch, committed_artifact):
    """A structurally invalid saved run is recorded as saved_run_invalid."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)

    def invalid(*_args: Any, **_kwargs: Any) -> Any:
        raise ValueError("Invalid saved run field 'top_k': not an integer")

    monkeypatch.setattr(personal_bench, "load_saved_run", invalid)

    code, artifact = four_arm_eval.run_personal_track(
        out_dir=tmp_path,
        scratch_root=tmp_path / "scratch",
        saved_run=tmp_path / "scratch" / "saved.json",
        db=tmp_path / "scratch" / "personal.db",
    )

    assert code == 3
    personal = artifact["tracks"]["personal_corpus"]
    assert personal["status"] == "insufficient"
    assert personal["reason"] == "saved_run_invalid"
    assert "Invalid saved run field 'top_k'" in personal["detail"]
    assert artifact["decision"] == "keep-default"


def test_internal_replay_value_error_is_never_recorded_as_insufficient(
    tmp_path, monkeypatch, capsys, committed_artifact
):
    """A ValueError from the replay's own invariants fails loudly, not as evidence (WR-08)."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    artifact_path = tmp_path / "anchor-verdict.json"
    before = artifact_path.read_bytes()
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    conn = four_arm_eval.build_committed_db()
    try:
        saved = _bench_saved_run(conn)
        saved_path = scratch / "saved.json"
        write_saved_run(saved, saved_path)

        @contextlib.contextmanager
        def fake_open(_path: Any, _cls: Any) -> Any:
            yield SimpleNamespace(connection=conn)

        def fake_embedder(*_args: Any, **_kwargs: Any) -> Any:
            return SimpleNamespace(model=object()), 32, None, None

        def internal_bug(**_kwargs: Any) -> Any:
            raise ValueError("saved queries and both metric series must have equal lengths")

        monkeypatch.setattr(error_handling, "open_initialized_database", fake_open)
        monkeypatch.setattr(sif_eval, "_load_embedder", fake_embedder)
        monkeypatch.setattr(four_arm_eval, "build_literal_arms", lambda *_args, **_kwargs: {})
        monkeypatch.setattr(four_arm_eval, "replay_personal_track", internal_bug)

        code = four_arm_eval.main(
            [
                "--track",
                "personal",
                "--scratch-root",
                str(scratch),
                "--saved-run",
                str(saved_path),
                "--db",
                str(scratch / "personal.db"),
                "--out-dir",
                str(tmp_path),
            ]
        )
    finally:
        conn.close()

    assert code == 1
    assert (
        "FAIL: saved queries and both metric series must have equal lengths"
        in capsys.readouterr().err
    )
    assert artifact_path.read_bytes() == before


def test_insufficient_detail_redacts_home_roots_and_absolute_paths():
    """Insufficient details redact home, corpus roots and absolute paths."""
    fake_root = Path("/opt/nonexistent-corpus")
    detail = f"failed under {fake_root} and {Path.home()}/x plus /private/tmp/y; relative ok"
    expected = "failed under nonexistent-corpus and [home][abs-path] plus [abs-path] relative ok"

    assert four_arm_eval.redact_paths(detail, roots=(fake_root,)) == expected
    assert four_arm_eval.redact_paths(None) == ""
    assert four_arm_eval.redact_paths(12) == "12"
    block = four_arm_eval.insufficient_personal_block(
        "no_approved_corpus", detail, roots=(fake_root,)
    )
    assert block["detail"] == expected
    assert str(Path.home()) not in block["detail"]
    assert "/private" not in block["detail"]
    assert str(fake_root) not in block["detail"]
    assert four_arm_eval.insufficient_personal_block("no_approved_corpus")["detail"] is None
    with pytest.raises(ValueError, match="unknown insufficient reason"):
        four_arm_eval.insufficient_personal_block("bogus")


def test_insufficient_detail_redacts_windows_absolute_and_unc_paths():
    """Windows drive-letter and UNC paths are absolute and must be redacted too (WR-04)."""
    detail = (
        r"failed at C:\Users\Public\secret\note.md, D:\data\corpus\a.md "
        r"and \\server\share\x.md; relative ok"
    )
    redacted = four_arm_eval.redact_paths(detail)

    assert redacted == "failed at [abs-path] [abs-path] and [abs-path] relative ok"
    assert redacted.count("[abs-path]") == 3
    for leak in ("secret", "corpus", "server", "share"):
        assert leak not in redacted
    block = four_arm_eval.insufficient_personal_block("no_approved_corpus", detail)
    assert block["detail"] == redacted


def test_personal_track_refusals_exit_two(tmp_path, capsys):
    """Unknown reason, outside-scratch paths and missing modes are refused with exit 2."""
    code, artifact = four_arm_eval.run_personal_track(
        scratch_root=tmp_path / "a", insufficient_reason="bogus"
    )
    assert (code, artifact) == (2, {})
    assert "REFUSED: unknown insufficient reason" in capsys.readouterr().err

    outside = tmp_path / "outside.db"
    scratch = tmp_path / "b"
    code, artifact = four_arm_eval.run_personal_track(
        scratch_root=scratch, db=outside, saved_run=scratch / "x.json"
    )
    assert (code, artifact) == (2, {})
    assert "refusing path outside the scratch root" in capsys.readouterr().err
    assert not outside.exists()
    assert not scratch.exists()

    code, artifact = four_arm_eval.run_personal_track(scratch_root=tmp_path / "c")
    assert (code, artifact) == (2, {})
    assert "needs --insufficient-reason" in capsys.readouterr().err

    code = four_arm_eval.main(
        [
            "--track",
            "personal",
            "--scratch-root",
            str(tmp_path / "d"),
            "--out-dir",
            str(tmp_path / "out"),
        ]
    )
    assert code == 2
    assert "REFUSED: --track personal needs" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_personal_merge_without_a_committed_artifact_is_refused(tmp_path, capsys):
    """Merging a personal block refuses when no committed artifact exists."""
    with pytest.raises(RuntimeError, match="no committed artifact"):
        four_arm_eval.merge_personal(
            out_dir=tmp_path,
            personal=four_arm_eval.insufficient_personal_block("no_approved_corpus"),
        )
    assert list(tmp_path.iterdir()) == []

    code = four_arm_eval.main(
        [
            "--track",
            "personal",
            "--scratch-root",
            str(tmp_path / "scratch"),
            "--out-dir",
            str(tmp_path),
            "--insufficient-reason",
            "no_approved_corpus",
        ]
    )
    assert code == 2
    assert "REFUSED: no committed artifact" in capsys.readouterr().err
    assert [p.name for p in tmp_path.iterdir()] == ["scratch"]


def test_personal_run_refuses_before_the_budget_without_a_committed_artifact(
    tmp_path, monkeypatch, capsys
):
    """A run that could not merge refuses before any stage or replay work (WR-12)."""
    root = _seed_personal_corpus(tmp_path)

    def boom(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("no stage may run before the committed artifact check")

    monkeypatch.setattr(harrier_eval, "run_command", boom)
    with pytest.raises(RuntimeError, match="no committed artifact"):
        four_arm_eval.run_personal_track(
            out_dir=tmp_path,
            scratch_root=tmp_path / "scratch",
            corpus=(root,),
            run_stages=True,
        )
    with pytest.raises(RuntimeError, match="no committed artifact"):
        four_arm_eval.run_personal_track(
            out_dir=tmp_path,
            scratch_root=tmp_path / "scratch-two",
            saved_run=tmp_path / "saved.json",
            db=tmp_path / "scratch-two" / "personal.db",
        )
    assert not (tmp_path / "scratch").exists()
    assert not (tmp_path / "scratch-two").exists()

    code = four_arm_eval.main(
        [
            "--track",
            "personal",
            "--scratch-root",
            str(tmp_path / "scratch-three"),
            "--corpus",
            str(root),
            "--run-stages",
            "--out-dir",
            str(tmp_path),
        ]
    )
    assert code == 2
    assert "REFUSED: no committed artifact" in capsys.readouterr().err


def test_personal_stage_prints_the_eval_run_path_before_merging(
    tmp_path, monkeypatch, capsys, committed_artifact
):
    """The eval stage's saved run is surfaced so a refused merge stays replayable (WR-12)."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    root = _seed_personal_corpus(tmp_path)
    run_path = str(tmp_path / "scratch" / "run.json")

    def runner(command: Any, timeout: int) -> Any:
        assert timeout > 0
        stdout = json.dumps({"run_path": run_path}) if command.stage == "eval" else "{}"
        return SimpleNamespace(returncode=0, stderr="", stdout=stdout)

    monkeypatch.setattr(harrier_eval, "run_command", runner)
    monkeypatch.setattr(four_arm_eval, "_replay_saved_personal", lambda **_kwargs: (3, {}))
    code, _artifact = four_arm_eval.run_personal_track(
        out_dir=tmp_path,
        scratch_root=tmp_path / "scratch",
        corpus=(root,),
        run_stages=True,
    )

    assert code == 3
    assert f"personal eval saved run: {run_path}" in capsys.readouterr().err


def test_personal_stage_oserror_exits_one(tmp_path, monkeypatch, capsys, committed_artifact):
    """An OSError from a stage runner maps to exit 1 through main without writing evidence."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    root = _seed_personal_corpus(tmp_path)

    def boom(_command: Any, timeout: int) -> Any:
        assert timeout > 0
        raise OSError("spawn failed")

    monkeypatch.setattr(harrier_eval, "run_command", boom)

    code = four_arm_eval.main(
        [
            "--track",
            "personal",
            "--scratch-root",
            str(tmp_path / "scratch"),
            "--corpus",
            str(root),
            "--run-stages",
            "--out-dir",
            str(tmp_path),
        ]
    )

    assert code == 1
    assert "FAIL: spawn failed" in capsys.readouterr().err
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == before


def test_report_renders_the_personal_block_gate_rows(tmp_path, committed_artifact):
    """The report renders the personal track's gate, cost and diagnostic rows."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    conn = four_arm_eval.build_committed_db()
    try:
        saved = _bench_saved_run(conn)
        arms = _literal_arms(conn)
        block = four_arm_eval.replay_personal_track(
            conn=conn, saved=saved, search_fns=arms, corpus_label="bench"
        )
    finally:
        conn.close()
    # The personal anchor arm is the literal injected-terms arm, not the
    # shipped ``anchor:`` route, and its cost row must say so (WR-10).
    assert block["costs"]["anchor"]["anchor_source"] == (
        "derive_rule_anchors (pure function, injected via SearchOptions.anchor_terms)"
    )
    code, artifact = four_arm_eval.merge_personal(out_dir=tmp_path, personal=block)
    report = (tmp_path / "27-VERDICT.md").read_text(encoding="utf-8")

    assert code == 3
    assert artifact["decision"] == "keep-default"
    lines = report.splitlines()
    for expected in (
        "| title | 10 | 0.063093 | 0.100000 | True | False |",
        "| body | 10 | 0.000000 | 0.100000 | True | False |",
        "| en | 15 | 0.042062 | 0.066667 | True | False |",
        "| zh | 5 | 0.000000 | 0.200000 | False | False |",
        "| title | en | 10 | 0.063093 | 0.100000 | True | False |",
        "| body | en | 5 | 0.000000 | 0.200000 | False | False |",
        "| body | zh | 5 | 0.000000 | 0.200000 | False | False |",
        "| lex | None | 0 | 0 | None |",
        "| anchor | rules | 0 | 0 | None |",
        "Insufficient groups (N < 10): language=zh, leg=body/language=en, leg=body/language=zh",
        "- status: not_run; enters decision: False",
    ):
        assert expected in lines


def test_llm_diagnostic_arm_tallies_fallback_reasons():
    """A failing LLM generator increments fallback_reasons without entering the decision."""
    conn = four_arm_eval.build_committed_db()
    try:
        saved = _bench_saved_run(conn)
        arms = _literal_arms(conn)

        class _FlakyGenerator(_FakeGenerator):
            """Scripted generator whose every third attempt fails."""

            def __init__(self) -> None:
                super().__init__()
                self.attempts = 0

            def generate(self, _prompt: str) -> str:
                self.attempts += 1
                if self.attempts % 3 == 1:
                    raise ValueError("generator exploded")
                return super().generate(_prompt)

        flaky = _FlakyGenerator()
        resolver = AnchorResolver(conn, SimpleNamespace(anchor_backend="gguf"), generator=flaky)
        block = four_arm_eval.replay_personal_track(
            conn=conn,
            saved=saved,
            search_fns=arms,
            corpus_label="bench",
            llm_resolver=resolver,
        )
    finally:
        conn.close()

    assert flaky.attempts == 56
    assert flaky.calls == 37
    assert len(saved.queries) == 56
    diagnostic = block["llm_generator_arm"]
    assert diagnostic["status"] == "ran"
    assert diagnostic["backend"] == "gguf"
    assert diagnostic["enters_decision"] is False
    assert diagnostic["costs"]["fallback_reasons"] == {"generation_failed": 19}
    assert diagnostic["costs"]["generator_calls"] == 56
    assert diagnostic["costs"]["cache_hits"] == 0


def test_required_languages_reach_the_eval_stage_command(tmp_path):
    """--require-language reaches the eval stage argv without changing earlier stages."""
    root = tmp_path / "corpus"
    db = tmp_path / "scratch" / "personal.db"
    plain = four_arm_eval.build_personal_commands(sys.executable, db, (root,))
    wide = four_arm_eval.build_personal_commands(
        sys.executable, db, (root,), require_languages=("en", "zh")
    )

    assert [c.stage for c in wide] == ["collection_add_1", "index_update", "index_embed", "eval"]
    assert [c.argv for c in plain[:3]] == [c.argv for c in wide[:3]]
    assert plain[-1].argv[6:] == ["eval", "--personal", "--all", "--min-heldout", "101", "--json"]
    assert wide[-1].argv[6:] == [
        "eval",
        "--personal",
        "--all",
        "--min-heldout",
        "101",
        "--require-language",
        "en",
        "--require-language",
        "zh",
        "--json",
    ]


def test_committed_json_prints_one_machine_summary(tmp_path, capsys):
    """--json emits a single machine summary with repository-relative output paths."""
    code = four_arm_eval.main(["--track", "committed", "--out-dir", str(tmp_path), "--json"])

    assert code == 3
    out = capsys.readouterr().out
    assert json.loads(out) == {
        "decision": "keep-default",
        "evidence_status": "insufficient",
        "artifact": "<out-dir>/anchor-verdict.json",
        "csv": "<out-dir>/four-arm-delta.csv",
        "report": "<out-dir>/27-VERDICT.md",
    }
    assert len(out.strip().splitlines()) == 7
    assert str(tmp_path) not in out


# --- Nyquist validation gaps, second pass (Phase 27) ---


def test_personal_merge_refuses_an_artifact_without_a_committed_track(tmp_path, capsys):
    """A hand-written artifact with no committed track is refused without being replaced."""
    instrument_sha = four_arm_eval.sha256_file(SCRIPTS_DIR / "four_arm_eval.py")
    hand_written = {
        "decision": "keep-default",
        "reproducibility": {"instrument_sha256": instrument_sha},
    }
    (tmp_path / "anchor-verdict.json").write_text(json.dumps(hand_written), encoding="utf-8")

    with pytest.raises(RuntimeError, match="has no committed track"):
        four_arm_eval.merge_personal(
            out_dir=tmp_path,
            personal=four_arm_eval.insufficient_personal_block("no_approved_corpus"),
        )

    code = four_arm_eval.main(
        [
            "--track",
            "personal",
            "--scratch-root",
            str(tmp_path / "scratch"),
            "--out-dir",
            str(tmp_path),
            "--insufficient-reason",
            "no_approved_corpus",
        ]
    )
    assert code == 2
    err = capsys.readouterr().err
    assert "REFUSED: committed artifact at" in err
    assert "has no committed track; run --track committed first" in err
    assert sorted(p.name for p in tmp_path.iterdir()) == ["anchor-verdict.json", "scratch"]
    assert (
        json.loads((tmp_path / "anchor-verdict.json").read_text(encoding="utf-8")) == hand_written
    )


def test_personal_json_prints_one_machine_summary_after_a_failed_stage(
    tmp_path, monkeypatch, capsys, committed_artifact
):
    """A failed personal stage still emits one machine summary with <out-dir> paths."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    root = _seed_personal_corpus(tmp_path)

    def failing_runner(_command: Any, timeout: int) -> Any:
        assert timeout > 0
        return SimpleNamespace(returncode=1, stderr="embedding exploded", stdout="{}")

    monkeypatch.setattr(harrier_eval, "run_command", failing_runner)

    code, _artifact = four_arm_eval.run_personal_track(
        out_dir=tmp_path,
        scratch_root=tmp_path / "scratch",
        corpus=(root,),
        run_stages=True,
        output_json=True,
    )

    assert code == 3
    out = capsys.readouterr().out
    assert json.loads(out) == {
        "artifact": "<out-dir>/anchor-verdict.json",
        "csv": "<out-dir>/four-arm-delta.csv",
        "decision": "keep-default",
        "evidence_status": "insufficient",
        "report": "<out-dir>/27-VERDICT.md",
    }
    assert len(out.strip().splitlines()) == 7
    assert str(tmp_path) not in out


def test_small_per_leg_group_is_named_in_insufficient_groups():
    """A per-leg group below the suppression floor is named as insufficient."""
    conn = four_arm_eval.build_committed_db()
    try:
        saved = _bench_saved_run(conn)
        arms = _literal_arms(conn)
        body = [record for record in saved.queries if record.leg == "body"]
        title = [record for record in saved.queries if record.leg == "title"]
        block = four_arm_eval.replay_personal_track(
            conn=conn,
            saved=replace(saved, queries=[*title, *body[:12]]),
            search_fns=arms,
            corpus_label="bench",
        )
    finally:
        conn.close()

    assert {leg: gate["n"] for leg, gate in block["per_leg"].items()} == {"title": 10, "body": 3}
    assert "leg=body" in block["insufficient_groups"]
    assert "leg=title" not in block["insufficient_groups"]
    assert block["per_leg"]["body"]["sufficient"] is False


def test_report_renders_a_ran_llm_diagnostic_arm(tmp_path, committed_artifact):
    """The report renders the LLM diagnostic arm's status and cost rows when it ran."""
    four_arm_eval.write_committed_artifact(committed_artifact, out_dir=tmp_path)
    conn = four_arm_eval.build_committed_db()
    try:
        saved = _bench_saved_run(conn)
        arms = _literal_arms(conn)
        resolver = AnchorResolver(
            conn, SimpleNamespace(anchor_backend="gguf"), generator=_FakeGenerator()
        )
        block = four_arm_eval.replay_personal_track(
            conn=conn, saved=saved, search_fns=arms, corpus_label="bench", llm_resolver=resolver
        )
    finally:
        conn.close()
    code, _artifact = four_arm_eval.merge_personal(out_dir=tmp_path, personal=block)
    lines = (tmp_path / "27-VERDICT.md").read_text(encoding="utf-8").splitlines()

    assert code == 3
    assert block["llm_generator_arm"]["costs"] == {
        "backend": "gguf",
        "cache_hit_rate": 0.0,
        "cache_hits": 0,
        "fallback_reasons": {},
        "generator_calls": 56,
    }
    assert "- status: ran; enters decision: False" in lines
    assert (
        "- backend: gguf; generator_calls: 56; cache_hits: 0; cache_hit_rate: 0.0; "
        "fallback_reasons: {}" in lines
    )


def test_limitation_text_names_both_sides_of_the_heldout_floor():
    """The limitation text distinguishes held-out N at or above versus below 101
    and speaks for the committed track only.
    """
    at_or_above = (
        "The committed bench fixture has {} held-out queries, at or above "
        "the 101 needed for a 0.01 mean-delta win."
    )
    below = (
        "The committed bench fixture has 20 held-out queries, below the "
        "101 needed for a 0.01 mean-delta win, so only "
        "keep-default or insufficient-evidence is reachable from this track."
    )

    assert four_arm_eval.build_limitation(101) == at_or_above.format(101)
    assert four_arm_eval.build_limitation(114) == at_or_above.format(114)
    assert four_arm_eval.build_limitation(20) == below
    for heldout_n in (20, 101, 114):
        assert "personal" not in four_arm_eval.build_limitation(heldout_n)
