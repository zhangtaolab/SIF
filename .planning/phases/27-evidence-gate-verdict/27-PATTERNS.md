# Phase 27: Evidence Gate & Verdict - Pattern Map

**Mapped:** 2026-11-30
**Files analyzed:** 7 (2 new code/test, 3 new artifacts, 2 modified docs)
**Analogs found:** 7 / 7

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `scripts/four_arm_eval.py` (new) | runbook / offline evidence script | batch (fixture-wide eval) + artifact transform | `scripts/chunk_sweep.py` (artifact/verdict/overwrite) + `scripts/harrier_eval.py` (write_json, scratch guard, adequacy) | exact |
| `tests/unit/scripts/test_four_arm_eval.py` (new) | test (pure-function unit battery) | batch | `tests/unit/scripts/test_chunk_sweep.py` (`_load_module` spec-load pattern) + `tests/unit/scripts/test_harrier_eval.py` | exact |
| `.planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json` (new, generated) | artifact (authoritative JSON) | transform | `.planning/phases/25-.../bench/spike-verdict.json` (rows + verdict + reproducibility envelope) / `.planning/milestones/v1.2-phases/23-.../bench/harrier-verdict.json` (envelope) | exact |
| `.planning/phases/27-evidence-gate-verdict/bench/four-arm-delta.csv` (new, generated) | artifact (CSV, same source as JSON) | transform | `.planning/phases/25-.../bench/spike-delta.csv` (per-query per-arm delta columns) | exact |
| `.planning/phases/27-evidence-gate-verdict/27-VERDICT.md` (new) | report (curated Markdown) | transform | `docs/benchmarking.md` §"Embedder Substitution Evidence" / §"Chunk-Size/Overlap Sweep" table style | role-match |
| `docs/benchmarking.md` (modified) | documentation (hand-maintained) | — | same file: §"Held-Out Evidence and the Defaults Rule", §"Embedder Substitution Evidence", §"Chunk-Size/Overlap Sweep" | exact |
| `.planning/PROJECT.md` (modified) | documentation (Key Decisions row) | — | `.planning/PROJECT.md:170-223` Key Decisions table (esp. Phase 23/25/26 rows) | exact |

Scope guard (from CONTEXT/RESEARCH): no `src/sif` change, no `SearchOptions` change, no new dependency, no fixture edit, no MCP/wire-golden change. The runbook is the only product-facing code and it lives outside `--cov=src/sif`.

## Pattern Assignments

### `scripts/four_arm_eval.py` (runbook, batch + transform)

**Analogs:** `scripts/chunk_sweep.py` (primary — artifact/verdict/overwrite/exit-code), `scripts/harrier_eval.py` (secondary — `write_json`, `assert_within_scratch`, `preflight_adequacy`, `build_artifact`).

**Imports / module header** — `scripts/harrier_eval.py:1-36` and `scripts/chunk_sweep.py:1-53`:
```python
#!/usr/bin/env python3
"""Four-arm anchor evidence runbook (Phase 27, EVL-01..05).
... stdlib-only at import time; ``sif`` imports are deferred ...
"""
from __future__ import annotations

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

# Running as ``python scripts/four_arm_eval.py``: scripts/ is sys.path[0].
try:
    import harrier_eval
except ImportError:  # Imported as ``scripts.four_arm_eval`` or spec-loaded.
    from scripts import harrier_eval

if TYPE_CHECKING:
    from sif.core.models import SearchOptions, SearchResult
```
(`scripts/__init__.py` does not exist — this sibling-import fallback is required, exactly as `chunk_sweep.py:46-49`.)

