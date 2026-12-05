---
phase: 27-evidence-gate-verdict
plan: "01"
subsystem: search-evidence
tags: [benchmark, ndcg, recall, bootstrap, noise-gate, anchor, runbook, artifacts]

requires:
  - phase: 26-anchor-arm-deterministic-cache
    provides: "shipped anchor: route (single-leg OR FTS MATCH), SearchOptions.anchor_terms injection point, SearchPipeline.last_anchor_resolution"
  - phase: 25-contract-freeze-feasibility-spike
    provides: "query-only rule-anchor signal (+0.130203), frozen fixture/baseline discipline"
  - phase: 24-tuning-models-ux-install-docs
    provides: "chunk-sweep artifact/overwrite/exit-code conventions, min_heldout_for_epsilon_win=101"
provides:
  - "scripts/four_arm_eval.py: committed-track evidence runbook (five arms + vec+anchor diagnostic, same-source JSON/CSV/Markdown, overwrite guard, exit-code mapping)"
  - "tests/unit/scripts/test_four_arm_eval.py: 8 Wave 0 tests pinning the measured baseline and artifact contract"
affects: [27-02, 27-03, 27-04, 27-05, 27-06]

actuals:
  tokens: 14639
  tasks: 2
  commits: 2
  plan_head_before: ed28415937a666d207abe729f55f6811fe2a418c
  plan_head_after: 0d42fb4744b4e6a7a2f27c23bcff39ace748300a

tech-stack:
  added: []
  patterns:
    - "SearchOptions.search_fn injection: four arms plus a diagnostic arm from one evaluator, no SearchOptions shape change"
    - "same-source artifact: one rows list feeds authoritative JSON, CSV and the Markdown report"
    - "track-identity overwrite guard (decision, evidence_status, fixture sha256, personal status/reason/fingerprint)"

key-files:
  created:
    - "scripts/four_arm_eval.py"
    - "tests/unit/scripts/test_four_arm_eval.py"
  modified: []

key-decisions:
  - "Artifact path contract: a default run writes anchor-verdict.json and four-arm-delta.csv under <phase dir>/bench/ and 27-VERDICT.md under <phase dir>/, all through artifact_paths(); --out-dir puts all three under the given directory"
  - "Exit-code mapping by exception type: 0 sufficient, 3 insufficient, 2 refusal (RuntimeError guard), 1 run failure (OSError/sqlite3.Error/ValueError)"
  - "Gain gap reports both the fsum mean difference (absolute) and the paired noise_gate mean_delta; they are distinct definitions and neither substitutes for the other"
  - "Latency is recorded as a local observation and excluded from content_digest; the committed track is diagnostic-only (admissible_for_adopt=False)"

patterns-established:
  - "Runbooks write nothing to the real ARTIFACT_PATH during tests; every write targets a tmp_path"
  - "Report/JSON never contain absolute paths: display_path returns repository-relative or <out-dir>/<name>"

requirements-completed: [EVL-01, EVL-02, EVL-03, EVL-04, EVL-05]

coverage:
  - id: D1
    description: "committed-track lex vs anchor reaches three same-source artifacts end to end on the frozen fixture"
    requirement: "EVL-01"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py::test_artifact_and_csv_are_same_source"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py::test_committed_heldout_gate_is_structurally_unadmissible"
        status: pass
    human_judgment: false
  - id: D2
    description: "five arms plus the vec+anchor diagnostic report nDCG@10, Recall@10, Hit@10, gain gap, per-leg, honest zero costs and latency"
    requirement: "EVL-02"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py::test_committed_four_arms_evaluate_on_frozen_fixture"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py::test_recall_at_10_uses_positive_grade_denominator"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py::test_diagnostic_arm_gain_gap"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py::test_per_language_is_insufficient_and_costs_are_zero"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py::test_latency_fields_are_present_and_non_negative"
        status: pass
    human_judgment: false
  - id: D3
    description: "overwrite guard refuses a differing track identity without --force; exit codes map by exception type"
    requirement: "EVL-05"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py::test_overwrite_guard_refuses_different_track"
        status: pass
    human_judgment: false

duration: 13min
completed: 2026-12-01
status: complete
---

# Phase 27 Plan 01: Evidence Gate & Verdict Summary

**Zero-model evidence runbook that drives the frozen bench fixture through five arms, reuses the shipped gate arithmetic, and writes same-source JSON/CSV/Markdown artifacts behind a track-identity overwrite guard.**

## Performance

