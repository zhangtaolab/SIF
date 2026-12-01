#!/usr/bin/env python3
"""Four-arm anchor evidence runbook (Phase 27, EVL-01..05).

Offline, zero-model evidence instrument for the v1.3 anchor verdict. It drives
the committed bench fixture through the shipped ``SearchPipeline`` (four arms
plus a diagnostic ``vec:``+anchor arm), reuses ``SearchEvaluator`` for the
per-query metrics, ``noise_gate`` for every gate mean, and writes three
same-source artifacts: ``bench/anchor-verdict.json`` (authoritative),
``bench/four-arm-delta.csv`` and ``27-VERDICT.md``.

The committed fixture track is a reproducible comparison only: at held-out
N=20 the 1/N noise floor is 0.05, so a 0.01 mean-delta win is structurally
unreachable. The personal-corpus track (N>=101) is the verdict track; this
module keeps it an explicit ``not_run`` block here.

This module is stdlib-only at import time. ``sif`` and ``tests`` imports are
deferred into the helpers so importing the runbook never pulls the search
stack, the test harness, or a model. It is a Phase 27 evidence runbook, not a
product code path.
"""

from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import importlib.util
import io
import json
import math
import sqlite3
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


try:  # Running as ``python scripts/four_arm_eval.py``: scripts/ is sys.path[0].
    import harrier_eval
except ImportError:  # Imported as ``scripts.four_arm_eval`` or spec-loaded.
    from scripts import harrier_eval

# ``python scripts/four_arm_eval.py`` and spec-loading must both import
# ``tests.support.bench``; the repo root is not on sys.path in the second case.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


PHASE_DIR = PROJECT_ROOT / ".planning" / "phases" / "27-evidence-gate-verdict"
ARTIFACT_PATH = PHASE_DIR / "bench" / "anchor-verdict.json"
CSV_PATH = PHASE_DIR / "bench" / "four-arm-delta.csv"
REPORT_PATH = PHASE_DIR / "27-VERDICT.md"
DEFAULT_SCRATCH_ROOT = PROJECT_ROOT / ".planning" / "tmp" / "phase-27"
FIXTURE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "bench" / "queries.json"
CORPUS_ROOT = PROJECT_ROOT / "tests" / "fixtures" / "bench" / "corpus"
SNAPSHOT_PATH = PROJECT_ROOT / "tests" / "fixtures" / "bench" / "heldout_defaults.json"
PHASE25_VERDICT_PATH = (
    PROJECT_ROOT
    / ".planning"
    / "phases"
    / "25-contract-freeze-feasibility-spike"
    / "bench"
    / "spike-verdict.json"
)
FIXTURE_SHA256 = "90a3b0652abe8cfb4d4017d8ea52b5745da5595f8e305d821703570820fefced"
PHASE25_REFERENCE_DELTA = 0.130203

EVAL_K = 10
EPSILON = 0.01
BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_SEED = 0
SUPPRESS_BELOW = 10
MIN_HELDOUT_FOR_EPSILON_WIN = 101
FLOAT_PRECISION = 9
SNAPSHOT_TOLERANCE = 1e-9

ARMS: tuple[str, ...] = ("lex", "anchor", "hybrid", "hybrid+anchor", "vec+anchor")
FOUR_ARMS: tuple[str, ...] = ("lex", "anchor", "hybrid", "hybrid+anchor")
DIAGNOSTIC_ARM = "vec+anchor"
MAIN_PAIR: tuple[str, str] = ("lex", "anchor")
SECONDARY_PAIR: tuple[str, str] = ("hybrid", "hybrid+anchor")
PROMOTABLE_ARMS: tuple[str, ...] = ("anchor",)

DECISION_ADOPT = "adopt"
DECISION_KEEP = "keep-default"
EVIDENCE_SUFFICIENT = "sufficient"
EVIDENCE_INSUFFICIENT = "insufficient"

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_REFUSED = 2
EXIT_INSUFFICIENT = 3

SPLITS: tuple[str, ...] = ("tuning", "heldout")

ARM_DEFINITIONS: dict[str, str] = {
    "lex": "BM25 lexical leg via the lex: route (no vector, no anchors).",
    "anchor": (
        "BM25 lexical leg via the anchor: route; zero-model rule anchors widen the FTS MATCH."
    ),
    "hybrid": "Default hybrid route: BM25 + vector fused by RRF, no anchors.",
    "hybrid+anchor": (
        "Diagnostic: default hybrid route with derive_rule_anchors injected via "
        "SearchOptions.anchor_terms (BM25 leg only)."
    ),
    "vec+anchor": (
        "Diagnostic: literal vec: route with anchor_terms injected; anchors are inert "
        "on the vector leg, so it equals a pure vec: arm."
    ),
}

CSV_COLUMNS: tuple[str, ...] = (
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
)

PAPER_NUMBERS_NOTE = (
    "The published anchor numbers (+0.11 to +0.19 nDCG, ~1.5 s/query, 158 queries) "
    "come from code-search benchmarks; they do not transfer to personal Markdown notes "
    "and must be re-measured on the local corpus."
)
LICENSE_NOTE = (
    "The LFM3 GGUF is not bundled in the wheel or sdist and is never downloaded "
    "automatically; users fetch it themselves. 'LFM Open License v1.0' Section 5 requires "
    "a separate commercial license for a Legal Entity with annual revenue of at least "
    "USD 10 million, and redistribution carries the obligation to include the license "
    "and NOTICE."
)