**Constants + artifact path + limitation text** — `scripts/harrier_eval.py:38-48, 93` and `scripts/chunk_sweep.py:55-65, 74, 77-88`:
```python
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCRATCH_ROOT = PROJECT_ROOT / ".planning" / "tmp" / "phase-27"
ARTIFACT_PATH = (
    PROJECT_ROOT
    / ".planning"
    / "phases"
    / "27-evidence-gate-verdict"
    / "bench"
    / "anchor-verdict.json"
)
MIN_HELDOUT_FOR_EPSILON_WIN = 101

def build_limitation(corpus_label: str, heldout_n: int) -> str:
    if heldout_n >= MIN_HELDOUT_FOR_EPSILON_WIN:
        return (f"The {corpus_label} corpus has {heldout_n} held-out queries, at or above "
                f"the {MIN_HELDOUT_FOR_EPSILON_WIN} needed for a 0.01 mean-delta win.")
    return (f"The {corpus_label} corpus has {heldout_n} held-out queries, below the "
            f"{MIN_HELDOUT_FOR_EPSILON_WIN} needed for a 0.01 mean-delta win, so only "
            "keep-default or insufficient-evidence is reachable until a larger sample is supplied.")
```
Phase 27 constants to add alongside: `EVAL_K = 10`, `BOOTSTRAP_RESAMPLES = 10_000`, `SEED = 0`, `SUPPRESS_BELOW = 10` (mirror `personal_bench.py:85, 64`).

**Arm construction (`search_fn` injection)** — verified pattern, `src/sif/search/hybrid.py:241-288` ctor + `:334-394` routing; `src/sif/cli/commands/eval.py:678-702` literal pipeline:
```python
from sif.core.models import SearchOptions
from sif.search.anchor import derive_rule_anchors
from sif.search.hybrid import SearchPipeline

opts = SearchOptions(limit=10, include_content=False, include_highlights=False)

# committed track: prefix routes exercise the shipped paths
pipeline = SearchPipeline(conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM)
lex_fn     = lambda q: pipeline.search(f"lex:{q}", opts)
anchor_fn  = lambda q: pipeline.search(f"anchor:{q}", opts)
hybrid_fn  = lambda q: pipeline.search(q, opts)
hybrid_anchor_fn = lambda q: pipeline.search(
    q, SearchOptions(limit=10, include_content=False, include_highlights=False,
                     anchor_terms=derive_rule_anchors(q)))
vec_fn     = lambda q: pipeline.search(f"vec:{q}", opts)  # diagnostic; anchors inert

# personal track: literal mode, no prefix reinterpretation
pipeline = SearchPipeline(conn, embedder=embedder, embedding_dim=embedding_dim,
                          default_search_type="bm25", parse_prefix=False)
```
Do **not** change `SearchOptions` (D-07); `anchor_terms` is the single injection point.

**Per-query evaluation + metrics** — `src/sif/search/benchmark.py:547-577` (`evaluate_per_query`) and `:627-709` (`report`):
```python
evaluations = evaluator.evaluate_per_query(anchor_fn, k=10)
# ndcg_at_10 and hit_at_10 per record; Recall@10 must reuse the grade>0 denominator
total_relevant = sum(1 for g in item.grades.values() if g > 0)   # benchmark.py:609/672
recall = recall_at_k(record.grades, total_relevant, 10)          # benchmark.py:53-61
report = evaluator.report(hybrid_fn, clock=time.perf_counter)    # p50/p95 + legacy recall@10
```
Latency is a local observation only — assert finite/≥0 in tests (research Pitfall 11).

**Gate (three-condition winner) — never reimplement** — `src/sif/search/personal_bench.py:1868-1901, 1904-1966`:
```python
from sif.search.personal_bench import noise_gate, strictly_above_noise_floor

gate = noise_gate(
    [e.ndcg_at_10 for e in lex_evals],       # baseline, same order
    [e.ndcg_at_10 for e in anchor_evals],    # candidate, paired one-to-one
)
# gate.winner == n>=10 and CI excludes 0 and round(mean_delta,6)>=0.01
#                and strictly_above_noise_floor(mean_delta, 1/n)
artifact_gate = gate.to_dict()               # GateResult.to_dict fixed key order (:401-415)
```

