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
import os
import re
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

REASON_PERSONAL_NOT_RUN = "personal_track_not_run"
REASON_PERSONAL_INSUFFICIENT = "personal_track_insufficient"
REASON_ADEQUACY_FAILED = "tuning_adequacy_failed"
REASON_TUNING_SCREEN_FAILED = "personal_tuning_screen_failed"
REASON_CI_INCLUDES_ZERO = "heldout_ci_includes_zero"
REASON_BELOW_EPSILON = "heldout_mean_delta_below_epsilon"
REASON_NOT_ABOVE_FLOOR = "heldout_not_strictly_above_noise_floor"
REASON_BELOW_SUPPRESS = "heldout_below_suppress_floor"
REASON_DIRECTION_DISAGREEMENT = "two_track_direction_disagreement"
REASON_HELDOUT_BELOW_101 = "personal_heldout_below_101"

COLLECTION_PREFIX = "phase27"
INSUFFICIENT_NO_CORPUS = "no_approved_corpus"
INSUFFICIENT_NO_EMBEDDER = "no_embedder"
INSUFFICIENT_IDENTITY_MISMATCH = "embedder_identity_mismatch"
INSUFFICIENT_STAGE_FAILED = "stage_failed"
INSUFFICIENT_FINGERPRINT_MISMATCH = "corpus_fingerprint_mismatch"
INSUFFICIENT_SAVED_RUN_INVALID = "saved_run_invalid"
INSUFFICIENT_TARGET_UNRESOLVED = "saved_target_unresolved"
INSUFFICIENT_REASONS: tuple[str, ...] = (
    INSUFFICIENT_NO_CORPUS,
    INSUFFICIENT_NO_EMBEDDER,
    INSUFFICIENT_IDENTITY_MISMATCH,
    INSUFFICIENT_STAGE_FAILED,
    INSUFFICIENT_FINGERPRINT_MISMATCH,
    INSUFFICIENT_SAVED_RUN_INVALID,
    INSUFFICIENT_TARGET_UNRESOLVED,
)
# The personal stage runs the shipped default embedder and factory ranking: the
# API key, anchor credentials, index path, prompt overrides and model-type/name
# pins are removed. SIF_CACHE_DIR is never set or overridden (it locates models
# and saved runs).
PERSONAL_REMOVED_ENV: tuple[str, ...] = (
    *harrier_eval.REMOVED_ENV,
    "SIF_ANCHOR_API_KEY",
    "SIF_ANCHOR_API_BASE",
    "SIF_MODEL_TYPE",
    "SIF_MODEL_NAME",
    "SIF_EMBEDDING_DIM",
)
# The dry run prints the pinned ranking keys only (CR-02).
SAFE_DRY_RUN_ENV = frozenset(harrier_eval.PINNED_RANKING_ENV)
STAGE_TIMEOUT_SECONDS = harrier_eval.STAGE_TIMEOUT_SECONDS

CONDITION_COMMITTED_TUNING_ADEQUACY_PASSED = "committed_tuning_adequacy_passed"
CONDITION_PERSONAL_TRACK_RAN = "personal_track_ran"
CONDITION_PERSONAL_HELDOUT_N_AT_LEAST_101 = "personal_heldout_n_at_least_101"
CONDITION_PERSONAL_TUNING_SCREEN_PASSED = "personal_tuning_screen_passed"
CONDITION_HELDOUT_GATE_SUFFICIENT = "heldout_gate_sufficient"
CONDITION_HELDOUT_CI_EXCLUDES_ZERO = "heldout_ci_excludes_zero"
CONDITION_HELDOUT_MEAN_DELTA_AT_LEAST_EPSILON = "heldout_mean_delta_at_least_epsilon"
CONDITION_HELDOUT_STRICTLY_ABOVE_NOISE_FLOOR = "heldout_strictly_above_noise_floor"
CONDITION_COMMITTED_HELDOUT_POSITIVE = "committed_heldout_positive"

PHASE25_MECHANISM = "RRF fusion of one BM25 probe per derived anchor (Phase 25 spike)"
SHIPPED_ROUTE_MECHANISM = "single-leg OR-alternative FTS MATCH (Phase 26)"
PERSONAL_ANCHOR_SOURCE = (
    "derive_rule_anchors (pure function, injected via SearchOptions.anchor_terms)"
)
ADEQUACY_RULE = (
    "passed when mean delta > 0 and helped > hurt; this confirms the injection "
    "direction on the tuning split only and never reads held-out or decides the verdict"
)
ADEQUACY_NOTE = (
    "The two deltas come from different mechanisms; their difference is not a regression, "
    "and the check never asserts equality to the Phase 25 value."
)
TUNING_RANKING_RULE = (
    "The candidate must rank first among promotable arms and lead the baseline by at least "
    "epsilon on tuning; tuning screens only and never decides the held-out verdict."
)
THRESHOLD_BOUNDARY_NOTE = (
    "Threshold boundary: N=20 at mean delta 0.02, N=100 at 0.01 and N=9 at 0.1 do not win; "
    "N=101 at 0.01 does. min_heldout_for_epsilon_win = 101."
)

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
    """SHA-256 of the artifact with volatile and self-referential keys removed.

    The nested personal-track latency is stripped too, so a replay is digest-stable.
    """
    working = copy.deepcopy(dict(artifact))
    for key in ("generated_at", "environment", "latency", "reproducibility"):
        working.pop(key, None)
    tracks = working.get("tracks")
    personal = tracks.get("personal_corpus") if isinstance(tracks, Mapping) else None
    if isinstance(personal, Mapping):
        personal.pop("latency", None)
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


def _assert_fixture_unchanged() -> None:
    """Refuse to run when the frozen fixture bytes changed."""
    if sha256_file(FIXTURE_PATH) != FIXTURE_SHA256:
        raise RuntimeError(
            "refusing to run: tests/fixtures/bench/queries.json SHA-256 changed; "
            "the frozen fixture must never be modified"
        )


def adequacy_passed(gate_dict: Mapping[str, Any]) -> bool:
    """Tuning adequacy rule: positive mean delta with more helped than hurt."""
    return gate_dict["mean_delta"] > 0 and gate_dict["helped"] > gate_dict["hurt"]


def tuning_adequacy(conn: sqlite3.Connection) -> dict[str, Any]:
    """Pre-flight check on the tuning split only (D-03).

    Builds the evaluator once from ``split_fixture(..., "tuning")`` and never
    touches the held-out split. The shipped ``anchor:`` route measures a
    different mechanism than Phase 25's probe-plus-RRF spike, so the rule is
    directional (positive and helped > hurt) and both numbers are recorded
    without asserting equality.
    """
    from sif.search.benchmark import SearchEvaluator  # noqa: PLC0415 - deferred sif import
    from sif.search.personal_bench import noise_gate  # noqa: PLC0415

    evaluator = SearchEvaluator(
        split_fixture(load_fixture(), "tuning"),
        fixture_path=FIXTURE_PATH,
    )
    functions, _pipelines = build_committed_arms(conn)
    baseline = evaluator.evaluate_per_query(functions[MAIN_PAIR[0]], k=EVAL_K)
    candidate = evaluator.evaluate_per_query(functions[MAIN_PAIR[1]], k=EVAL_K)
    result = noise_gate(
        [evaluation.ndcg_at_10 for evaluation in baseline],
        [evaluation.ndcg_at_10 for evaluation in candidate],
    ).to_dict()
    return {
        "passed": adequacy_passed(result),
        "n": result["n"],
        "mean_delta": result["mean_delta"],
        "ci_low": result["ci_low"],
        "ci_high": result["ci_high"],
        "helped": result["helped"],
        "hurt": result["hurt"],
        "unchanged": result["unchanged"],
        "noise_floor": result["noise_floor"],
        "rule": ADEQUACY_RULE,
        "phase25_reference_delta": PHASE25_REFERENCE_DELTA,
        "phase25_mechanism": PHASE25_MECHANISM,
        "shipped_route_mechanism": SHIPPED_ROUTE_MECHANISM,
        "note": ADEQUACY_NOTE,
        "heldout_read": False,
    }


def tuning_screen(
    baseline_values: Sequence[float],
    candidate_values: Sequence[float],
) -> dict[str, Any]:
    """Screen a candidate on tuning with the shipped rounded epsilon rule."""
    from sif.search.personal_bench import noise_gate  # noqa: PLC0415 - deferred sif import

    result = noise_gate(baseline_values, candidate_values)
    return {
        "n": result.n,
        "mean_delta": result.mean_delta,
        "epsilon": EPSILON,
        "passed": round(result.mean_delta, 6) >= EPSILON,
    }


def rank_arms(means: Mapping[str, float], arms: Sequence[str]) -> dict[str, Any]:
    """Rank arms by mean nDCG@10 with the strict 6-place epsilon tie boundary.

    Ordering is mean descending, then declared order. An arm is in the tie
    group when ``round(best - mean, 6) < EPSILON``: 0.009999 is a tie and
    0.01 is not.
    """
    order = list(arms)
    ordered = sorted(order, key=lambda arm: (-means[arm], order.index(arm)))
    best = means[ordered[0]]
    tie_group = [arm for arm in ordered if round(best - means[arm], 6) < EPSILON]
    return {
        "arms": [
            {
                "arm": arm,
                "mean_ndcg_at_10": means[arm],
                "rank": position,
                "gap_to_best": best - means[arm],
                "in_tie_group": arm in tie_group,
            }
            for position, arm in enumerate(ordered, 1)
        ],
        "tie_group": tie_group,
        "winner_declared": len(tie_group) == 1,
    }