def _now() -> str:
    """UTC timestamp for artifact records."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _emit_err(line: str) -> None:
    """Write one failure/guard line to stderr."""
    sys.stderr.write(line + "\n")


def sha256_file(path: Path) -> str:
    """Return the SHA-256 hex digest of one file's bytes."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_fixture() -> dict[str, Any]:
    """Load the frozen bench fixture JSON."""
    with open(FIXTURE_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def split_fixture(fixture: Mapping[str, Any], split: str) -> dict[str, Any]:
    """Return a copy of the fixture keeping only one split's queries."""
    filtered = {key: value for key, value in fixture.items() if key != "queries"}
    filtered["queries"] = [
        query for query in fixture.get("queries", []) if query.get("split") == split
    ]
    return filtered


def round_floats(value: Any) -> Any:
    """Recursively round every float to ``FLOAT_PRECISION`` places.

    A rounded value that lands on zero is normalized to ``0.0`` so a rerun
    cannot produce ``-0.0``. Booleans are untouched (they are not numbers
    here); NaN and infinity raise ``ValueError`` rather than serialize.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            raise ValueError(f"refusing to serialize non-finite float: {value!r}")
        rounded = round(value, FLOAT_PRECISION)
        return 0.0 if rounded == 0 else rounded
    if isinstance(value, Mapping):
        return {key: round_floats(item) for key, item in value.items()}
    if isinstance(value, list):
        return [round_floats(item) for item in value]
    if isinstance(value, tuple):
        return tuple(round_floats(item) for item in value)
    return value


def content_digest(artifact: Mapping[str, Any]) -> str:
    """SHA-256 of the artifact with volatile and self-referential keys removed."""
    working = copy.deepcopy(dict(artifact))
    for key in ("generated_at", "environment", "latency", "reproducibility"):
        working.pop(key, None)
    payload = json.dumps(working, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ArmResult:
    """One arm's per-query evaluations, aggregate report, and query items."""

    evaluations: list[Any]
    report: Any
    items: list[Any]


def evaluate_arm(split: str, search_fn: Callable[[str], list[Any]]) -> ArmResult:
    """Evaluate one arm on one split; metrics from per-query, latency from report."""
    from sif.search.benchmark import SearchEvaluator  # noqa: PLC0415 - deferred sif import

    evaluator = SearchEvaluator(
        split_fixture(load_fixture(), split),
        fixture_path=FIXTURE_PATH,
    )
    evaluations = evaluator.evaluate_per_query(search_fn, k=EVAL_K)
    report = evaluator.report(search_fn, k=EVAL_K, clock=time.perf_counter)
    return ArmResult(evaluations=evaluations, report=report, items=evaluator.query_items)


def build_committed_db() -> sqlite3.Connection:
    """Build the deterministic in-memory bench index, failing clearly without sqlite-vec."""
    if importlib.util.find_spec("sqlite_vec") is None:
        _emit_err(
            "FAIL: sqlite-vec is required for the committed track; "
            "install the dev environment (uv sync --extra dev --extra embed)",
        )
        raise SystemExit(EXIT_FAIL)
    from tests.support.bench import ConceptEmbedder, build_bench_db  # noqa: PLC0415

    return build_bench_db(CORPUS_ROOT, ConceptEmbedder())


def build_committed_arms(
    conn: sqlite3.Connection,
) -> tuple[dict[str, Callable[[str], list[Any]]], dict[str, Any]]:
    """Build one hoisted pipeline per arm; anchors enter only via SearchOptions."""
    from sif.core.models import SearchOptions  # noqa: PLC0415 - deferred sif import
    from sif.search.anchor import derive_rule_anchors  # noqa: PLC0415 - deferred sif import
    from sif.search.hybrid import SearchPipeline  # noqa: PLC0415 - deferred sif import
    from tests.support.bench import EMBEDDING_DIM, ConceptEmbedder  # noqa: PLC0415

    options = SearchOptions(limit=EVAL_K, include_content=False, include_highlights=False)
    pipelines = {
        arm: SearchPipeline(conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM)
        for arm in ARMS
    }

    def _lex(query: str) -> list[Any]:
        return pipelines["lex"].search(f"lex:{query}", options)

    def _anchor(query: str) -> list[Any]:
        return pipelines["anchor"].search(f"anchor:{query}", options)

    def _hybrid(query: str) -> list[Any]:
        return pipelines["hybrid"].search(query, options)

    def _hybrid_anchor(query: str) -> list[Any]:
        anchored = replace(options, anchor_terms=derive_rule_anchors(query))
        return pipelines["hybrid+anchor"].search(query, anchored)

    def _vec_anchor(query: str) -> list[Any]:
        anchored = replace(options, anchor_terms=derive_rule_anchors(query))
        return pipelines["vec+anchor"].search(f"vec:{query}", anchored)

    functions: dict[str, Callable[[str], list[Any]]] = {
        "lex": _lex,
        "anchor": _anchor,
        "hybrid": _hybrid,
        "hybrid+anchor": _hybrid_anchor,
        "vec+anchor": _vec_anchor,
    }
    return functions, pipelines


def gate(
    baseline_evaluations: Sequence[Any],
    candidate_evaluations: Sequence[Any],
) -> dict[str, Any]:
    """Return the paired noise gate between two same-order evaluation series."""
    from sif.search.personal_bench import noise_gate  # noqa: PLC0415 - deferred sif import

    baseline = [evaluation.ndcg_at_10 for evaluation in baseline_evaluations]
    candidate = [evaluation.ndcg_at_10 for evaluation in candidate_evaluations]
    return noise_gate(baseline, candidate).to_dict()


def pair_block(
    baseline_arm: str,
    candidate_arm: str,
    *,
    split_results: Mapping[str, Mapping[str, ArmResult]],
    role: str,
) -> dict[str, Any]:
    """Return the paired gate for one arm pair on both splits."""
    block: dict[str, Any] = {
        "baseline": baseline_arm,
        "candidate": candidate_arm,
        "role": role,
    }
    for split in SPLITS:
        block[split] = gate(
            split_results[split][baseline_arm].evaluations,
            split_results[split][candidate_arm].evaluations,
        )
    return block


def _arm_resolution(pipelines: Mapping[str, Any], arm: str) -> Any:
    """Return the pipeline's last anchor resolution for the anchor arm only."""
    pipeline = pipelines.get(arm)
    return getattr(pipeline, "last_anchor_resolution", None) if pipeline is not None else None


def cost_summary(arm: str, resolution: Any = None) -> dict[str, Any]:
    """Return the honest cost row for one arm.

    The rules backend is a pure function: it never touches ``llm_cache``, so
    generator calls and cache hits are recorded as zero and ``cache_hit_rate``
    is ``None`` -- never a fabricated 100% hit rate.
    """
    if arm == "anchor":
        return {
            "backend": resolution.backend if resolution is not None else None,
            "generator_calls": resolution.generator_calls if resolution is not None else 0,
            "cache_hits": resolution.cache_hits if resolution is not None else 0,
            "cache_hit_rate": None,
            "fallback_reason": resolution.fallback_reason if resolution is not None else None,
            "anchor_source": "SearchPipeline.last_anchor_resolution (anchor: route)",
        }
    if arm in ("hybrid+anchor", "vec+anchor"):
        return {
            "backend": "rules",
            "generator_calls": 0,
            "cache_hits": 0,
            "cache_hit_rate": None,
            "fallback_reason": None,
            "anchor_source": (
                "derive_rule_anchors (pure function, injected via SearchOptions.anchor_terms)"
            ),
        }
    return {
        "backend": None,
        "generator_calls": 0,
        "cache_hits": 0,
        "cache_hit_rate": None,
        "fallback_reason": None,
        "anchor_source": "none",
    }


@dataclass(frozen=True)
class AnchorVerdict:
    """The anchor default decision with its audit trail."""

    decision: str
    evidence_status: str
    reasons: tuple[str, ...]
    conditions: Mapping[str, Any]
    min_heldout_for_epsilon_win: int = MIN_HELDOUT_FOR_EPSILON_WIN
    defaults_changed: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize with a fixed key order."""
        return {
            "decision": self.decision,
            "evidence_status": self.evidence_status,
            "reasons": list(self.reasons),
            "conditions": dict(self.conditions),
            "min_heldout_for_epsilon_win": self.min_heldout_for_epsilon_win,
            "defaults_changed": self.defaults_changed,
        }


def not_run_personal_block() -> dict[str, Any]:
    """Return the explicit 'personal track not run' block for the artifact."""
    return {
        "status": "not_run",
        "role": "verdict_track",
        "admissible_for_adopt": False,
        "reason": None,
        "detail": None,
    }


def decide_anchor_default(
    *,
    committed: Mapping[str, Any],
    personal: Mapping[str, Any] | None,
) -> AnchorVerdict:
    """Decide the anchor default from the committed and personal tracks.

    Only the 'personal track not run' branch is implemented in this plan; the
    adequacy/tuning and personal-sufficiency branches arrive in later plans and
    will reuse this signature unchanged.
    """
    if personal is None or personal.get("status") == "not_run":
        return AnchorVerdict(
            decision=DECISION_KEEP,
            evidence_status=EVIDENCE_INSUFFICIENT,
            reasons=("personal_track_not_run",),
            conditions={
                "personal_track_run": False,
                "committed_track_admissible_for_adopt": bool(committed.get("admissible_for_adopt")),
            },
        )
    return AnchorVerdict(
        decision=DECISION_KEEP,
        evidence_status=EVIDENCE_INSUFFICIENT,
        reasons=("personal_track_incomplete",),
        conditions={"personal_track_run": True},
    )


def _arm_key(arm: str) -> str:
    """Return the CSV/row key prefix for one arm name (``+`` becomes ``_``)."""
    return arm.replace("+", "_")


def build_rows(
    split: str,
    split_results: Mapping[str, ArmResult],
    items: Sequence[Any],
) -> list[dict[str, Any]]:
    """Build one per-query row per fixture query from the arm evaluations."""
    from sif.search.anchor import derive_rule_anchors  # noqa: PLC0415 - deferred sif import
    from sif.search.benchmark import recall_at_k  # noqa: PLC0415 - deferred sif import

    evaluations = {arm: result.evaluations for arm, result in split_results.items()}
    lex_values = [evaluation.ndcg_at_10 for evaluation in evaluations[MAIN_PAIR[0]]]
    anchor_values = [evaluation.ndcg_at_10 for evaluation in evaluations[MAIN_PAIR[1]]]
    rows: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        delta = round(anchor_values[index] - lex_values[index], 6)
        total_relevant = sum(1 for grade in item.grades.values() if grade > 0)
        row: dict[str, Any] = {
            "query": item.query,
            "category": item.category,
            "split": split,
        }
        for arm, series in evaluations.items():
            evaluation = series[index]
            key = _arm_key(arm)
            row[f"{key}_ndcg_at_10"] = evaluation.ndcg_at_10
            row[f"{key}_recall_at_10"] = recall_at_k(evaluation.grades, total_relevant, EVAL_K)
            row[f"{key}_hit_at_10"] = evaluation.hit_at_10
        row["delta_anchor_minus_lex"] = delta
        row["helped"] = delta > 0
        row["hurt"] = delta < 0
        row["unchanged"] = delta == 0
        row["anchors"] = "|".join(derive_rule_anchors(item.query))
        rows.append(row)
    return rows


def arm_summary(arm_result: ArmResult) -> dict[str, Any]:
    """Aggregate one arm's per-query metrics (display means use ``math.fsum``)."""
    from sif.search.benchmark import recall_at_k  # noqa: PLC0415 - deferred sif import

    evaluations = arm_result.evaluations
    items = arm_result.items
    count = len(evaluations)
    if count == 0:
        return {
            "n": 0,
            "mean_ndcg_at_10": 0.0,
            "mean_recall_at_10": 0.0,
            "mean_hit_at_10": 0.0,
        }
    recalls: list[float] = []
    for item, evaluation in zip(items, evaluations, strict=True):
        total_relevant = sum(1 for grade in item.grades.values() if grade > 0)
        recalls.append(recall_at_k(evaluation.grades, total_relevant, EVAL_K))
    return {
        "n": count,
        "mean_ndcg_at_10": math.fsum(evaluation.ndcg_at_10 for evaluation in evaluations) / count,
        "mean_recall_at_10": math.fsum(recalls) / count,
        "mean_hit_at_10": math.fsum(evaluation.hit_at_10 for evaluation in evaluations) / count,
    }


def latency_block(arm_result: ArmResult) -> dict[str, Any]:
    """Return one arm's latency observation for one split.

    Latency is a local, hardware-dependent observation: it is recorded, never
    asserted, and excluded from the content digest.
    """
    report = arm_result.report
    return {
        "cold_start_ms": report.cold_start_ms,
        "p50_ms": report.p50_ms,
        "p95_ms": report.p95_ms,
        "samples": report.num_queries,
    }


def _per_leg_gate(
    split_results: Mapping[str, ArmResult],
    items: Sequence[Any],
    baseline_arm: str,
    candidate_arm: str,
) -> dict[str, Any]:
    """Return the per-category gate for one split (the committed per-leg axis)."""
    from sif.search.benchmark import CATEGORIES  # noqa: PLC0415 - deferred sif import

    baseline = split_results[baseline_arm].evaluations
    candidate = split_results[candidate_arm].evaluations
    result: dict[str, Any] = {}
    for category in CATEGORIES:
        baseline_values = [
            evaluation
            for item, evaluation in zip(items, baseline, strict=True)
            if item.category == category
        ]
        candidate_values = [
            evaluation
            for item, evaluation in zip(items, candidate, strict=True)
            if item.category == category
        ]
        result[category] = gate(
            baseline_values,
            candidate_values,
        )
    return result


def _gain_gap(split_results: Mapping[str, Mapping[str, ArmResult]]) -> dict[str, Any]:
    """Return the vec+anchor vs hybrid+anchor diagnostic gain gap per split.

    ``absolute`` is the difference of ``math.fsum`` means; ``gate`` is the paired
    ``noise_gate`` over rounded per-query deltas (a distinct definition), exactly
    as the plan records both. The diagnostic arm never enters the decision.
    """
    block: dict[str, Any] = {
        "role": "diagnostic",
        "enters_decision": False,
        "definition": (
            "absolute = mean nDCG@10(hybrid+anchor) - mean nDCG@10(vec+anchor); "
            "relative divides that by the vec+anchor mean; gate is the paired noise_gate "
            "over rounded per-query deltas and is a distinct value from absolute"
        ),
        "inert_note": (
            "anchors do not act on the vector leg, so vec+anchor equals a pure vec: arm "
            "query-for-query"
        ),
    }
    for split in SPLITS:
        hybrid_anchor = split_results[split]["hybrid+anchor"].evaluations
        vec_anchor = split_results[split]["vec+anchor"].evaluations
        hybrid = split_results[split]["hybrid"].evaluations
        hybrid_anchor_mean = math.fsum(e.ndcg_at_10 for e in hybrid_anchor) / len(hybrid_anchor)
        vec_anchor_mean = math.fsum(e.ndcg_at_10 for e in vec_anchor) / len(vec_anchor)
        hybrid_mean = math.fsum(e.ndcg_at_10 for e in hybrid) / len(hybrid)
        absolute = hybrid_anchor_mean - vec_anchor_mean
        block[split] = {
            "absolute": absolute,
            "relative": absolute / vec_anchor_mean if vec_anchor_mean else None,
            "gate": gate(vec_anchor, hybrid_anchor),
            "hybrid_to_hybrid_anchor_delta": hybrid_anchor_mean - hybrid_mean,
        }
    return block


def _fixture_declaration() -> dict[str, Any]:
    """Return the aggregate-only fixture declaration for the committed block."""
    return {
        "path": "tests/fixtures/bench/queries.json",
        "sha256": FIXTURE_SHA256,
        "document_count": len(sorted(CORPUS_ROOT.rglob("*.md"))),
        "snapshot_path": "tests/fixtures/bench/heldout_defaults.json",
    }


def run_committed_track() -> tuple[int, dict[str, Any]]:
    """Run the committed fixture track end to end and return its artifact block."""
    if sha256_file(FIXTURE_PATH) != FIXTURE_SHA256:
        raise RuntimeError(
            "refusing to run: tests/fixtures/bench/queries.json SHA-256 changed; "
            "the frozen fixture must never be modified"
        )
    conn = build_committed_db()
    try:
        functions, pipelines = build_committed_arms(conn)
        split_results: dict[str, dict[str, ArmResult]] = {}
        split_items: dict[str, list[Any]] = {}
        for split in SPLITS:
            split_results[split] = {
                arm: evaluate_arm(split, search_fn) for arm, search_fn in functions.items()
            }
            split_items[split] = split_results[split][MAIN_PAIR[0]].items
        arms = {
            split: {
                arm: {**arm_summary(result), "definition": ARM_DEFINITIONS[arm]}
                for arm, result in split_results[split].items()
            }
            for split in SPLITS
        }
        main_pair = pair_block(
            MAIN_PAIR[0], MAIN_PAIR[1], split_results=split_results, role="adjudicative"
        )
        secondary_pair = pair_block(
            SECONDARY_PAIR[0], SECONDARY_PAIR[1], split_results=split_results, role="diagnostic"
        )
        per_leg = {
            "grouping": "category",
            "tuning": _per_leg_gate(
                split_results["tuning"], split_items["tuning"], MAIN_PAIR[0], MAIN_PAIR[1]
            ),
            "heldout": _per_leg_gate(
                split_results["heldout"], split_items["heldout"], MAIN_PAIR[0], MAIN_PAIR[1]
            ),
        }
        diagnostics = {"vec_anchor_gain_gap": _gain_gap(split_results)}
        costs = {arm: cost_summary(arm, _arm_resolution(pipelines, arm)) for arm in functions}
        rows = build_rows("tuning", split_results["tuning"], split_items["tuning"])
        rows += build_rows("heldout", split_results["heldout"], split_items["heldout"])
        latency = {
            split: {arm: latency_block(result) for arm, result in split_results[split].items()}
            for split in SPLITS
        }
    finally:
        conn.close()

    committed: dict[str, Any] = {
        "role": "reproducible_comparison",
        "admissible_for_adopt": False,
        "diagnostic_only": True,
        "fixture": _fixture_declaration(),
        "queries": {
            "tuning": len(split_items["tuning"]),
            "heldout": len(split_items["heldout"]),
        },
        "arms": arms,
        "main_pair": main_pair,
        "secondary_pair": secondary_pair,
        "per_leg": per_leg,
        "per_language": {"status": "insufficient", "reason": "fixture has no language field"},
        "costs": costs,
        "rows": rows,
        "diagnostics": diagnostics,
        "latency": latency,
    }
    return EXIT_INSUFFICIENT, committed


def build_limitation(heldout_n: int) -> str:
    """Return the committed-track limitation text for the measured held-out N."""
    if heldout_n >= MIN_HELDOUT_FOR_EPSILON_WIN:
        return (
            f"The committed bench fixture has {heldout_n} held-out queries, at or above "
            f"the {MIN_HELDOUT_FOR_EPSILON_WIN} needed for a 0.01 mean-delta win."
        )
    return (
        f"The committed bench fixture has {heldout_n} held-out queries, below the "
        f"{MIN_HELDOUT_FOR_EPSILON_WIN} needed for a 0.01 mean-delta win, so only "
        "keep-default or insufficient-evidence is reachable from this track until the "
        f"personal corpus track supplies held-out N >= {MIN_HELDOUT_FOR_EPSILON_WIN}."
    )


def build_artifact(
    *,
    verdict: AnchorVerdict,
    committed: Mapping[str, Any],
    personal: Mapping[str, Any],
    environment: Mapping[str, Any],
) -> dict[str, Any]:
    """Assemble the authoritative artifact from one committed-track run."""
    working = copy.deepcopy(dict(committed))
    latency_sub = working.pop("latency", {})
    diagnostics_sub = working.pop("diagnostics", {})
    heldout_n = int(working["queries"]["heldout"])
    artifact: dict[str, Any] = {
        "schema_version": 1,
        "phase": "27",
        "generated_at": _now(),
        "decision": verdict.decision,
        "evidence_status": verdict.evidence_status,
        "rule": {
            **verdict.to_dict(),
            "main_pair": list(MAIN_PAIR),
            "secondary_pair": list(SECONDARY_PAIR),
            "epsilon": EPSILON,
            "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
            "bootstrap_seed": BOOTSTRAP_SEED,
            "suppress_below": SUPPRESS_BELOW,
            "verdict_track": "personal_corpus",
            "adopt_means": {
                "v1_3_defaults_change": False,
                "note": (
                    "Adopt means the evidence supports raising the default; v1.3 changes "
                    "no default. The switch is deferred to v1.4 (ANC-F1 / ANC-F3)."
                ),
            },
        },
        "verdict_track": "personal_corpus",
        "tracks": {"committed_fixture": working, "personal_corpus": dict(personal)},
        "diagnostics": diagnostics_sub,
        "latency": {
            "observation": "local, hardware-dependent; recorded, never asserted",
            "reproducible": False,
            "committed_fixture": latency_sub,
            "personal_corpus": None,
        },
        "environment": dict(environment),
        "reproducibility": {},
        "min_heldout_for_epsilon_win": MIN_HELDOUT_FOR_EPSILON_WIN,
        "defaults_changed": False,
        "declarations": {
            "paper_numbers_transferable": False,
            "paper_numbers_note": PAPER_NUMBERS_NOTE,
            "license": LICENSE_NOTE,
            "llm_generator_arm": "optional diagnostic only; never enters the adopt decision",
        },
        "limitation": build_limitation(heldout_n),
        "notes": [
            "The committed fixture track is a reproducible comparison only; the personal "
            "corpus track supplies the held-out N >= 101 required for a 0.01 mean-delta win.",
            "Phase 25 recorded +0.130203 with per-anchor BM25 probes fused by RRF; the shipped "
            "anchor: route uses an OR-alternative FTS MATCH and measures ~+0.127246 on the "
            "same tuning queries -- same signal, different mechanism.",
        ],
    }
    rounded = round_floats(artifact)
    rounded["reproducibility"] = {
        "seed": BOOTSTRAP_SEED,
        "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
        "float_precision": FLOAT_PRECISION,
        "fixture_sha256": FIXTURE_SHA256,
        "instrument_sha256": sha256_file(Path(__file__).resolve()),
        "content_digest_excludes": ["generated_at", "environment", "latency", "reproducibility"],
    }
    rounded["reproducibility"]["content_sha256"] = content_digest(rounded)
    return rounded


def committed_artifact(*, personal: Mapping[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    """Run the committed track and return (exit code, authoritative artifact)."""
    _exit_code, committed = run_committed_track()
    verdict = decide_anchor_default(committed=committed, personal=personal)
    personal_block = dict(personal) if personal is not None else not_run_personal_block()
    artifact = build_artifact(
        verdict=verdict,
        committed=committed,
        personal=personal_block,
        environment=harrier_eval.collect_environment(),
    )
    code = EXIT_OK if verdict.evidence_status == EVIDENCE_SUFFICIENT else EXIT_INSUFFICIENT
    return code, artifact


def artifact_paths(out_dir: Path | None = None) -> tuple[Path, Path, Path]:
    """Resolve the three artifact locations; default keeps report beside the phase dir."""
    if out_dir is None:
        return ARTIFACT_PATH, CSV_PATH, REPORT_PATH
    base = Path(out_dir)
    return base / ARTIFACT_PATH.name, base / CSV_PATH.name, base / REPORT_PATH.name


def display_path(path: Path) -> str:
    """Return a repository-relative path, or ``<out-dir>/<name>`` when outside the repo."""
    resolved = Path(path).resolve()
    root = PROJECT_ROOT.resolve()
    if resolved == root or root in resolved.parents:
        return resolved.relative_to(root).as_posix()
    return f"<out-dir>/{Path(path).name}"


def _format_cell(value: Any) -> str:
    """Format one CSV cell: booleans as true/false, floats to six places."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:.6f}"
    if value is None:
        return ""
    return str(value)


def render_csv(rows: Sequence[Mapping[str, Any]]) -> str:
    """Render the per-query rows as CSV with the fixed column order."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for row in rows:
        writer.writerow([_format_cell(row.get(column)) for column in CSV_COLUMNS])
    return buffer.getvalue()


def _gate_line(label: str, gate_block: Mapping[str, Any]) -> str:
    """Render one gate as a Markdown table row."""
    delta = gate_block.get("mean_delta", 0.0)
    low = gate_block.get("ci_low", 0.0)
    high = gate_block.get("ci_high", 0.0)
    floor = gate_block.get("noise_floor", 0.0)
    helped = gate_block.get("helped", 0)
    hurt = gate_block.get("hurt", 0)
    unchanged = gate_block.get("unchanged", 0)
    return (
        f"| {label} | {gate_block.get('n', 0)} | {_fmt(gate_block.get('baseline_mean'))} | "
        f"{_fmt(gate_block.get('current_mean'))} | {_fmt(delta)} | "
        f"[{_fmt(low)}, {_fmt(high)}] | {_fmt(floor)} | "
        f"{helped}/{hurt}/{unchanged} | {gate_block.get('winner')} |"
    )


def _fmt(value: Any) -> str:
    """Format a number to six places for the report, or pass through non-numbers."""
    if isinstance(value, int | float) and not isinstance(value, bool):
        return f"{float(value):.6f}"
    return str(value)


def render_report(  # noqa: C901 - one straight-line renderer per report section
    artifact: Mapping[str, Any],
    *,
    paths: tuple[Path, Path, Path] | None = None,
) -> str:
    """Render the curated Markdown verdict report from the artifact."""
    if paths is None:
        paths = artifact_paths()
    committed = artifact["tracks"]["committed_fixture"]
    main_pair = committed["main_pair"]
    secondary = committed.get("secondary_pair", {})
    arms = committed.get("arms", {})
    per_leg = committed.get("per_leg", {})
    costs = committed.get("costs", {})
    diagnostics = artifact.get("diagnostics", {}).get("vec_anchor_gain_gap", {})
    latency = artifact.get("latency", {}).get("committed_fixture", {})
    reasons = ", ".join(artifact["rule"].get("reasons", [])) or "none"

    lines: list[str] = [
        "<!-- GENERATED by scripts/four_arm_eval.py - do not edit; "
        "bench/anchor-verdict.json is authoritative -->",
        "# Phase 27 Anchor Verdict",
        "",
        f"**Decision:** {artifact['decision']}",
        f"**Evidence status:** {artifact['evidence_status']}",
        f"**Reasons:** {reasons}",
        f"**Verdict track:** {artifact['verdict_track']}",
        "",
        "## Committed fixture track",
        "",
        "A reproducible comparison on the frozen bench fixture. At held-out N=20 the "
        "1/N noise floor is 0.05, so a 0.01 mean-delta win is structurally unreachable; "
        "this track is diagnostic-only and never admissible for adopt.",
        "",
        f"### Main pair: {main_pair['candidate']} vs {main_pair['baseline']}",
        "",
        "| Split | N | baseline mean | candidate mean | mean delta | 95% CI | 1/N floor "
        "| helped/hurt/unchanged | winner |",
        "|---|---|---|---|---|---|---|---|---|",
        _gate_line("tuning", main_pair["tuning"]),
        _gate_line("held-out", main_pair["heldout"]),
        "",
        "### Four arms",
        "",
        "| Split | arm | mean nDCG@10 | mean Recall@10 | mean Hit@10 |",
        "|---|---|---|---|---|",
    ]
    for split, label in (("tuning", "tuning"), ("heldout", "held-out")):
        for arm, summary in arms.get(split, {}).items():
            lines.append(
                f"| {label} | {arm} | {_fmt(summary.get('mean_ndcg_at_10'))} | "
                f"{_fmt(summary.get('mean_recall_at_10'))} | "
                f"{_fmt(summary.get('mean_hit_at_10'))} |"
            )
    lines.extend(
        [
            "",
            "### Diagnostic arm and gain gap",
            "",
            f"Secondary pair: {secondary.get('candidate')} vs {secondary.get('baseline')} "
            f"(role: {secondary.get('role')}).",
            "",
            "| pair | split | N | mean delta | 1/N floor | winner |",
            "|---|---|---|---|---|---|",
        ]
    )
    if secondary:
        for split in SPLITS:
            gate_block = secondary.get(split, {})
            lines.append(
                f"| {secondary.get('candidate')} vs {secondary.get('baseline')} | {split} | "
                f"{gate_block.get('n', 0)} | {_fmt(gate_block.get('mean_delta'))} | "
                f"{_fmt(gate_block.get('noise_floor'))} | {gate_block.get('winner')} |"
            )
    lines.extend(
        [
            "",
            "| gain gap (hybrid+anchor - vec+anchor) | split | absolute | relative | gate mean "
            "delta |",
            "|---|---|---|---|---|",
        ]
    )
    for split in SPLITS:
        gap = diagnostics.get(split, {})
        lines.append(
            f"| gain gap | {split} | {_fmt(gap.get('absolute'))} | {_fmt(gap.get('relative'))} | "
            f"{_fmt(gap.get('gate', {}).get('mean_delta'))} |"
        )
    lines.extend(
        [
            "",
            "### Per-leg (category, held-out)",
            "",
            "| category | N | mean delta | 1/N floor | sufficient | winner |",
            "|---|---|---|---|---|---|",
        ]
    )
    for category, gate_block in per_leg.get("heldout", {}).items():
        lines.append(
            f"| {category} | {gate_block.get('n', 0)} | {_fmt(gate_block.get('mean_delta'))} | "
            f"{_fmt(gate_block.get('noise_floor'))} | {gate_block.get('sufficient')} | "
            f"{gate_block.get('winner')} |"
        )
    per_language = committed.get("per_language", {})
    lines.extend(
        [
            "",
            "### Per-language",
            "",
            f"{per_language.get('status')} -- {per_language.get('reason')}.",
            "",
            "### Costs",
            "",
            "| arm | backend | generator_calls | cache_hits | cache_hit_rate | fallback_reason |",
            "|---|---|---|---|---|---|",
        ]
    )
    for arm, cost in costs.items():
        lines.append(
            f"| {arm} | {cost.get('backend')} | {cost.get('generator_calls')} | "
            f"{cost.get('cache_hits')} | {cost.get('cache_hit_rate')} | "
            f"{cost.get('fallback_reason')} |"
        )
    lines.extend(
        [
            "",
            "### Latency",
            "",
            "Local observation: hardware-dependent, not reproducible, never asserted. "
            "Excluded from the content digest.",
            "",
            "| Split | arm | p50 ms | p95 ms | cold start ms | samples |",
            "|---|---|---|---|---|---|",
        ]
    )
    for split, label in (("tuning", "tuning"), ("heldout", "held-out")):
        for arm, block in latency.get(split, {}).items():
            lines.append(
                f"| {label} | {arm} | {_fmt(block.get('p50_ms'))} | {_fmt(block.get('p95_ms'))} | "
                f"{_fmt(block.get('cold_start_ms'))} | {block.get('samples')} |"
            )
    lines.extend(
        [
            "",
            "## Limitation",
            "",
            str(artifact.get("limitation", "")),
            "",
            "## Declarations",
            "",
            "- Paper numbers transferable: "
            f"{artifact['declarations']['paper_numbers_transferable']}. "
            f"{artifact['declarations']['paper_numbers_note']}",
            f"- License: {artifact['declarations']['license']}",
            f"- LLM generator arm: {artifact['declarations']['llm_generator_arm']}",
            "",
            "## Artifact paths",
            "",
            f"- anchor-verdict.json: {display_path(paths[0])}",
            f"- four-arm-delta.csv: {display_path(paths[1])}",
            f"- 27-VERDICT.md: {display_path(paths[2])}",
            "",
        ]
    )
    return "\n".join(lines)


def artifact_identity(artifact: Mapping[str, Any]) -> tuple[Any, ...]:
    """Return the identity a rerun must match to overwrite an existing artifact."""
    tracks = artifact.get("tracks", {})
    committed = tracks.get("committed_fixture", {}) if isinstance(tracks, Mapping) else {}
    personal = tracks.get("personal_corpus", {}) if isinstance(tracks, Mapping) else {}
    fixture = committed.get("fixture", {}) if isinstance(committed, Mapping) else {}
    corpus = personal.get("corpus") if isinstance(personal, Mapping) else None
    fingerprint = corpus.get("fingerprint") if isinstance(corpus, Mapping) else None
    return (
        artifact.get("decision"),
        artifact.get("evidence_status"),
        fixture.get("sha256") if isinstance(fixture, Mapping) else None,
        personal.get("status") if isinstance(personal, Mapping) else None,
        personal.get("reason") if isinstance(personal, Mapping) else None,
        fingerprint,
    )


def _existing_artifact(path: Path) -> Mapping[str, Any] | None:
    """Load an existing artifact for the overwrite guard, or ``None``."""
    if not path.is_file():
        return None
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return loaded if isinstance(loaded, Mapping) else None


def write_committed_artifact(
    artifact: Mapping[str, Any],
    *,
    out_dir: Path | None = None,
    force: bool = False,
) -> tuple[Path, Path, Path]:
    """Write the three same-source artifacts, refusing to clobber other evidence."""
    paths = artifact_paths(out_dir)
    existing = _existing_artifact(paths[0])
    if existing is not None and not force:
        old_personal = existing.get("tracks", {}).get("personal_corpus", {})
        old_status = old_personal.get("status") if isinstance(old_personal, Mapping) else None
        if old_status != "not_run" and artifact_identity(existing) != artifact_identity(artifact):
            raise RuntimeError(
                f"refusing to overwrite {paths[0].name}: recorded evidence identity differs "
                "from this run; pass --force to replace it"
            )
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
    rows = artifact["tracks"]["committed_fixture"]["rows"]
    harrier_eval.write_json(paths[0], artifact)
    paths[1].write_text(render_csv(rows), encoding="utf-8")
    paths[2].write_text(render_report(artifact, paths=paths), encoding="utf-8")
    return paths


def _summary(artifact: Mapping[str, Any], paths: tuple[Path, Path, Path]) -> dict[str, Any]:
    """Return the ``--json`` machine summary (paths rendered repository-relative)."""
    return {
        "decision": artifact.get("decision"),
        "evidence_status": artifact.get("evidence_status"),
        "artifact": display_path(paths[0]),
        "csv": display_path(paths[1]),
        "report": display_path(paths[2]),
    }


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for the runbook."""
    parser = argparse.ArgumentParser(description="Phase 27 four-arm anchor evidence runbook")
    parser.add_argument(
        "--track",
        choices=("committed", "personal"),
        default="committed",
        help="Evidence track to run (personal lands in a later Phase 27 plan)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Write all three artifacts under this directory instead of the phase dir",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite a committed artifact whose evidence identity differs",
    )
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the requested mode; return 0 success, 1 failure, 2 refusal, 3 insufficient."""
    args = build_parser().parse_args(argv)
    if args.track == "personal":
        _emit_err("REFUSED: the personal track is implemented by a later Phase 27 plan")
        return EXIT_REFUSED
    try:
        _, artifact = committed_artifact()
        paths = write_committed_artifact(artifact, out_dir=args.out_dir, force=args.force)
        if args.json:
            sys.stdout.write(json.dumps(_summary(artifact, paths), indent=2, sort_keys=True) + "\n")
        return EXIT_OK if artifact["evidence_status"] == EVIDENCE_SUFFICIENT else EXIT_INSUFFICIENT
    except RuntimeError as exc:
        _emit_err(f"REFUSED: {exc}")
        return EXIT_REFUSED
    except (OSError, sqlite3.Error, ValueError) as exc:
        _emit_err(f"FAIL: {exc}")
        return EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())