**Tuning rank + tie rule** — `src/sif/search/benchmark.py:381-411` (`rank_sweep`) / `:414-427` (`warrants_default_change`):
```python
# strict tie: round(best - value, 6) < EPSILON ; exactly 0.01 is signal
def rank_arms(means: Mapping[str, float], baseline: str, epsilon: float = EPSILON) -> list[str]:
    ordered = sorted(means, key=lambda name: (-means[name], list(means).index(name)))
    ...
```

**Same-source artifact build** — `scripts/chunk_sweep.py:888-949` (`build_sweep_artifact`) + `scripts/harrier_eval.py:926-986` (`build_artifact`):
```python
def build_artifact(*, decision, rows, ...) -> dict[str, Any]:
    """Build the committed aggregate envelope in its documented key order."""
    return {
        "schema_version": 1,
        "decision": decision.decision,
        "rule": decision.to_dict(),
        "tracks": {...committed + personal...},
        "arms": [...per-arm mean nDCG / Recall / Hit / latency...],
        "queries": {"fixture_path": ..., "fixture_sha256": ..., "split": ..., "n": ..., "heldout_read": ...},
        "rows": rows,                       # same list that fills the CSV
        "reproducibility": {...},           # seed, rng_used, rerun_identical
        "min_heldout_for_epsilon_win": MIN_HELDOUT_FOR_EPSILON_WIN,
        "limitation": build_limitation(...),
        "notes": list(notes),
    }
```

**Atomic write + overwrite guard** — `scripts/harrier_eval.py:521-531` (`write_json`) and `:1001-1039` / `chunk_sweep.py:951-980` (`write_committed_artifact`):
```python
def write_json(path: Path, payload: Mapping[str, Any]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f"{target.name}.tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(target)
    return target

def write_committed_artifact(artifact, *, force=False) -> Path:
    # guard keyed on (decision, committed fixture sha256, personal corpus fingerprint, personal status)
    # refuse a different identity without --force (Phase 24 WR-04 / research Pitfall 10)
```

**Scratch-path guard + adequacy preflight** — `scripts/harrier_eval.py:1042-1060` and `:693-742`:
```python
def assert_within_scratch(path: Path, scratch_root: Path) -> Path:
    target, root = Path(path).resolve(), Path(scratch_root).resolve()
    if root in {Path("/"), Path.home()}:
        raise ValueError(f"refusing to use {root} as a scratch root")
    if target != root and not target.is_relative_to(root):
        raise ValueError(f"refusing path outside the scratch root: {target}")
    return target

def preflight_adequacy(db_path: Path, *, required_languages=...):
    from sif.search.personal_bench import HeldoutFloorError, ensure_heldout  # deferred
    ...
```
Phase 27 D-03 adequacy is the lighter variant: on the tuning split rerun `lex` vs `anchor` and assert `mean_delta > 0 and helped > hurt` (~+0.127246), recording Phase 25's +0.130203 as mechanism reference — **not** an equality assertion (research Pitfall 1).

**CLI / exit codes** — `scripts/chunk_sweep.py:983-1009, 1058-1095`:
```python
def finalize_sweep(...) -> tuple[int, dict[str, Any]]:
    artifact = build_sweep_artifact(...)
    write_committed_artifact(artifact, force=force, path=artifact_path)
    code = 3 if artifact["decision"] == DECISION_INSUFFICIENT else 0
    return code, artifact

def main(argv=None) -> int:  # 0 success, 1 failure, 2 refusal, 3 insufficient
```
Diagnostic arms (`hybrid+anchor` secondary pair, `vec:`+anchor gap) must be structurally excluded from `noise_gate` calls that feed `decision` — keep them in a separate `diagnostics` block.

---

### `tests/unit/scripts/test_four_arm_eval.py` (test, batch)

**Analogs:** `tests/unit/scripts/test_chunk_sweep.py` (spec-loading) and `tests/unit/scripts/test_harrier_eval.py` (import style, artifact tests).