def tuning_ranking_block(split_results: Mapping[str, Mapping[str, ArmResult]]) -> dict[str, Any]:
    """Rank the four arms on tuning and record both candidate rank views (D-10)."""
    tuning = split_results["tuning"]
    means = {arm: arm_summary(tuning[arm])["mean_ndcg_at_10"] for arm in FOUR_ARMS}
    ranked = rank_arms(means, FOUR_ARMS)
    candidate = MAIN_PAIR[1]
    candidate_rank_all = next(row["rank"] for row in ranked["arms"] if row["arm"] == candidate)
    promotable_order = [arm for arm in FOUR_ARMS if arm in PROMOTABLE_ARMS]
    promote_ranking = rank_arms(
        {arm: means[arm] for arm in promotable_order},
        promotable_order,
    )
    candidate_rank_promotable = next(
        row["rank"] for row in promote_ranking["arms"] if row["arm"] == candidate
    )
    screen = tuning_screen(
        [evaluation.ndcg_at_10 for evaluation in tuning[MAIN_PAIR[0]].evaluations],
        [evaluation.ndcg_at_10 for evaluation in tuning[MAIN_PAIR[1]].evaluations],
    )
    return {
        "arms": ranked["arms"],
        "tie_group": ranked["tie_group"],
        "winner_declared": ranked["winner_declared"],
        "promotable_arms": list(PROMOTABLE_ARMS),
        "candidate": candidate,
        "candidate_rank_among_all_arms": candidate_rank_all,
        "candidate_rank_among_promotable": candidate_rank_promotable,
        "screen": screen,
        "rule": TUNING_RANKING_RULE,
    }


def _arm_resolution(pipelines: Mapping[str, Any], arm: str) -> Any:
    """Return the pipeline's last anchor resolution for the anchor arm only."""
    pipeline = pipelines.get(arm)
    return getattr(pipeline, "last_anchor_resolution", None) if pipeline is not None else None


