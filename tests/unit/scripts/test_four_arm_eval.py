"""Unit battery for the Phase 27 four-arm anchor evidence runbook (EVL-01..05).

Pure-function and committed-track tests. Nothing here loads a real model or
runs the ``sif`` CLI: the committed fixture track runs in-process on the
deterministic ``ConceptEmbedder`` substrate, and every artifact write targets a
``tmp_path``. The real ARTIFACT_PATH is never written.
"""

from __future__ import annotations

import copy
import csv
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest

from sif.search.personal_bench import GateResult


REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "scripts"

EXPECTED_COLUMNS = [
    "query",
    "category",
    "split",
    "lex_ndcg_at_10",
    "anchor_ndcg_at_10",
    "delta_anchor_minus_lex",
    "helped",
    "hurt",
    "unchanged",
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