**Module loading** — `tests/unit/scripts/test_chunk_sweep.py:26-44` (required because the script imports `harrier_eval`):
```python
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "scripts"

def _load_module(name: str) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

harrier_eval = _load_module("harrier_eval")
four_arm_eval = _load_module("four_arm_eval")
```

**Test module header / docstring discipline** — `tests/unit/scripts/test_chunk_sweep.py:1-8`, `test_harrier_eval.py:1-8`: "Pure-function tests ... Nothing here loads a model or runs the `sif` CLI". Use `tmp_path` for artifact writes; never write the real `ARTIFACT_PATH`.

**Deterministic substrate usage** — `tests/unit/search/test_bench_snapshot.py:115-123`:
```python
def _measure_heldout(conn, ...):
    fixture = load_fixture_queries(FIXTURE_PATH)
    evaluator = SearchEvaluator(_split_fixture(fixture, "heldout"), fixture_path=FIXTURE_PATH)
    pipeline = SearchPipeline(conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM)
    return evaluator.report(lambda query: pipeline.search(query, options))
```
Build the DB once per module/session from `tests.support.bench.build_bench_db(corpus, ConceptEmbedder())`. Note `build_bench_db` calls `pytest.skip` when sqlite-vec is missing (`tests/support/bench.py:123-125`) — fine inside pytest, but the runbook itself must `import sqlite_vec` first and exit cleanly (research Pitfall 12).

**Float comparison** — `tests/unit/search/test_bench_snapshot.py:252`: `pytest.approx(..., abs=1e-9)`; never `==` for snapshot values (research Pitfall 4).

**Assertion targets (from Measured Baseline in 27-RESEARCH.md):** tuning `anchor` 0.877246 / `lex` 0.750000, delta +0.127246 helped 6/hurt 0; held-out hybrid `0.8120158986791898` (abs diff 0.0 vs `heldout_defaults.json`); held-out gate N=20, mean +0.04169955, floor 0.05, `winner is False`, sufficient True.

---

### `bench/anchor-verdict.json` (artifact, transform)

**Analogs:** `.planning/phases/25-contract-freeze-feasibility-spike/bench/spike-verdict.json` (top-level key order, `rows[]`, `reproducibility`, `queries`) and `.planning/milestones/v1.2-phases/23-harrier-gated-evaluation/bench/harrier-verdict.json` (envelope: `version`, `decision`, `rule`, `arms`, `corpus`, `gates`, `min_heldout_for_epsilon_win`, `notes`).

Copy the Phase 25 envelope skeleton (observed key order):
```json
{
  "arms": { "<arm>": { "definition": "...", "limit": 10, "mean_ndcg_at_10": 0.0, "mean_recall_at_10": 0.0, "mean_hit_at_10": 0.0, "p50_ms": 0.0, "p95_ms": 0.0 } },
  "decision": "keep-default",
  "delta": { "helped": 0, "hurt": 0, "mean": 0.0, "noise_floor_1_over_n": 0.05, "unchanged": 0 },
  "environment": { "platform": "...", "python": "...", "pytest": "..." },
  "evidence": { "delta_csv": "...", "verdict_json": "..." },
  "metric": "paired nDCG@10; Hit@10 and Recall@10 are diagnostic columns",
  "notes": [ "..." ],
  "phase": "27",
  "queries": { "fixture_path": "tests/fixtures/bench/queries.json", "fixture_sha256": "90a3b065...", "heldout_read": true, "n": 20, "split": "heldout" },
  "reproducibility": { "seed": 0, "rng_used": false, "rerun_identical": true, "document_count": 150 },
  "rows": [ { "query": "...", "category": "...", "split": "...", "lex_ndcg_at_10": 0.0, "...": 0.0, "delta": 0.0, "helped": false, "hurt": false, "unchanged": true } ],
  "rule": "three-condition winner; see decision block",
  "version": 1
}
```
Generated by `write_json` (sorted keys, trailing newline). The JSON is authoritative; the CSV and `27-VERDICT.md` derive from the same `rows`. Never copy query text/absolute paths from the personal track (research Pitfall 9; `harrier_eval.build_artifact` precedent).