- **Duration:** 13 min
- **Started:** 2026-12-01T01:02:13Z
- **Completed:** 2026-12-01T01:15:17Z
- **Tasks:** 2
- **Files modified:** 2 (both new)

## Accomplishments

- `scripts/four_arm_eval.py` proves the thin end-to-end committed-track path: fixture → `search_fn` injection → `SearchEvaluator` → `noise_gate` → decision → three same-source artifacts, with `anchor-verdict.json` authoritative and the CSV/report derived from the same `rows`.
- Expanded to all five arms (`lex`, `anchor`, `hybrid`, `hybrid+anchor`, `vec+anchor`) from one hoisted `SearchPipeline` per arm; anchors enter only through `SearchOptions.anchor_terms` (`src/sif`, `SearchOptions` shape, MCP contract and dependencies untouched).
- Reproduced the measured baseline exactly: tuning `lex` 0.75 / `anchor` 0.877246, held-out `lex` 0.75 / `anchor` 0.791700; held-out main-pair gate N=20, mean delta +0.04169955, CI [0.0, +0.12509865], helped 1 / hurt 0 / unchanged 19, floor 0.05, `winner=false`; diagnostic gain gap held-out absolute 0.184272207 / gate 0.18427215.
- Recall@10 uses the `grade > 0` denominator (rival queries count 2, not 3); latency is recorded as a local observation and excluded from `content_digest`; the rules backend records `backend="rules"`, `generator_calls=0`, `cache_hits=0`, `cache_hit_rate=None`.
- Overwrite guard keyed on track identity; the committed track can never silently replace a recorded personal verdict, and the exit-code mapping (0/3/2/1) is pinned by tests.

## Task Commits

Each task was committed atomically:

1. **Task 1: committed-track tracer (lex vs anchor) to same-source artifacts** - `383cf8a6` (feat)
2. **Task 2: five arms, Recall@10, gain gap, per-leg, latency, costs** - `0d42fb47` (feat)

**Plan metadata:** committed separately after this SUMMARY (docs: complete plan).

## Files Created/Modified

- `scripts/four_arm_eval.py` — the Phase 27 evidence runbook (committed track, five arms, same-source writers, overwrite guard, CLI/exit codes).
- `tests/unit/scripts/test_four_arm_eval.py` — the 8 Wave 0 tests pinning the measured baseline and the artifact contract.

## Decisions Made

- Artifact locations resolve only through `artifact_paths()`; a default run keeps the report beside the phase dir and the JSON/CSV under `bench/`.
- The `rule` block reports `adopt_means` clarifying that "adopt" means evidence supports raising the default while v1.3 changes nothing (switch deferred to v1.4 / ANC-F1, ANC-F3).
- `decide_anchor_default` keeps its final signature; only the `personal_track_not_run` branch is implemented here, leaving the adequacy/tuning and personal-sufficiency branches to 27-02/27-03.

## Deviations from Plan

None - plan executed exactly as written.

## TDD Gate Compliance

The plan's tasks carry `tdd="true"`, but the plan frontmatter type is `execute` and `workflow.tdd_mode` is `false`, so the machine RED-evidence gate does not run. The plan's own action order lists the implementation steps before the test step, so each task landed as one atomic `feat` commit with its tests rather than a separate `test(...)` → `feat(...)` pair. Before writing tests the measured baseline was reproduced by a direct read-only probe (all five arm means, both gate deltas, and the five held-out rival rows at Recall@10 = 1.0 with denominator 2), so the assertions are independent pins, not self-fulfilling echoes of the implementation.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 27-02 can build on `run_committed_track` / `build_artifact` to add the adequacy/tuning preflight and the default-proof snapshot check; the artifact schema keys and the action `rule` block are already in place.
- 27-03 can wire the personal track into `main` (currently it returns `EXIT_REFUSED`) and reuse `artifact_identity` / `write_committed_artifact` for the merge.
- The final committed evidence run (real artifacts under `bench/`) is 27-06; this plan writes only to `tmp_path` and leaves the working tree free of generated artifacts.
- Full quality suite green: `ruff check src tests scripts` and `ruff format --check src tests scripts` clean (261 files formatted); targeted regression `tests/unit/scripts tests/unit/search/test_bench_snapshot.py tests/unit/search/test_personal_bench.py` = 347 passed; full suite `pytest --ignore=tests/unit/inference/test_reranker.py -q` = **3389 passed, 1 skipped, 94.18% coverage** (baseline 3381/1/94%).

## Self-Check: PASSED

---
*Phase: 27-evidence-gate-verdict*
*Completed: 2026-12-01*