def cost_summary(
    arm: str,
    resolution: Any = None,
    *,
    anchor_source: str | None = None,
) -> dict[str, Any]:
    """Return the honest cost row for one arm.

    The rules backend is a pure function: it never touches ``llm_cache``, so
    generator calls and cache hits are recorded as zero and ``cache_hit_rate``
    is ``None`` -- never a fabricated 100% hit rate. ``anchor_source`` names the
    actual injection path for an anchor arm whose mechanism is not the shipped
    ``anchor:`` route (the personal track's injected ``anchor_terms``).
    """
    if arm == "anchor":
        return {
            "backend": resolution.backend if resolution is not None else None,
            "generator_calls": resolution.generator_calls if resolution is not None else 0,
            "cache_hits": resolution.cache_hits if resolution is not None else 0,
            "cache_hit_rate": None,
            "fallback_reason": resolution.fallback_reason if resolution is not None else None,
            "anchor_source": (
                anchor_source or "SearchPipeline.last_anchor_resolution (anchor: route)"
            ),
        }
    if arm in ("hybrid+anchor", "vec+anchor"):
        return {
            "backend": "rules",
            "generator_calls": 0,
            "cache_hits": 0,
            "cache_hit_rate": None,
            "fallback_reason": None,
            "anchor_source": PERSONAL_ANCHOR_SOURCE,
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


def _heldout_gate_block(committed: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """Return the main-pair held-out gate, or ``None`` when the track was skipped."""
    pair = committed.get("main_pair")
    if not isinstance(pair, Mapping):
        return None
    gate = pair.get("heldout")
    return gate if isinstance(gate, Mapping) else None


def _personal_heldout_gate(personal: Mapping[str, Any]) -> Mapping[str, Any]:
    """Return the personal main-pair held-out gate, or an empty mapping."""
    pair = personal.get("main_pair")
    if not isinstance(pair, Mapping):
        return {}
    gate = pair.get("heldout")
    return gate if isinstance(gate, Mapping) else {}


def _personal_tuning_screen(personal: Mapping[str, Any]) -> bool | None:
    """Return the personal tuning screen's passed flag, or ``None``."""
    ranking = personal.get("tuning_ranking")
    if not isinstance(ranking, Mapping):
        return None
    screen = ranking.get("screen")
    return screen.get("passed") if isinstance(screen, Mapping) else None


def decide_anchor_default(  # noqa: C901, PLR0915 - one straight-line rule with every branch
    *,
    committed: Mapping[str, Any],
    personal: Mapping[str, Any] | None,
) -> AnchorVerdict:
    """Decide the anchor default from the committed and personal tracks.

    The committed track is a reproducible comparison only; the personal track
    is the verdict track. ``adopt`` requires every condition at once and any
    absent or inconsistent evidence yields ``keep-default`` with a named
    rejection reason (D-01 / D-08 / D-09 / D-12). ``defaults_changed`` is
    always false: adopt is evidence and a recommendation, never a v1.3 switch.
    """
    from sif.search.personal_bench import strictly_above_noise_floor  # noqa: PLC0415

    adequacy = committed.get("tuning_adequacy")
    adequacy_ok = adequacy.get("passed") if isinstance(adequacy, Mapping) else None
    reasons: list[str] = []
    conditions: dict[str, Any] = {
        CONDITION_COMMITTED_TUNING_ADEQUACY_PASSED: adequacy_ok,
        CONDITION_PERSONAL_TRACK_RAN: None,
        CONDITION_PERSONAL_HELDOUT_N_AT_LEAST_101: None,
        CONDITION_PERSONAL_TUNING_SCREEN_PASSED: None,
        CONDITION_HELDOUT_GATE_SUFFICIENT: None,
        CONDITION_HELDOUT_CI_EXCLUDES_ZERO: None,
        CONDITION_HELDOUT_MEAN_DELTA_AT_LEAST_EPSILON: None,
        CONDITION_HELDOUT_STRICTLY_ABOVE_NOISE_FLOOR: None,
        CONDITION_COMMITTED_HELDOUT_POSITIVE: None,
    }
    if adequacy_ok is False:
        reasons.append(REASON_ADEQUACY_FAILED)

    status = personal.get("status") if isinstance(personal, Mapping) else None
    personal_ran = status == "ran"
    conditions[CONDITION_PERSONAL_TRACK_RAN] = personal_ran
    if personal is None or status == "not_run":
        reasons.append(REASON_PERSONAL_NOT_RUN)
    elif status == "insufficient":
        reasons.append(f"{REASON_PERSONAL_INSUFFICIENT}:{personal.get('reason')}")
    elif not personal_ran:
        reasons.append(f"{REASON_PERSONAL_INSUFFICIENT}:{status}")

    if personal_ran:
        assert personal is not None
        gate = _personal_heldout_gate(personal)
        n_value = gate.get("n")
        n_ok = isinstance(n_value, int) and n_value >= MIN_HELDOUT_FOR_EPSILON_WIN
        gate_sufficient = bool(gate.get("sufficient"))
        screen_passed = _personal_tuning_screen(personal)
        mean_delta = gate.get("mean_delta", 0.0)
        ci_low = gate.get("ci_low", 0.0)
        ci_high = gate.get("ci_high", 0.0)
        ci_ok = ci_low > 0 or ci_high < 0
        epsilon_ok = round(mean_delta, 6) >= EPSILON
        floor_ok = strictly_above_noise_floor(mean_delta, gate.get("noise_floor", 0.0))
        conditions[CONDITION_PERSONAL_HELDOUT_N_AT_LEAST_101] = n_ok
        conditions[CONDITION_PERSONAL_TUNING_SCREEN_PASSED] = screen_passed
        conditions[CONDITION_HELDOUT_GATE_SUFFICIENT] = gate_sufficient
        conditions[CONDITION_HELDOUT_CI_EXCLUDES_ZERO] = ci_ok
        conditions[CONDITION_HELDOUT_MEAN_DELTA_AT_LEAST_EPSILON] = epsilon_ok
        conditions[CONDITION_HELDOUT_STRICTLY_ABOVE_NOISE_FLOOR] = floor_ok
        if not n_ok:
            reasons.append(REASON_HELDOUT_BELOW_101)
        if not gate_sufficient:
            reasons.append(REASON_BELOW_SUPPRESS)
        if not screen_passed:
            reasons.append(REASON_TUNING_SCREEN_FAILED)
        if not ci_ok:
            reasons.append(REASON_CI_INCLUDES_ZERO)
        if not epsilon_ok:
            reasons.append(REASON_BELOW_EPSILON)
        if not floor_ok:
            reasons.append(REASON_NOT_ABOVE_FLOOR)

    # The condition reads the committed track's held-out main-pair delta only.
    committed_gate = _heldout_gate_block(committed) or {}
    committed_heldout_positive = committed_gate.get("mean_delta", 0.0) > 0
    conditions[CONDITION_COMMITTED_HELDOUT_POSITIVE] = committed_heldout_positive
    if personal_ran and not committed_heldout_positive:
        reasons.append(REASON_DIRECTION_DISAGREEMENT)

    personal_conditions = bool(
        conditions[CONDITION_PERSONAL_HELDOUT_N_AT_LEAST_101]
        and conditions[CONDITION_HELDOUT_GATE_SUFFICIENT]
        and conditions[CONDITION_PERSONAL_TUNING_SCREEN_PASSED]
        and conditions[CONDITION_HELDOUT_CI_EXCLUDES_ZERO]
        and conditions[CONDITION_HELDOUT_MEAN_DELTA_AT_LEAST_EPSILON]
        and conditions[CONDITION_HELDOUT_STRICTLY_ABOVE_NOISE_FLOOR]
    )
    adopt = bool(
        adequacy_ok and personal_ran and personal_conditions and committed_heldout_positive
    )
    sufficient = bool(
        adequacy_ok
        and personal_ran
        and conditions[CONDITION_PERSONAL_HELDOUT_N_AT_LEAST_101]
        and conditions[CONDITION_HELDOUT_GATE_SUFFICIENT]
        and committed_heldout_positive
    )
    return AnchorVerdict(
        decision=DECISION_ADOPT if adopt else DECISION_KEEP,
        evidence_status=EVIDENCE_SUFFICIENT if sufficient else EVIDENCE_INSUFFICIENT,
        reasons=tuple(reasons),
        conditions=conditions,
    )


def redact_paths(text: Any, roots: Sequence[Any] = ()) -> str:
    """Strip the home directory, corpus roots and absolute paths from a detail.

    The personal block, its stderr details and the report are aggregate-only
    (T-27-11): a home directory becomes ``[home]``, each corpus root becomes
    its basename, and any remaining absolute-path token becomes ``[abs-path]``.
    """
    if text is None:
        return ""
    result = str(text)
    home = str(Path.home())
    if home:
        result = result.replace(home, "[home]")
    for root in roots:
        resolved = str(Path(root).resolve())
        result = result.replace(resolved, Path(root).name)
    # Windows drive-letter paths and UNC shares are absolute too; the POSIX
    # fallback below only knows the leading-slash form.
    result = re.sub(r"""(?<![\w])(?:[A-Za-z]:[\\/]|\\\\)[^\s"']*""", "[abs-path]", result)
    return re.sub(r"""(?<![\w])/[^\s"']*""", "[abs-path]", result)


def insufficient_personal_block(
    reason: str,
    detail: Any = None,
    *,
    roots: Sequence[Any] = (),
) -> dict[str, Any]:
    """Return a script-written insufficient personal block (D-01 / EVL-05).

    Missing evidence is recorded, never fabricated: every evidence field is
    empty and the verdict that consumes this block stays ``keep-default``.
    """
    if reason not in INSUFFICIENT_REASONS:
        raise ValueError(
            f"unknown insufficient reason {reason!r}; expected one of {list(INSUFFICIENT_REASONS)}"
        )
    return {
        "status": "insufficient",
        "role": "verdict_track",
        "admissible_for_adopt": False,
        "reason": reason,
        "detail": redact_paths(detail, roots=roots) if detail is not None else None,
        "corpus": None,
        "model": None,
        "retrieval": None,
        "top_k": None,
        "required_languages": [],
        "saved_run_sha256": None,
        "query_set_fingerprint": None,
        "queries": None,
        "adequacy": None,
        "tuning_adequacy": None,
        "tuning_ranking": None,
        "arms": {},
        "main_pair": None,
        "secondary_pair": None,
        "per_leg": {},
        "per_leg_tuning": {},
        "per_language": {},
        "per_language_tuning": {},
        "per_leg_language": {},
        "per_leg_language_tuning": {},
        "groups": [],
        "insufficient_groups": [],
        "costs": {},
        "llm_generator_arm": {
            "status": "not_run",
            "reason": "optional diagnostic arm; no local GGUF supplied",
            "enters_decision": False,
        },
        "latency": {},
        "notes": [],
    }


def _committed_artifact_for_merge(
    out_dir: Path | None,
) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    """Load the committed artifact a personal merge builds on, refusing a foreign one.

    The artifact must exist, its ``instrument_sha256`` must equal the current
    script (D-14 provenance), and it must carry a committed track; otherwise
    the caller is told to run the committed track first. Shared by
    ``merge_personal`` and the personal run entry point so a run that could
    not merge is refused before the stage budget is spent (WR-12).
    """
    paths = artifact_paths(out_dir)
    existing = _existing_artifact(paths[0])
    if existing is None:
        raise RuntimeError(f"no committed artifact at {paths[0]}; run --track committed first")
    reproducibility = existing.get("reproducibility", {})
    recorded = (
        reproducibility.get("instrument_sha256") if isinstance(reproducibility, Mapping) else None
    )
    if recorded != sha256_file(Path(__file__).resolve()):
        raise RuntimeError(
            "committed artifact was produced by a different instrument; "
            "run --track committed first to regenerate it with this version"
        )
    tracks = existing.get("tracks", {})
    committed_block = tracks.get("committed_fixture") if isinstance(tracks, Mapping) else None
    if not isinstance(committed_block, Mapping):
        raise RuntimeError(
            f"committed artifact at {paths[0]} has no committed track; run --track committed first"
        )
    return existing, committed_block


def merge_personal(
    *,
    out_dir: Path | None = None,
    personal: Mapping[str, Any],
    personal_latency: Mapping[str, Any] | None = None,
    force: bool = False,
) -> tuple[int, dict[str, Any]]:
    """Merge a personal block into the committed artifact, same instrument only.

    The committed artifact must exist and its ``instrument_sha256`` must equal
    the current script (D-14 provenance); otherwise the caller is told to run
    the committed track first. The merged artifact is written through the same
    three-file writer, and the overwrite guard protects recorded personal
    evidence from a different identity.
    """
    existing, committed_block = _committed_artifact_for_merge(out_dir)
    verdict = decide_anchor_default(committed=committed_block, personal=personal)
    existing_latency = existing.get("latency", {})
    committed_latency = (
        existing_latency.get("committed_fixture") if isinstance(existing_latency, Mapping) else None
    )
    artifact = build_artifact(
        verdict=verdict,
        # The artifact's top-level diagnostics is carried through unchanged; not recomputed.
        committed={**committed_block, "diagnostics": existing.get("diagnostics", {})},
        personal=personal,
        environment=harrier_eval.collect_environment(),
        committed_latency=committed_latency,
    )
    if personal_latency is not None:
        artifact["latency"]["personal_corpus"] = round_floats(dict(personal_latency))
    write_committed_artifact(artifact, out_dir=out_dir, force=force)
    code = EXIT_OK if verdict.evidence_status == EVIDENCE_SUFFICIENT else EXIT_INSUFFICIENT
    return code, artifact


def _llm_anchor_gguf_error(path: Path | None) -> str | None:
    """Return the refusal line for an unusable ``--llm-anchor-gguf``, or ``None``."""
    if path is None:
        return None
    candidate = Path(path)
    if not candidate.is_absolute() or not candidate.is_file():
        return f"--llm-anchor-gguf must be an existing absolute path: {candidate}"
    return None


def _existing_collection_path(db_path: Path, name: str) -> str | None:
    """Return a scratch collection's recorded root, or ``None`` when it is absent.

    ``sif collection add`` refuses a duplicate name, so a resumed stage table
    probes the scratch index read-only and skips an add that already exists.
    A missing or uninitialized database reads as absent.
    """
    try:
        uri = f"file:{Path(db_path).resolve().as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
    except sqlite3.Error:
        return None
    try:
        row = conn.execute("SELECT path FROM collections WHERE name = ?", (name,)).fetchone()
    except sqlite3.Error:
        return None
    finally:
        conn.close()
    return str(row[0]) if row is not None else None


def _run_personal_stages(  # noqa: PLR0913 - the stage runner's explicit inputs
    *,
    out_dir: Path | None,
    db_path: Path,
    roots: Sequence[Path],
    require_languages: Sequence[str],
    label: str,
    scope_labels: Sequence[str],
    llm_anchor_gguf: Path | None,
    force: bool,
) -> tuple[int, dict[str, Any]]:
    """Run the stage table, then replay the saved run it writes (D-01)."""
    commands = build_personal_commands(
        sys.executable, db_path, roots, require_languages=require_languages
    )
    saved_path: Any = None
    for command in commands:
        if command.stage.startswith("collection_add_"):
            index = int(command.stage.rpartition("_")[2])
            root = roots[index - 1]
            name = f"{COLLECTION_PREFIX}-{index}"
            existing_root = _existing_collection_path(db_path, name)
            if existing_root is not None:
                if Path(existing_root).resolve() != Path(root).resolve():
                    detail = {
                        "stage": command.stage,
                        "error": (
                            f"collection {name!r} already records a different root; "
                            "use a fresh --scratch-root"
                        ),
                    }
                    block = insufficient_personal_block(
                        INSUFFICIENT_STAGE_FAILED, detail, roots=roots
                    )
                    return merge_personal(out_dir=out_dir, personal=block, force=force)
                continue
        try:
            proc = harrier_eval.run_command(command, timeout=STAGE_TIMEOUT_SECONDS)
            if proc.returncode != 0:
                raise RuntimeError(
                    f"{command.stage} failed with exit {proc.returncode}: {proc.stderr[-4000:]}"
                )
            if command.stage == "eval":
                payload = harrier_eval.parse_json_stdout(proc, command.stage)
                saved_path = payload["run_path"]
                # Surface the saved run before the merge so a refused merge
                # still leaves a replayable ``--saved-run`` path (WR-12).
                _emit_err(f"personal eval saved run: {saved_path}")
        except (RuntimeError, KeyError) as exc:
            detail = {"stage": command.stage, "error": str(exc)}
            block = insufficient_personal_block(INSUFFICIENT_STAGE_FAILED, detail, roots=roots)
            return merge_personal(out_dir=out_dir, personal=block, force=force)
    if saved_path is None:
        block = insufficient_personal_block(
            INSUFFICIENT_STAGE_FAILED, {"stage": "eval", "error": "no run_path"}, roots=roots
        )
        return merge_personal(out_dir=out_dir, personal=block, force=force)
    return _replay_saved_personal(
        out_dir=out_dir,
        db_path=db_path,
        saved_run=saved_path,
        label=label,
        scope_labels=scope_labels,
        require_languages=require_languages,
        llm_anchor_gguf=llm_anchor_gguf,
        force=force,
        roots=roots,
    )


def _replay_saved_personal(  # noqa: PLR0911, PLR0913 - one exit per refusal/replay outcome
    *,
    out_dir: Path | None,
    db_path: Path,
    saved_run: Any,
    label: str,
    scope_labels: Sequence[str],
    require_languages: Sequence[str],
    llm_anchor_gguf: Path | None,
    force: bool,
    roots: Sequence[Path] = (),
) -> tuple[int, dict[str, Any]]:
    """Replay a saved run: pre-model refusals first, then the embedder.

    Only the saved-run load, the corpus fingerprint check and the target
    resolution are translated to their own insufficient reasons; an index-open
    failure maps to ``stage_failed`` (``stage: database_open``), and the
    embedder load and the identity check keep ``no_embedder`` and
    ``embedder_identity_mismatch`` respectively. Any other ``ValueError`` is an
    internal invariant failure and propagates to ``main``'s exit-1 path.
    """
    import click  # noqa: PLC0415 - deferred import keeps the module stdlib-only

    from sif.cli.error_handling import open_initialized_database  # noqa: PLC0415
    from sif.database.database import Database  # noqa: PLC0415
    from sif.search.personal_bench import (  # noqa: PLC0415
        load_document_metadata,
        load_saved_run,
        require_matching_corpus,
        resolve_saved_targets,
    )

    for key in PERSONAL_REMOVED_ENV:
        os.environ.pop(key, None)
    llm_resolver = None
    gguf_error = _llm_anchor_gguf_error(llm_anchor_gguf)
    if gguf_error is not None:
        _emit_err(f"REFUSED: {gguf_error}")
        return EXIT_REFUSED, {}
    try:
        saved = load_saved_run(saved_run)
    except ValueError as exc:
        block = insufficient_personal_block(INSUFFICIENT_SAVED_RUN_INVALID, exc, roots=roots)
        return merge_personal(out_dir=out_dir, personal=block, force=force)
    try:
        with open_initialized_database(db_path, Database) as db_obj:
            conn = db_obj.connection
            metadata = load_document_metadata(conn, None)
            try:
                require_matching_corpus(saved, metadata)
            except ValueError as exc:
                block = insufficient_personal_block(
                    INSUFFICIENT_FINGERPRINT_MISMATCH, exc, roots=roots
                )
                return merge_personal(out_dir=out_dir, personal=block, force=force)
            try:
                resolve_saved_targets(saved, conn)
            except ValueError as exc:
                block = insufficient_personal_block(
                    INSUFFICIENT_TARGET_UNRESOLVED, exc, roots=roots
                )
                return merge_personal(out_dir=out_dir, personal=block, force=force)

            from sif.cli.commands import eval as sif_eval  # noqa: PLC0415
            from sif.config.settings import get_settings  # noqa: PLC0415

            try:
                manager, dim, _identity, embedder_identity = sif_eval._load_embedder(  # noqa: SLF001
                    get_settings(), False
                )
            except click.ClickException as exc:
                block = insufficient_personal_block(INSUFFICIENT_NO_EMBEDDER, exc, roots=roots)
                return merge_personal(out_dir=out_dir, personal=block, force=force)
            try:
                identity_check = sif_eval._search_identity_check(  # noqa: SLF001
                    db_obj, embedder_identity
                )
            except click.ClickException as exc:
                block = insufficient_personal_block(
                    INSUFFICIENT_IDENTITY_MISMATCH, exc, roots=roots
                )
                return merge_personal(out_dir=out_dir, personal=block, force=force)
            search_fns = build_literal_arms(
                conn,
                embedder=manager.model,
                embedding_dim=dim,
                identity_check=identity_check,
            )
            if llm_anchor_gguf is not None:
                from sif.search.anchor import AnchorResolver  # noqa: PLC0415

                settings = get_settings().model_copy(
                    update={
                        "anchor_backend": "gguf",
                        "anchor_model_path": Path(llm_anchor_gguf),
                    }
                )
                llm_resolver = AnchorResolver(conn, settings)
            # A ValueError from the replay's own invariants is a bug, not
            # evidence: it propagates to main's EXIT_FAIL instead of being
            # rewritten into a legitimate-looking insufficient block (WR-08).
            block = replay_personal_track(
                conn=conn,
                saved=saved,
                search_fns=search_fns,
                corpus_label=label,
                scope_labels=scope_labels,
                llm_resolver=llm_resolver,
                required_languages=require_languages,
            )
    except click.ClickException as exc:
        block = insufficient_personal_block(
            INSUFFICIENT_STAGE_FAILED,
            {"stage": "database_open", "error": str(exc)},
            roots=roots,
        )
        return merge_personal(out_dir=out_dir, personal=block, force=force)
    return merge_personal(
        out_dir=out_dir,
        personal=block,
        personal_latency=block.get("latency"),
        force=force,
    )


def run_personal_track(  # noqa: PLR0911, PLR0913 - the runbook's explicit CLI surface
    *,
    out_dir: Path | None = None,
    scratch_root: Path,
    corpus: Sequence[Path] = (),
    corpus_label: str | None = None,
    require_languages: Sequence[str] = (),
    saved_run: Any = None,
    db: Path | None = None,
    run_stages: bool = False,
    llm_anchor_gguf: Path | None = None,
    insufficient_reason: str | None = None,
    insufficient_detail: Any = None,
    force: bool = False,
    dry_run: bool = False,
    output_json: bool = False,
) -> tuple[int, dict[str, Any]]:
    """Run one personal-track mode and merge its block into the artifact.

    Paths are guarded before any write, the dry run never spawns a subprocess,
    and missing evidence is always recorded as an insufficient block with exit
    code 3 rather than fabricated numbers (D-01 / D-14).
    """
    scratch_root = Path(scratch_root)
    db_path = Path(db) if db is not None else scratch_root / "personal.db"
    try:
        harrier_eval.assert_within_scratch(scratch_root, scratch_root)
        harrier_eval.assert_within_scratch(db_path, scratch_root)
        roots = harrier_eval.resolve_corpus_roots(tuple(Path(root) for root in corpus))
    except ValueError as exc:
        _emit_err(f"REFUSED: {exc}")
        return EXIT_REFUSED, {}
    scope_labels = [root.name for root in roots]
    label = corpus_label or (scope_labels[0] if scope_labels else "personal")

    if dry_run:
        commands = build_personal_commands(
            sys.executable, db_path, roots, require_languages=require_languages
        )
        payload = {
            "scratch_root": str(scratch_root),
            "db_path": str(db_path),
            "corpus_roots": scope_labels,
            "commands": [
                {
                    "stage": command.stage,
                    "argv": command.argv,
                    "env": {
                        key: command.env[key]
                        for key in sorted(SAFE_DRY_RUN_ENV)
                        if key in command.env
                    },
                }
                for command in commands
            ],
        }
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        return EXIT_OK, payload

    # A mistyped GGUF path must refuse before the (up to 6h per stage) personal
    # stage budget is spent; the replay repeats the check defensively.
    if run_stages or saved_run is not None:
        gguf_error = _llm_anchor_gguf_error(llm_anchor_gguf)
        if gguf_error is not None:
            _emit_err(f"REFUSED: {gguf_error}")
            return EXIT_REFUSED, {}
        # A merge that would be refused for a missing or foreign committed
        # artifact must refuse before collection/index/embed/eval run (WR-12).
        _committed_artifact_for_merge(out_dir)

    scratch_root.mkdir(parents=True, exist_ok=True)
    if insufficient_reason is not None:
        if insufficient_reason not in INSUFFICIENT_REASONS:
            _emit_err(
                f"REFUSED: unknown insufficient reason {insufficient_reason!r}; "
                f"expected one of {list(INSUFFICIENT_REASONS)}"
            )
            return EXIT_REFUSED, {}
        block = insufficient_personal_block(insufficient_reason, insufficient_detail, roots=roots)
        return merge_personal(out_dir=out_dir, personal=block, force=force)

    if run_stages:
        code, artifact = _run_personal_stages(
            out_dir=out_dir,
            db_path=db_path,
            roots=roots,
            require_languages=require_languages,
            label=label,
            scope_labels=scope_labels,
            llm_anchor_gguf=llm_anchor_gguf,
            force=force,
        )
    elif saved_run is not None:
        code, artifact = _replay_saved_personal(
            out_dir=out_dir,
            db_path=db_path,
            saved_run=saved_run,
            label=label,
            scope_labels=scope_labels,
            require_languages=require_languages,
            llm_anchor_gguf=llm_anchor_gguf,
            force=force,
            roots=roots,
        )
    else:
        _emit_err(
            "REFUSED: the personal track needs --insufficient-reason, "
            "--saved-run + --db, or --run-stages + --corpus"
        )
        return EXIT_REFUSED, {}
    if output_json and artifact:
        sys.stdout.write(
            json.dumps(_summary(artifact, artifact_paths(out_dir)), indent=2, sort_keys=True) + "\n"
        )
    return code, artifact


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


def default_proof(
    split_results: Mapping[str, Mapping[str, ArmResult]],
    *,
    snapshot: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Prove the default hybrid arm reproduces the held-out snapshot (D-13).

    The comparison object is ``tests/fixtures/bench/heldout_defaults.json``.
    ``bench/b0.json`` is a BM25-only saved run and is never the default
    baseline. ``snapshot`` is injectable so a test can prove a changed value
    fails; a real run always reads the committed file.
    """
    if snapshot is None:
        with open(SNAPSHOT_PATH, encoding="utf-8") as handle:
            snapshot = json.load(handle)
    report = split_results["heldout"]["hybrid"].report
    recorded = snapshot["heldout"]
    abs_diff = abs(report.ndcg_at_10 - recorded["ndcg_at_10"])
    matches = abs_diff <= SNAPSHOT_TOLERANCE and report.hit_at_10 == recorded["hit_at_10"]
    return {
        "baseline": "tests/fixtures/bench/heldout_defaults.json",
        "hybrid_arm_heldout_ndcg_at_10": report.ndcg_at_10,
        "snapshot_ndcg_at_10": recorded["ndcg_at_10"],
        "abs_diff": abs_diff,
        "hybrid_arm_heldout_hit_at_10": report.hit_at_10,
        "snapshot_hit_at_10": recorded["hit_at_10"],
        "tolerance": SNAPSHOT_TOLERANCE,
        "matches": matches,
        "note": (
            "bench/b0.json is a BM25-only saved run, not the default baseline; "
            "the default hybrid arm is compared with the held-out snapshot."
        ),
    }


def build_literal_arms(
    conn: sqlite3.Connection,
    *,
    embedder: Any,
    embedding_dim: int,
    identity_check: Callable[[sqlite3.Connection], Any] | None = None,
) -> dict[str, Callable[[str], list[Any]]]:
    """Build the personal-track arms with literal-mode pipelines (Pitfall 7).

    Every pipeline uses ``parse_prefix=False`` so a query or title that starts
    with ``vec:``/``hyde:``/``lex:``/``anchor:`` stays literal text. ``lex`` and
    ``anchor`` route through the bm25 pipeline, ``hybrid``/``hybrid+anchor``
    through the hybrid pipeline, and ``vec+anchor`` through the vector pipeline.
    Anchors enter only through ``SearchOptions.anchor_terms`` (D-07).
    """
    from sif.core.models import SearchOptions  # noqa: PLC0415 - deferred sif import
    from sif.search.anchor import derive_rule_anchors  # noqa: PLC0415
    from sif.search.hybrid import SearchPipeline  # noqa: PLC0415

    base = SearchOptions(limit=EVAL_K, include_content=False, include_highlights=False)
    pipelines = {
        "bm25": SearchPipeline(
            conn,
            embedder=embedder,
            embedding_dim=embedding_dim,
            default_search_type="bm25",
            parse_prefix=False,
            identity_check=identity_check,
        ),
        "hybrid": SearchPipeline(
            conn,
            embedder=embedder,
            embedding_dim=embedding_dim,
            default_search_type="hybrid",
            parse_prefix=False,
            identity_check=identity_check,
        ),
        "vector": SearchPipeline(
            conn,
            embedder=embedder,
            embedding_dim=embedding_dim,
            default_search_type="vector",
            parse_prefix=False,
            identity_check=identity_check,
        ),
    }

    def anchored(pipeline: Any, query: str) -> list[Any]:
        options = replace(base, anchor_terms=derive_rule_anchors(query))
        return pipeline.search(query, options)

    return {
        "lex": lambda query: pipelines["bm25"].search(query, base),
        "anchor": lambda query: anchored(pipelines["bm25"], query),
        "hybrid": lambda query: pipelines["hybrid"].search(query, base),
        "hybrid+anchor": lambda query: anchored(pipelines["hybrid"], query),
        "vec+anchor": lambda query: anchored(pipelines["vector"], query),
    }


def personal_env(base_env: Mapping[str, str]) -> dict[str, str]:
    """Return the personal-track stage environment (D-01).

    The API key, anchor credentials, index path, prompt overrides and
    model-type/name pins are removed so the shipped default embedder and
    factory ranking apply. The cache directory is never overridden: it
    locates both the model cache and saved runs, and pointing it at an empty
    directory triggers a download.
    """
    env = dict(base_env)
    for key in PERSONAL_REMOVED_ENV:
        env.pop(key, None)
    env.update(harrier_eval.PINNED_RANKING_ENV)
    return env


def build_personal_commands(
    python: str,
    db_path: Path,
    corpus_roots: Sequence[Path],
    *,
    require_languages: Sequence[str] = (),
) -> list[harrier_eval.ArmCommand]:
    """Build the ordered argv-only stage table for the personal track (D-01).

    The final eval saves its run (no ``--no-save``) so the replay has a saved
    run to grade; ``--min-heldout 101`` makes the 0.01 gate admissible. The
    collection stages are idempotent: a reused scratch DB whose collection
    already records the same root skips the add (``collection add`` refuses a
    duplicate name), so a resumed run continues incrementally; a reused name
    bound to a different root is refused as ``stage_failed``. The embed stage
    omits ``--force`` so that resumed run keeps its existing embeddings.
    """
    base = [python, "-m", "sif.cli.main", "-q", "--index", str(db_path)]
    env = personal_env(os.environ)
    commands: list[harrier_eval.ArmCommand] = []
    for index, root in enumerate(corpus_roots, start=1):
        commands.append(
            harrier_eval.ArmCommand(
                stage=f"collection_add_{index}",
                argv=[
                    *base,
                    "collection",
                    "add",
                    str(root),
                    "--name",
                    f"{COLLECTION_PREFIX}-{index}",
                ],
                env=env,
            )
        )
    commands.append(
        harrier_eval.ArmCommand(stage="index_update", argv=[*base, "index", "update"], env=env)
    )
    commands.append(
        harrier_eval.ArmCommand(
            stage="index_embed",
            argv=[*base, "index", "embed", "--chunk-strategy", "auto"],
            env=env,
        )
    )
    eval_argv = [*base, "eval", "--personal", "--all", "--min-heldout", "101"]
    for language in require_languages:
        eval_argv.extend(["--require-language", language])
    eval_argv.append("--json")
    commands.append(harrier_eval.ArmCommand(stage="eval", argv=eval_argv, env=env))
    return commands


def latency_from(samples: Sequence[float], cold_start_ms: float | None) -> dict[str, Any]:
    """Return one personal arm's latency observation in the 27-01 key shape."""
    from sif.search.benchmark import percentile  # noqa: PLC0415 - deferred sif import

    return {
        "cold_start_ms": cold_start_ms,
        "p50_ms": percentile(samples, 50),
        "p95_ms": percentile(samples, 95),
        "samples": len(samples),
    }


def personal_series(
    queries: Sequence[Any],
    search_fn: Callable[[str], list[Any]],
) -> tuple[list[float], list[float]]:
    """Evaluate known-item queries and return nDCG@10 / Hit@10 in saved order.

    Grading is the product path (``evaluate_known_items`` by document id); the
    runbook never reimplements metric arithmetic.
    """
    from sif.search.personal_bench import evaluate_known_items  # noqa: PLC0415

    evaluations = evaluate_known_items(queries, search_fn)
    return (
        [evaluation.ndcg_at_10 for evaluation in evaluations],
        [evaluation.hit_at_10 for evaluation in evaluations],
    )


def _timed_series(
    queries: Sequence[Any],
    search_fn: Callable[[str], list[Any]],
) -> tuple[list[Any], dict[str, Any]]:
    """Evaluate one arm while recording per-call latency (first call cold)."""
    from sif.search.personal_bench import evaluate_known_items  # noqa: PLC0415

    samples: list[float] = []
    cold: list[float] = []
    counter = {"call": 0}

    def timed(query: str) -> list[Any]:
        start = time.perf_counter()
        results = search_fn(query)
        elapsed = (time.perf_counter() - start) * 1000.0
        if counter["call"] == 0:
            cold.append(elapsed)
        else:
            samples.append(elapsed)
        counter["call"] += 1
        return results

    evaluations = evaluate_known_items(queries, timed)
    return evaluations, latency_from(samples, cold[0] if cold else None)


def _personal_queries(saved: Any, resolved: Sequence[str]) -> list[Any]:
    """Build the evaluator's known-item queries from saved records (D-01)."""
    from sif.search.personal_bench import SynthesizedQuery  # noqa: PLC0415

    return [
        SynthesizedQuery(
            query=record.query,
            target_doc_id=resolved_id,
            target_path=record.target_path,
            leg=record.leg,
            language=record.language,
            length_bucket=record.length_bucket,
            split=record.split,
        )
        for record, resolved_id in zip(saved.queries, resolved, strict=True)
    ]


def _insufficient_group_names(
    per_leg: Mapping[str, Mapping[str, Any]],
    per_language: Mapping[str, Mapping[str, Any]],
    per_leg_language: Mapping[str, Mapping[str, Mapping[str, Any]]],
    suppressed: Sequence[str],
) -> list[str]:
    """Name every gate with fewer than ``SUPPRESS_BELOW`` queries (D-09)."""
    names = set(suppressed)
    for leg, gate in per_leg.items():
        if gate["n"] < SUPPRESS_BELOW:
            names.add(f"leg={leg}")
    for language, gate in per_language.items():
        if gate["n"] < SUPPRESS_BELOW:
            names.add(f"language={language}")
    for leg, languages in per_leg_language.items():
        for language, gate in languages.items():
            if gate["n"] < SUPPRESS_BELOW:
                names.add(f"leg={leg}/language={language}")
    return sorted(names)


def _llm_diagnostic_arm(  # noqa: PLR0913 - the diagnostic arm's explicit inputs
    conn: sqlite3.Connection,
    saved: Any,
    queries: Sequence[Any],
    *,
    baseline_all: Sequence[float],
    split_indices: Mapping[str, Sequence[int]],
    llm_resolver: Any,
) -> dict[str, Any]:
    """Replay the optional LLM generator arm as an isolated diagnostic (D-04/D-05).

    Anchors come from ``AnchorResolver.resolve`` and enter only through
    ``SearchOptions.anchor_terms`` on the literal BM25 pipeline. The block is
    labelled ``enters_decision: false`` and reports its own calls, hits and
    fallback reasons; it never enters ``decide_anchor_default``.
    """
    from sif.core.models import SearchOptions  # noqa: PLC0415 - deferred sif import
    from sif.search.benchmark import ndcg_at_k  # noqa: PLC0415
    from sif.search.hybrid import SearchPipeline  # noqa: PLC0415
    from sif.search.personal_bench import noise_gate  # noqa: PLC0415

    pipeline = SearchPipeline(
        conn,
        embedder=None,
        embedding_dim=1,
        default_search_type="bm25",
        parse_prefix=False,
    )
    base = SearchOptions(limit=EVAL_K, include_content=False, include_highlights=False)
    ndcg = {"tuning": [], "heldout": []}
    hit = {"tuning": [], "heldout": []}
    backend: str | None = None
    generator_calls = 0
    cache_hits = 0
    fallback_reasons: dict[str, int] = {}
    for record, query in zip(saved.queries, queries, strict=True):
        resolution = llm_resolver.resolve(record.query)
        backend = resolution.backend
        generator_calls += resolution.generator_calls
        cache_hits += resolution.cache_hits
        if resolution.fallback_reason:
            fallback_reasons[resolution.fallback_reason] = (
                fallback_reasons.get(resolution.fallback_reason, 0) + 1
            )
        results = pipeline.search(record.query, replace(base, anchor_terms=resolution.terms))
        grades = [1 if result.document_id == query.target_doc_id else 0 for result in results]
        ndcg[record.split].append(ndcg_at_k(grades, [1], EVAL_K))
        hit[record.split].append(1.0 if any(grades) else 0.0)
    all_ndcg = [*ndcg["tuning"], *ndcg["heldout"]]
    all_hit = [*hit["tuning"], *hit["heldout"]]
    denominator = cache_hits + generator_calls
    main_pair: dict[str, Any] = {
        "baseline": MAIN_PAIR[0],
        "candidate": "llm_anchor",
        "role": "diagnostic",
    }
    for split in SPLITS:
        baseline = [baseline_all[index] for index in split_indices[split]]
        main_pair[split] = noise_gate(baseline, ndcg[split]).to_dict()
    return {
        "status": "ran",
        "role": "optional diagnostic",
        "enters_decision": False,
        "backend": backend,
        "arms": {
            "n": len(all_ndcg),
            "mean_ndcg_at_10": math.fsum(all_ndcg) / len(all_ndcg) if all_ndcg else 0.0,
            "mean_hit_at_10": math.fsum(all_hit) / len(all_hit) if all_hit else 0.0,
        },
        "main_pair": main_pair,
        "costs": {
            "backend": backend,
            "generator_calls": generator_calls,
            "cache_hits": cache_hits,
            "cache_hit_rate": cache_hits / denominator if denominator else None,
            "fallback_reasons": fallback_reasons,
        },
    }


def replay_personal_track(  # noqa: PLR0913 - the runbook's explicit evidence inputs
    *,
    conn: sqlite3.Connection,
    saved: Any,
    search_fns: Mapping[str, Callable[[str], list[Any]]],
    corpus_label: str,
    scope_labels: Sequence[str] = (),
    llm_resolver: Any = None,
    required_languages: Sequence[str] = (),
) -> dict[str, Any]:
    """Replay a saved personal run through the literal-mode arms (D-01/D-02).

    Fingerprints are recomputed from the current metadata, targets resolve by
    document id, and every arm grades through ``evaluate_known_items``. The
    returned block is aggregate-only: counts, fingerprints, basenames, means
    and gates; it never contains query text, document ids or absolute paths.
    """
    from types import SimpleNamespace  # noqa: PLC0415

    from sif.search.personal_bench import (  # noqa: PLC0415 - deferred sif import
        group_noise_gates,
        language_noise_gates,
        leg_language_noise_gates,
        leg_noise_gates,
        load_document_metadata,
        noise_gate,
        require_matching_corpus,
        resolve_saved_targets,
        saved_run_to_dict,
    )

    metadata = load_document_metadata(conn, None)
    fingerprint = require_matching_corpus(saved, metadata)
    resolved = resolve_saved_targets(saved, conn)
    queries = _personal_queries(saved, resolved)
    items = [SimpleNamespace(grades={query.target_doc_id: 1}) for query in queries]
    split_indices = {
        split: [index for index, record in enumerate(saved.queries) if record.split == split]
        for split in SPLITS
    }
    split_results: dict[str, dict[str, ArmResult]] = {split: {} for split in SPLITS}
    all_evaluations: dict[str, list[Any]] = {}
    latency: dict[str, dict[str, Any]] = {}
    for arm in ARMS:
        evaluations, arm_latency = _timed_series(queries, search_fns[arm])
        all_evaluations[arm] = evaluations
        latency[arm] = arm_latency
        for split in SPLITS:
            indices = split_indices[split]
            split_results[split][arm] = ArmResult(
                evaluations=[evaluations[index] for index in indices],
                report=None,
                items=[items[index] for index in indices],
            )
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
    baseline_all = [evaluation.ndcg_at_10 for evaluation in all_evaluations[MAIN_PAIR[0]]]
    candidate_all = [evaluation.ndcg_at_10 for evaluation in all_evaluations[MAIN_PAIR[1]]]
    main_pair["overall"] = noise_gate(baseline_all, candidate_all).to_dict()

    tuning_gate = main_pair["tuning"]
    adequacy = {
        "passed": adequacy_passed(tuning_gate),
        "n": tuning_gate["n"],
        "mean_delta": tuning_gate["mean_delta"],
        "ci_low": tuning_gate["ci_low"],
        "ci_high": tuning_gate["ci_high"],
        "helped": tuning_gate["helped"],
        "hurt": tuning_gate["hurt"],
        "unchanged": tuning_gate["unchanged"],
        "noise_floor": tuning_gate["noise_floor"],
        "rule": ADEQUACY_RULE,
        "phase25_reference_delta": PHASE25_REFERENCE_DELTA,
        "phase25_mechanism": PHASE25_MECHANISM,
        "shipped_route_mechanism": SHIPPED_ROUTE_MECHANISM,
        "note": ADEQUACY_NOTE,
        "heldout_read": False,
    }
    tuning_ranking = tuning_ranking_block(split_results)

    _legs, leg_splits = leg_noise_gates(saved.queries, baseline_all, candidate_all)
    language_splits = language_noise_gates(saved.queries, baseline_all, candidate_all)
    leg_language_splits = leg_language_noise_gates(saved.queries, baseline_all, candidate_all)
    group_gates, suppressed = group_noise_gates(saved.queries, baseline_all, candidate_all)
    per_leg = {leg: splits["heldout"].to_dict() for leg, splits in leg_splits.items()}
    per_leg_tuning = {leg: splits["tuning"].to_dict() for leg, splits in leg_splits.items()}
    per_language = {
        language: splits["heldout"].to_dict() for language, splits in language_splits.items()
    }
    per_language_tuning = {
        language: splits["tuning"].to_dict() for language, splits in language_splits.items()
    }
    per_leg_language = {
        leg: {language: splits["heldout"].to_dict() for language, splits in languages.items()}
        for leg, languages in leg_language_splits.items()
    }
    per_leg_language_tuning = {
        leg: {language: splits["tuning"].to_dict() for language, splits in languages.items()}
        for leg, languages in leg_language_splits.items()
    }
    insufficient_groups = _insufficient_group_names(
        per_leg, per_language, per_leg_language, suppressed
    )

    rules_resolution = SimpleNamespace(
        backend="rules", generator_calls=0, cache_hits=0, fallback_reason=None
    )
    # The personal track's ``anchor`` arm injects derived anchors through
    # ``SearchOptions.anchor_terms``; it never traverses the shipped ``anchor:``
    # route, so the cost row must not claim that route's source (WR-10).
    costs = {
        arm: cost_summary(
            arm,
            rules_resolution if arm == "anchor" else None,
            anchor_source=PERSONAL_ANCHOR_SOURCE,
        )
        for arm in ARMS
    }
    if llm_resolver is None:
        llm_generator_arm: dict[str, Any] = {
            "status": "not_run",
            "reason": "optional diagnostic arm; no local GGUF supplied",
            "enters_decision": False,
        }
    else:
        llm_generator_arm = _llm_diagnostic_arm(
            conn,
            saved,
            queries,
            baseline_all=baseline_all,
            split_indices=split_indices,
            llm_resolver=llm_resolver,
        )

    saved_payload = saved_run_to_dict(saved)
    saved_run_sha256 = hashlib.sha256(
        json.dumps(saved_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    heldout_n = main_pair["heldout"]["n"]
    return {
        "status": "ran",
        "role": "verdict_track",
        "admissible_for_adopt": heldout_n >= MIN_HELDOUT_FOR_EPSILON_WIN
        and bool(main_pair["heldout"]["sufficient"]),
        "reason": None,
        "detail": None,
        "corpus": {
            "label": corpus_label,
            "scope_labels": list(scope_labels),
            "fingerprint": fingerprint,
            "documents": len(metadata),
        },
        "model": saved.model,
        "retrieval": saved.retrieval,
        "top_k": saved.top_k,
        "required_languages": list(required_languages),
        "saved_run_sha256": saved_run_sha256,
        "query_set_fingerprint": harrier_eval.query_set_fingerprint(saved_payload),
        "queries": {
            "tuning": len(split_indices["tuning"]),
            "heldout": len(split_indices["heldout"]),
        },
        "adequacy": {
            "heldout_floor": MIN_HELDOUT_FOR_EPSILON_WIN,
            "heldout_n": heldout_n,
            "adequate": heldout_n >= MIN_HELDOUT_FOR_EPSILON_WIN
            and bool(main_pair["heldout"]["sufficient"]),
        },
        "tuning_adequacy": adequacy,
        "tuning_ranking": tuning_ranking,
        "arms": arms,
        "main_pair": main_pair,
        "secondary_pair": secondary_pair,
        "per_leg": per_leg,
        "per_leg_tuning": per_leg_tuning,
        "per_language": per_language,
        "per_language_tuning": per_language_tuning,
        "per_leg_language": per_leg_language,
        "per_leg_language_tuning": per_leg_language_tuning,
        "groups": [group.to_dict() for group in group_gates],
        "insufficient_groups": insufficient_groups,
        "costs": costs,
        "llm_generator_arm": llm_generator_arm,
        "latency": latency,
        "notes": [
            "Known-item grading: one grade-1 target per query, graded through document "
            "id; Recall@10 equals Hit@10 by definition (total_relevant = 1).",
            "This block records aggregate means, gates, fingerprints and corpus "
            "basenames only; it never records query text, document paths or ids.",
        ],
    }


def _skipped_committed_block(adequacy: Mapping[str, Any]) -> dict[str, Any]:
    """Return the committed block when tuning adequacy fails (D-03 stage order).

    Every key is retained with an empty value so consumers see the same shape;
    no four-arm budget is spent and the run ends insufficient.
    """
    fixture = load_fixture()
    queries = {
        "tuning": sum(1 for query in fixture.get("queries", []) if query.get("split") == "tuning"),
        "heldout": sum(
            1 for query in fixture.get("queries", []) if query.get("split") == "heldout"
        ),
    }
    return {
        "role": "reproducible_comparison",
        "admissible_for_adopt": False,
        "diagnostic_only": True,
        "four_arm_run": "skipped_tuning_adequacy_failed",
        "fixture": _fixture_declaration(),
        "queries": queries,
        "tuning_adequacy": dict(adequacy),
        "tuning_ranking": None,
        "default_proof": None,
        "arms": {},
        "main_pair": None,
        "secondary_pair": None,
        "per_leg": None,
        "per_language": {"status": "insufficient", "reason": "fixture has no language field"},
        "costs": {},
        "rows": [],
        "diagnostics": {},
        "latency": {},
    }


def run_committed_track() -> tuple[int, dict[str, Any]]:
    """Run the committed fixture track end to end and return its artifact block.

    Stage order is enforced here (D-03): fixture hash, database build and
    tuning adequacy all precede any four-arm budget. A failed adequacy spends
    no four-arm evaluation and returns the insufficient exit code.
    """
    _assert_fixture_unchanged()
    conn = build_committed_db()
    try:
        adequacy = tuning_adequacy(conn)
        if not adequacy["passed"]:
            return EXIT_INSUFFICIENT, _skipped_committed_block(adequacy)
        functions, pipelines = build_committed_arms(conn)
        split_results: dict[str, dict[str, ArmResult]] = {}
        split_items: dict[str, list[Any]] = {}
        for split in SPLITS:
            split_results[split] = {
                arm: evaluate_arm(split, search_fn) for arm, search_fn in functions.items()
            }
            split_items[split] = split_results[split][MAIN_PAIR[0]].items
        proof = default_proof(split_results)
        if not proof["matches"]:
            raise ValueError(
                "default hybrid arm does not reproduce the held-out snapshot "
                f"(abs diff {proof['abs_diff']:.12f}); refusing to continue"
            )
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
        "four_arm_run": "ran",
        "fixture": _fixture_declaration(),
        "queries": {
            "tuning": len(split_items["tuning"]),
            "heldout": len(split_items["heldout"]),
        },
        "tuning_adequacy": adequacy,
        "tuning_ranking": tuning_ranking_block(split_results),
        "default_proof": proof,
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
        "keep-default or insufficient-evidence is reachable from this track."
    )


def build_artifact(
    *,
    verdict: AnchorVerdict,
    committed: Mapping[str, Any],
    personal: Mapping[str, Any],
    environment: Mapping[str, Any],
    committed_latency: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble the authoritative artifact from one committed-track run."""
    working = copy.deepcopy(dict(committed))
    latency_sub = working.pop("latency", {})
    if committed_latency is not None:
        latency_sub = dict(committed_latency)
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


def render_report(  # noqa: C901, PLR0912, PLR0915 - one straight-line renderer per section
    artifact: Mapping[str, Any],
    *,
    paths: tuple[Path, Path, Path] | None = None,
) -> str:
    """Render the curated Markdown verdict report from the artifact."""
    if paths is None:
        paths = artifact_paths()
    committed = artifact["tracks"]["committed_fixture"]
    main_pair = committed.get("main_pair") or {}
    secondary = committed.get("secondary_pair") or {}
    arms = committed.get("arms") or {}
    per_leg = committed.get("per_leg") or {}
    costs = committed.get("costs") or {}
    adequacy = committed.get("tuning_adequacy") or {}
    ranking = committed.get("tuning_ranking") or {}
    proof = committed.get("default_proof") or {}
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
        f"### Main pair: {main_pair.get('candidate', MAIN_PAIR[1])} vs "
        f"{main_pair.get('baseline', MAIN_PAIR[0])}",
        "",
        "| Split | N | baseline mean | candidate mean | mean delta | 95% CI | 1/N floor "
        "| helped/hurt/unchanged | winner |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    if main_pair:
        lines.append(_gate_line("tuning", main_pair["tuning"]))
        lines.append(_gate_line("held-out", main_pair["heldout"]))
    else:
        lines.append(
            "| skipped | tuning adequacy failed, so no four-arm budget was spent | | | | | | | |"
        )
    lines.extend(
        [
            "",
            "### Tuning adequacy",
            "",
            f"- Rule: {adequacy.get('rule', 'not recorded')}",
            f"- N: {adequacy.get('n')} | mean delta: {_fmt(adequacy.get('mean_delta'))} | "
            f"95% CI: [{_fmt(adequacy.get('ci_low'))}, {_fmt(adequacy.get('ci_high'))}] | "
            f"helped/hurt/unchanged: {adequacy.get('helped')}/{adequacy.get('hurt')}/"
            f"{adequacy.get('unchanged')} | passed: {adequacy.get('passed')}",
            f"- Phase 25 reference delta: {_fmt(adequacy.get('phase25_reference_delta'))} "
            f"({adequacy.get('phase25_mechanism', 'n/a')})",
            f"- Shipped route mechanism: {adequacy.get('shipped_route_mechanism', 'n/a')}",
            f"- Note: {adequacy.get('note', 'n/a')}",
            "",
            "### Tuning ranking",
            "",
            "| rank | arm | mean nDCG@10 | gap to best | tie group |",
            "|---|---|---|---|---|",
        ]
    )
    if ranking:
        lines.extend(
            f"| {row.get('rank')} | {row.get('arm')} | {_fmt(row.get('mean_ndcg_at_10'))} | "
            f"{_fmt(row.get('gap_to_best'))} | {row.get('in_tie_group')} |"
            for row in ranking.get("arms", [])
        )
    lines.extend(
        [
            "",
            f"Tie group: {ranking.get('tie_group')}. Candidate: {ranking.get('candidate')} "
            f"(rank {ranking.get('candidate_rank_among_all_arms')} of all arms, "
            f"{ranking.get('candidate_rank_among_promotable')} among promotable). "
            f"Screen passed: {(ranking.get('screen') or {}).get('passed')}. "
            f"{ranking.get('rule', '')}",
            "",
            "### Four arms",
            "",
            "| Split | arm | mean nDCG@10 | mean Recall@10 | mean Hit@10 |",
            "|---|---|---|---|---|",
        ]
    )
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
            "### Default proof",
            "",
            "| metric | hybrid arm (held-out) | snapshot | abs diff |",
            "|---|---|---|---|",
            f"| nDCG@10 | {_fmt(proof.get('hybrid_arm_heldout_ndcg_at_10'))} | "
            f"{_fmt(proof.get('snapshot_ndcg_at_10'))} | {_fmt(proof.get('abs_diff'))} |",
            f"| Hit@10 | {_fmt(proof.get('hybrid_arm_heldout_hit_at_10'))} | "
            f"{_fmt(proof.get('snapshot_hit_at_10'))} | |",
            "",
            f"Baseline: {proof.get('baseline')}. Tolerance: {proof.get('tolerance')}. "
            f"Matches: {proof.get('matches')}. {proof.get('note', '')}",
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
    personal = artifact.get("tracks", {}).get("personal_corpus") or {}
    personal_status = personal.get("status")
    lines.extend(["", "## Personal corpus track", ""])
    if personal_status == "ran":
        personal_corpus = personal.get("corpus") or {}
        personal_model = personal.get("model") or {}
        personal_pair = personal.get("main_pair") or {}
        personal_heldout = personal_pair.get("heldout") or {}
        lines.extend(
            [
                f"- Corpus: {personal_corpus.get('label')} "
                f"({personal_corpus.get('documents')} documents); "
                f"fingerprint: {personal_corpus.get('fingerprint')}",
                f"- Model: {personal_model.get('model_name')} "
                f"({personal_model.get('model_type')}); retrieval: {personal.get('retrieval')}; "
                f"top_k: {personal.get('top_k')}",
                f"- Held-out N: {personal_heldout.get('n')}; admissible for adopt: "
                f"{personal.get('admissible_for_adopt')}",
                "",
                "| Split | N | baseline mean | candidate mean | mean delta | 95% CI | "
                "1/N floor | helped/hurt/unchanged | winner |",
                "|---|---|---|---|---|---|---|---|---|",
            ]
        )
        lines.extend(
            _gate_line(split, personal_pair[split])
            for split in SPLITS
            if isinstance(personal_pair.get(split), Mapping)
        )
        lines.extend(
            [
                "",
                "### Personal per-leg",
                "",
                "| leg | N | mean delta | 1/N floor | sufficient | winner |",
                "|---|---|---|---|---|---|",
            ]
        )
        for leg, gate_block in (personal.get("per_leg") or {}).items():
            lines.append(
                f"| {leg} | {gate_block.get('n', 0)} | "
                f"{_fmt(gate_block.get('mean_delta'))} | "
                f"{_fmt(gate_block.get('noise_floor'))} | "
                f"{gate_block.get('sufficient')} | {gate_block.get('winner')} |"
            )
        lines.extend(
            [
                "",
                "### Personal per-language",
                "",
                "| language | N | mean delta | 1/N floor | sufficient | winner |",
                "|---|---|---|---|---|---|",
            ]
        )
        for language, gate_block in (personal.get("per_language") or {}).items():
            lines.append(
                f"| {language} | {gate_block.get('n', 0)} | "
                f"{_fmt(gate_block.get('mean_delta'))} | "
                f"{_fmt(gate_block.get('noise_floor'))} | "
                f"{gate_block.get('sufficient')} | {gate_block.get('winner')} |"
            )
        lines.extend(
            [
                "",
                "### Personal per-leg x per-language",
                "",
                "| leg | language | N | mean delta | 1/N floor | sufficient | winner |",
                "|---|---|---|---|---|---|---|",
            ]
        )
        for leg, languages in (personal.get("per_leg_language") or {}).items():
            for language, gate_block in languages.items():
                lines.append(
                    f"| {leg} | {language} | {gate_block.get('n', 0)} | "
                    f"{_fmt(gate_block.get('mean_delta'))} | "
                    f"{_fmt(gate_block.get('noise_floor'))} | "
                    f"{gate_block.get('sufficient')} | {gate_block.get('winner')} |"
                )
        insufficient = ", ".join(personal.get("insufficient_groups") or []) or "none"
        lines.extend(
            [
                "",
                f"Insufficient groups (N < {SUPPRESS_BELOW}): {insufficient}",
                "",
                "### Personal costs",
                "",
                "| arm | backend | generator_calls | cache_hits | cache_hit_rate |",
                "|---|---|---|---|---|",
            ]
        )
        for arm, cost in (personal.get("costs") or {}).items():
            lines.append(
                f"| {arm} | {cost.get('backend')} | {cost.get('generator_calls')} | "
                f"{cost.get('cache_hits')} | {cost.get('cache_hit_rate')} |"
            )
        llm = personal.get("llm_generator_arm") or {}
        lines.extend(
            [
                "",
                "### LLM diagnostic arm",
                "",
                f"- status: {llm.get('status')}; enters decision: {llm.get('enters_decision')}",
            ]
        )
        if llm.get("status") == "ran":
            llm_costs = llm.get("costs") or {}
            lines.append(
                f"- backend: {llm.get('backend')}; generator_calls: "
                f"{llm_costs.get('generator_calls')}; cache_hits: {llm_costs.get('cache_hits')}; "
                f"cache_hit_rate: {llm_costs.get('cache_hit_rate')}; fallback_reasons: "
                f"{llm_costs.get('fallback_reasons')}"
            )
        else:
            lines.append(f"- {llm.get('reason')}")
    else:
        lines.extend(
            [
                f"Status: {personal_status} -- {personal.get('reason')}.",
                "",
                "The verdict track has insufficient evidence; the default is unchanged "
                "(keep-default).",
            ]
        )

    lines.extend(
        [
            "",
            "## Limitation",
            "",
            str(artifact.get("limitation", "")),
            "",
            THRESHOLD_BOUNDARY_NOTE,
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
    """Return the identity a rerun must match to overwrite an existing artifact.

    A personal run on the same corpus fingerprint but a different saved run or
    query set is not comparable, so both are part of the identity the overwrite
    guard enforces.
    """
    tracks = artifact.get("tracks", {})
    committed = tracks.get("committed_fixture", {}) if isinstance(tracks, Mapping) else {}
    personal = tracks.get("personal_corpus", {}) if isinstance(tracks, Mapping) else {}
    fixture = committed.get("fixture", {}) if isinstance(committed, Mapping) else {}
    corpus = personal.get("corpus") if isinstance(personal, Mapping) else None
    fingerprint = corpus.get("fingerprint") if isinstance(corpus, Mapping) else None
    saved_run = personal.get("saved_run_sha256") if isinstance(personal, Mapping) else None
    query_set = personal.get("query_set_fingerprint") if isinstance(personal, Mapping) else None
    return (
        artifact.get("decision"),
        artifact.get("evidence_status"),
        fixture.get("sha256") if isinstance(fixture, Mapping) else None,
        personal.get("status") if isinstance(personal, Mapping) else None,
        personal.get("reason") if isinstance(personal, Mapping) else None,
        fingerprint,
        saved_run,
        query_set,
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
    parser.add_argument(
        "--preflight-only",
        action="store_true",
        help="Evaluate tuning adequacy only, print it as JSON, and write no artifact",
    )
    parser.add_argument(
        "--corpus",
        action="append",
        type=Path,
        default=None,
        help="Approved corpus root for the personal track (repeatable)",
    )
    parser.add_argument(
        "--corpus-label",
        default=None,
        help="Corpus label recorded in the artifact (default: first root's basename)",
    )
    parser.add_argument(
        "--require-language",
        action="append",
        dest="require_language",
        default=None,
        help="Widen sampling until this language has enough held-out queries (repeatable)",
    )
    parser.add_argument(
        "--scratch-root",
        type=Path,
        default=DEFAULT_SCRATCH_ROOT,
        help="Scratch root for the personal DB (default: .planning/tmp/phase-27)",
    )
    parser.add_argument("--db", type=Path, default=None, help="Personal scratch DB path")
    parser.add_argument(
        "--saved-run", type=Path, default=None, help="Saved run to replay on the personal track"
    )
    parser.add_argument(
        "--run-stages",
        action="store_true",
        help="Run the personal stage table, then replay the saved run it writes",
    )
    parser.add_argument(
        "--llm-anchor-gguf",
        type=Path,
        default=None,
        help="Optional local GGUF for the diagnostic LLM anchor arm (never enters the verdict)",
    )
    parser.add_argument(
        "--insufficient-reason",
        choices=INSUFFICIENT_REASONS,
        default=None,
        help="Record a scripted insufficient personal block instead of running",
    )
    parser.add_argument(
        "--insufficient-detail",
        default=None,
        help="Detail text recorded (and redacted) with --insufficient-reason",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the personal stage plan as JSON without running anything",
    )
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable summary")
    return parser


def _run_preflight() -> int:
    """Run the tuning-only adequacy gate; stdout JSON, no artifact writes."""
    _assert_fixture_unchanged()
    conn = build_committed_db()
    try:
        adequacy = tuning_adequacy(conn)
    finally:
        conn.close()
    sys.stdout.write(json.dumps(adequacy, sort_keys=True) + "\n")
    _emit_err(
        f"tuning adequacy: passed={adequacy['passed']} n={adequacy['n']} "
        f"mean_delta={adequacy['mean_delta']:.9f} helped={adequacy['helped']} "
        f"hurt={adequacy['hurt']} unchanged={adequacy['unchanged']}"
    )
    return EXIT_OK if adequacy["passed"] else EXIT_INSUFFICIENT


def _personal_cli(args: argparse.Namespace) -> int:
    """Validate the personal-track option combination and run it."""
    has_script = args.insufficient_reason is not None
    has_saved = args.saved_run is not None and args.db is not None
    has_stages = bool(args.run_stages and args.corpus)
    if not (has_script or has_saved or has_stages):
        _emit_err(
            "REFUSED: --track personal needs --insufficient-reason, "
            "--saved-run + --db, or --run-stages + --corpus"
        )
        return EXIT_REFUSED
    code, _artifact = run_personal_track(
        out_dir=args.out_dir,
        scratch_root=args.scratch_root,
        corpus=tuple(args.corpus or ()),
        corpus_label=args.corpus_label,
        require_languages=tuple(args.require_language or ()),
        saved_run=args.saved_run,
        db=args.db,
        run_stages=args.run_stages,
        llm_anchor_gguf=args.llm_anchor_gguf,
        insufficient_reason=args.insufficient_reason,
        insufficient_detail=args.insufficient_detail,
        force=args.force,
        dry_run=args.dry_run,
        output_json=args.json,
    )
    return code


def main(argv: list[str] | None = None) -> int:  # noqa: PLR0911 - exit-code mapping by mode
    """Run the requested mode; return 0 success, 1 failure, 2 refusal, 3 insufficient."""
    args = build_parser().parse_args(argv)
    if args.track == "personal":
        try:
            return _personal_cli(args)
        except RuntimeError as exc:
            _emit_err(f"REFUSED: {exc}")
            return EXIT_REFUSED
        except (OSError, sqlite3.Error, ValueError) as exc:
            _emit_err(f"FAIL: {exc}")
            return EXIT_FAIL
    try:
        if args.preflight_only:
            return _run_preflight()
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