---

### `bench/four-arm-delta.csv` (artifact, transform)

**Analog:** `.planning/phases/25-.../bench/spike-delta.csv:1-8`:
```csv
query,category,split,lex_ndcg_at_10,anchor_ndcg_at_10,delta,helped,hurt,unchanged,lex_hit_at_10,anchor_hit_at_10,lex_recall_at_10,anchor_recall_at_10,anchors
kelpri protocol,keyword,tuning,1.000000,1.000000,0.000000,false,false,true,1.000000,1.000000,1.000000,1.000000,specification|standard
```
Phase 27 extends to four arms + diagnostic (e.g. `lex_*`, `anchor_*`, `hybrid_*`, `hybrid_anchor_*`, `vec_anchor_*`), fixed column order, `%f`-style 6-decimal floats, list values joined with `|`. Built from the same `rows` list as the JSON (D-14), written with `csv.DictWriter`.

---

### `27-VERDICT.md` (report, transform)

**Analogs:** `docs/benchmarking.md` §"Embedder Substitution Evidence" (259-318) and §"Chunk-Size/Overlap Sweep" (332-347) — the exact table/section style to mirror: decision sentence in bold, corpus+adequacy paragraph, gate table with N / baseline→current / mean delta / 95% CI / 1/N floor / winner, helped/hurt/unchanged sentence, "Why the default stays" paragraph naming each failed rule, artifact path + limitation sentence.

Section skeleton: Decision → Two-track scope → Four arms table (tuning + held-out) → Gate (main pair) → Diagnostic arms / gain gap → Per-leg × per-language (committed: `category`; per-language `insufficient`) → Latency → Costs (`generator_calls=0`, `cache_hits=0`, `backend="rules"`) → Default-byte-identical proof → Paper-numbers-not-transferable + LFM licence → Artifact paths.

---

### `docs/benchmarking.md` (modified, documentation)

**Analog:** itself. Insert a new section after §"Title-Breadcrumb Experiment" (ends line 363) and before §"Commands and Reproduction" (line 365); optionally add a row to §"Evidence Table" (400-421) and the reproduction command list (369-392).

- Heading level: `## ` for the new section (matches existing per-experiment sections).
- Table style: the N / mean Δ / 95% CI / helped-hurt-unchanged / sufficient / winner table at lines 353-357.
- Licence wording must reuse `docs/search-algorithms.md:348-354` verbatim in substance:
  > The LFM3 GGUF is not bundled in the wheel or sdist and is never downloaded automatically; users fetch it themselves. `LFM Open License v1.0` Section 5 requires a separate commercial license for a Legal Entity with annual revenue of at least USD 10 million, and redistribution carries the obligation to include the license and NOTICE.
- Hand-maintained: `make docs-generate` must stay zero-diff; `pytest tests/test_docs.py` must pass.

---

### `.planning/PROJECT.md` (modified, Key Decisions row)

**Analog:** `.planning/PROJECT.md:170-223` table `| Decision | Rationale | Outcome |`. Copy the shape of the Phase 23/26 rows (212-215, 220):
```markdown
| Phase 27 verdict：四臂（lex/anchor/hybrid/hybrid+anchor）+ vec:+anchor 诊断在 committed fixture 上可复现；主配对 anchor vs lex 在 held-out N=20 得 +0.0417（1/N=0.05，winner=false），personal 轨 N≥101 为门禁主轨；`keep-default`（或 insufficient-evidence），默认值与 v1.2.5 逐字节一致 | 0.01 tie rule + 10,000 bootstrap CI 排除 0 + 严格 1/N；committed 轨结构性不可能胜出，`min_heldout_for_epsilon_win=101` | Phase 27 Complete（default unchanged） |
```
Keep Chinese prose consistent with neighbouring rows; one row only.

## Shared Patterns

### Verdict decision object (`VerdictDecision`-style)
**Source:** `src/sif/search/embedder_verdict.py:45-93` and `src/sif/search/tuning_verdict.py:63-94`
**Apply to:** the runbook's `decide_anchor_default` (kept in `scripts/`, per research Open Question 4).
```python
@dataclass(frozen=True)
class VerdictDecision:
    decision: str          # "adopt" | "keep-default" (optionally "insufficient-evidence")
    ...
    reasons: tuple[str, ...]
    min_heldout_for_epsilon_win: int = MIN_HELDOUT_FOR_EPSILON_WIN

    def to_dict(self) -> dict[str, Any]:
        """Serialize with a fixed key order."""
        return {"decision": self.decision, ..., "reasons": list(self.reasons),
                "min_heldout_for_epsilon_win": self.min_heldout_for_epsilon_win}
```
Every rejection names each false rule (CI includes zero / below 0.01 / not strictly above 1/N), so the artifact is auditable.

### Gate arithmetic is never re-derived
**Source:** `src/sif/search/personal_bench.py` (`paired_bootstrap`, `noise_gate`, `strictly_above_noise_floor`, `GateResult.to_dict`)
**Apply to:** every mean that feeds a decision or a displayed gate number. Use `math.fsum` for display aggregates (`personal_bench.py:598-606`), `noise_gate` for gate means; never `sum()` for a reported mean that is compared to the gate (research Pitfall 4).

### Determinism / substrate
**Source:** `tests/support/bench.py:29, 42-97, 100-183`
**Apply to:** every committed-track run and test. `build_bench_db` + `ConceptEmbedder` + `EMBEDDING_DIM=32`; seeded `random.Random(0)` bootstrap; sorted JSON; fixture SHA-256 asserted before and after (`90a3b0652abe8cfb4d4017d8ea52b5745da5595f8e305d821703570820fefced`).

### Frozen-path / contract proof
**Source:** Phase 25 manifest recorded in `.planning/phases/25-.../bench/spike-verdict.json:204-327` (`expected_hashes`, 11 files) + `26-VERIFICATION.md`
**Apply to:** D-13's contract-level evidence step. Re-verify the 11-file manifest and `pytest tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py -q --no-cov` (13 passed) — **not** a directory pathspec diff (research Pitfall 13).

### Artifact generation discipline
**Source:** `scripts/harrier_eval.py:521-531, 926-986, 1001-1039`; `scripts/chunk_sweep.py:888-980`
**Apply to:** all three artifacts. One `rows` list → JSON (authoritative) → CSV → Markdown; atomic temp-file replace; sorted keys; trailing newline; corpus-scoped overwrite guard with `--force`; exit code 3 for insufficient evidence.

## No Analog Found

None. Every file has a direct in-repo analog. The only partial gap is the "two-track verdict with a conditional personal mode" — no existing runbook has exactly two evidence tracks in one artifact, so model it as an additive `tracks` object inside the Phase 25/23 envelope rather than inventing a new artifact shape.

## Metadata

**Analog search scope:** `scripts/`, `tests/unit/scripts/`, `tests/unit/search/`, `tests/support/`, `src/sif/search/`, `src/sif/cli/commands/`, `docs/`, `.planning/PROJECT.md`, phase/milestone `bench/` dirs.
**Files scanned (read):** 20 (harrier_eval, chunk_sweep, breadcrumb_eval headers, benchmark.py, personal_bench.py, embedder_verdict.py, tuning_verdict.py, hybrid.py, anchor.py, eval.py, tests/support/bench.py, 3 script tests, test_bench_snapshot.py, docs/benchmarking.md, docs/search-algorithms.md, PROJECT.md, spike-verdict.json, spike-delta.csv); all named analog paths verified git-tracked with `git ls-files -- <path>`.
**Pattern extraction date:** 2026-11-30
