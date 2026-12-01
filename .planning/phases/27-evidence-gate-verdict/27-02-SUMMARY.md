---
phase: 27-evidence-gate-verdict
plan: "02"
subsystem: search-evidence
tags: [benchmark, tuning-adequacy, tie-rule, preflight, snapshot, literal-mode, reproducibility]

requires:
  - phase: 27-evidence-gate-verdict
    provides: "27-01 committed-track runbook, five arms, decide_anchor_default, content_digest, artifact writers"
  - phase: 26-anchor-arm-deterministic-cache
    provides: "shipped anchor: route (single-leg OR FTS MATCH), SearchOptions.anchor_terms injection point"
  - phase: 25-contract-freeze-feasibility-spike
    provides: "query-only signal (+0.130203, RRF probe mechanism), frozen fixture/baseline discipline"
provides:
  - "scripts/four_arm_eval.py: tuning adequacy preflight, strict tuning ranking/screen, enforced stage order, default-arm snapshot proof, literal-mode arms, --preflight-only"
  - "tests/unit/scripts/test_four_arm_eval.py: 10 new gate/proof tests pinning every threshold and the rerun digest"
affects: [27-03, 27-04, 27-05, 27-06]

actuals:
  tokens: 9638
  tasks: 2
  commits: 4
  plan_head_before: b69e861d8d8b716bdedd9c37d6b9331fea21dbe2
  plan_head_after: 2e003616158749397da98657634436cb5820c27b

tech-stack:
  added: []
  patterns:
    - "TDD RED/GREEN pairs on this plan: failing gate/proof tests committed before each implementation"
    - "Stage-order guard: tuning adequacy is evaluated before any four-arm budget is spent"
    - "Literal-mode arms: parse_prefix=False with default_search_type per arm, anchors via SearchOptions.anchor_terms"

key-files:
  created: []
  modified:
    - "scripts/four_arm_eval.py"
    - "tests/unit/scripts/test_four_arm_eval.py"

key-decisions:
  - "Tuning adequacy is directional only: mean delta > 0 and helped > hurt, tuning split only; +0.127246 (shipped OR MATCH) and +0.130203 (Phase 25 RRF probes) are recorded as different mechanisms, never asserted equal"
  - "tuning_screen and rank_arms use the strict six-place rule: round(best - value, 6) < 0.01 is a tie, 0.01 is not; tuning only screens, held-out decides"
  - "A failed adequacy returns the insufficient exit code with an empty four-arm block; no four-arm evaluation runs"
  - "Committed ranking reports both candidate_rank_among_all_arms (2) and candidate_rank_among_promotable (1), implementing A-27-3"
  - "Default proof compares the hybrid arm with tests/fixtures/bench/heldout_defaults.json, never with the BM25-only bench/b0.json"
  - "Literal-mode arms exist for the personal track: lex/anchor use bm25, hybrid/hybrid+anchor use hybrid, vec+anchor uses vector, all parse_prefix=False"

patterns-established:
  - "Preflight writes no artifacts: tuning-only JSON to stdout, human summary to stderr, exit 0/3"
  - "Artifact floats are rounded to nine places; display means use math.fsum and agree with the gate means within 1e-9"

requirements-completed: [EVL-03, EVL-04, EVL-05]

coverage:
  - id: D1
    description: "Tuning adequacy runs first and only on tuning; preflight writes no artifact; committed track can never adopt"
    requirement: "EVL-03"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_tuning_adequacy_matches_the_phase_26_signal"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_tuning_preflight_never_evaluates_heldout"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_committed_track_can_never_adopt"
        status: pass
    human_judgment: false
  - id: D2
    description: "Tuning ranking and screen use the strict epsilon tie boundary; committed ranking records candidate and tie group"
    requirement: "EVL-05"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_tuning_rank_tie_rule_is_strict_at_epsilon"
        status: pass
    human_judgment: false
  - id: D3
    description: "Gate boundary table at N=9/10/20/100/101 is reproducible and min_heldout_for_epsilon_win is 101"
    requirement: "EVL-03"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_gate_boundaries_at_n_100_and_n_101"
        status: pass
    human_judgment: false
  - id: D4
    description: "Default hybrid arm reproduces the held-out snapshot and a changed snapshot fails the run"
    requirement: "EVL-05"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_default_hybrid_arm_reproduces_snapshot"
        status: pass
    human_judgment: false
  - id: D5
    description: "Literal-mode anchor arm equals the shipped anchor: route on all 56 queries; literal text is not routed"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_anchor_route_equals_literal_anchor_terms"
        status: pass
    human_judgment: false
  - id: D6
    description: "Constants mirror shipped values, display means agree with the gate, and reruns share one content digest"
    requirement: "EVL-04"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_constants_match_shipped_product_values"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_display_means_use_fsum_and_agree_with_the_gate"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_committed_rerun_has_identical_content_digest"
        status: pass
    human_judgment: false
  - id: D7
    description: "Verdict report renders Tuning adequacy, Tuning ranking and Default proof sections with the threshold-boundary limitation"
    verification:
      - kind: other
        ref: ".venv/bin/python scripts/four_arm_eval.py --track committed --out-dir <tmp>"
        status: pass
    human_judgment: false

duration: 9min
completed: 2026-12-01
status: complete
---

# Phase 27 Plan 02: Evidence Gate & Verdict Summary

**The evidence instrument now enforces stage order and the published gate semantics: tuning adequacy runs first and tuning-only, the four-arm ranking uses the strict six-place epsilon boundary, the committed track structurally cannot adopt, and the default hybrid arm is proven byte-identical to the held-out snapshot with a rerun-stable content digest.**

## Performance

- **Duration:** 9 min
- **Started:** 2026-12-01T01:22:58Z
- **Completed:** 2026-12-01T01:32:29Z
- **Tasks:** 2 (both TDD RED/GREEN)
- **Files modified:** 2

## Accomplishments

- Added `tuning_adequacy` (tuning split only, evaluator built once from `split_fixture(..., "tuning")`), `tuning_screen`, `rank_arms`, `tuning_ranking_block`, and `--preflight-only`. The adequacy run reproduces the shipped-route signal exactly: N=36, mean delta `0.1272458611111111`, helped 6 / hurt 0 / unchanged 30, floor `0.027777…`, passed, `heldout_read=false`; the Phase 25 `0.130203` is recorded as a different mechanism, not an equality claim.
- Enforced the D-03 stage order inside `run_committed_track`: fixture hash → database build → adequacy → four arms. A failed adequacy returns an empty four-arm block (`tuning_ranking/default_proof/main_pair/secondary_pair/per_leg` null, `arms`/`costs` empty, `rows` empty, `four_arm_run="skipped_tuning_adequacy_failed"`) and exit code 3 without spending any four-arm budget.
- Implemented the D-10 ranking contract: means sorted descending with declared-order tie-break, tie group by `round(best - value, 6) < EPSILON`. Committed tuning ranking is `hybrid+anchor`, `anchor`, `hybrid`, `lex`; tie group `["hybrid+anchor"]`; candidate `anchor` is rank 2 among all arms and rank 1 among promotable arms; the lex→anchor tuning screen passes.
- Extended `decide_anchor_default` with all nine condition keys and the failed-adequacy reason. The decision never reads the committed held-out winner, so even a mutated committed gate (winner true, n=200, floor 0.005) yields `keep-default` / `insufficient` with `personal_track_not_run`.
- Added `default_proof`: the hybrid arm's held-out report is compared with `tests/fixtures/bench/heldout_defaults.json` at `abs=1e-9`; nDCG@10 `0.8120158986791898`, Hit@10 `0.85`, abs diff `0.0`. A mismatch raises `ValueError` and the run exits 1 rather than silently continuing; the note states `bench/b0.json` is a BM25-only saved run, not the default baseline.
- Added `build_literal_arms`: three `parse_prefix=False` pipelines (bm25/hybrid/vector) with anchors injected only via `SearchOptions.anchor_terms`. On all 56 fixture queries the prefix `anchor:` arm and the literal `anchor` arm return identical document-id lists.
- Report now renders Tuning adequacy, Tuning ranking and Default proof sections plus the threshold-boundary limitation (`min_heldout_for_epsilon_win = 101`).

## Task Commits

Each task landed as a TDD RED→GREEN pair:

1. **Task 1 RED: failing gate-semantics tests** - `7b6eb73e` (test)
2. **Task 1 GREEN: adequacy, ranking, stage order, preflight** - `e1d00d2c` (feat)
3. **Task 2 RED: failing default/literal/precision tests** - `3a21fd2f` (test)
4. **Task 2 GREEN: default proof, literal arms, report sections** - `2e003616` (feat)

**Plan metadata:** committed separately after this SUMMARY (docs: complete plan).

## Files Created/Modified

- `scripts/four_arm_eval.py` — reason/condition constants, `adequacy_passed`, `tuning_adequacy`, `tuning_screen`, `rank_arms`, `tuning_ranking_block`, `default_proof`, `build_literal_arms`, stage-order branch, `--preflight-only`, report sections.
- `tests/unit/scripts/test_four_arm_eval.py` — 10 new tests covering adequacy, ranking/tie, boundaries, never-adopt, preflight, snapshot proof, literal equivalence, constants, precision and rerun digest.

## Decisions Made

- Tuning adequacy is a direction check, not a reproduction assertion: the shipped OR-MATCH route (`+0.127246`) and the Phase 25 probe/RRF spike (`+0.130203`) are recorded side by side with their mechanisms.
- The stage-order guard returns the full empty key shape on adequacy failure so downstream consumers never branch on missing keys.
- `default_proof` takes an injectable `snapshot` keyword so a test can prove a changed snapshot fails without ever writing the committed file.
- Literal-mode arms build one pipeline per route and reuse `derive_rule_anchors`, matching the prefix route's `_resolve_anchor` fallback.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Plan assertion does not hold on shipped behavior] Literal-mode non-empty check used an unindexed prefix token**
- **Found during:** Task 2 GREEN (literal-mode test)
- **Issue:** The plan requires the literal BM25 pipeline to return a non-empty list for `vec: kelpri protocol`. The shipped BM25 `_build_fts_query` sanitizes `vec:` to the token `vec` and joins tokens with AND; `vec` does not occur in the frozen corpus, so the query is correctly empty. Making it non-empty would require changing `src/sif` behavior, which this plan must not do.
- **Fix:** Kept the security assertion truthful without a product change: the prefix pipeline still raises `RuntimeError` for `vec: kelpri protocol`, the literal pipeline returns `[]` without raising (proving no vector routing), and a colon-bearing text whose tokens are indexed (`kelpri: protocol`) returns rows, proving literal colon handling reaches BM25.
- **Files modified:** `tests/unit/scripts/test_four_arm_eval.py`
- **Verification:** `test_anchor_route_equals_literal_anchor_terms` passes; full suite green.
- **Committed in:** `2e003616` (Task 2 GREEN)

---

**Total deviations:** 1 auto-fixed (1 plan-assertion correction, no product behavior change)
**Impact on plan:** The literal-mode equivalence property is still proven; only the plan's non-empty example text was unreachable on shipped AND semantics.

## TDD Gate Compliance

- RED/GREEN commits exist for both tasks: `7b6eb73e`→`e1d00d2c` and `3a21fd2f`→`2e003616`.
- RED evidence was validated with `gsd_run check tdd-red-evidence` (`RED_EVIDENCE_OK` for `test_tuning_rank_tie_rule_is_strict_at_epsilon` and `test_default_hybrid_arm_reproduces_snapshot`).
- Task 1 RED had 4 failing / 1 passing: `test_gate_boundaries_at_n_100_and_n_101` already passed because it pins the shipped `noise_gate` arithmetic and the existing `min_heldout_for_epsilon_win` field; it is a regression pin, not a new-behavior test. Task 2 RED had 2 failing / 3 passing for the same reason (constants, fsum means and rerun digest pinned already-shipped behavior).
- Plan frontmatter `type: execute` and `workflow.tdd_mode: false` mean no orchestrator machine gate; the task-level cycle was still followed.

## Issues Encountered

None beyond the documented deviation.

## User Setup Required

None - no external service configuration required.

## Verification

- `pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov -k "tie_rule or adequacy or boundaries or never_adopt or preflight"` → 5 passed.
- Task 1 injectable one-liner (tuning_screen boundary + rank_arms order/tie) → exit 0.
- `pytest tests/unit/scripts/test_four_arm_eval.py tests/unit/search/test_bench_snapshot.py -q --no-cov` → **33 passed**.
- `scripts/four_arm_eval.py --track committed --out-dir <tmp>` → exit **3**, JSON contains `tuning_adequacy`, `tuning_ranking`, `default_proof`; report contains the three new sections.
- `ruff check src tests scripts` → All checks passed; `ruff format --check src tests scripts` → 261 files already formatted.
- Full suite: `.venv/bin/python -m pytest --ignore=tests/unit/inference/test_reranker.py -q` → **3399 passed, 1 skipped in 201.93s; coverage 94.18%**.
- Scope check: `git status --porcelain -- src pyproject.toml uv.lock tests/fixtures .planning/phases/25-contract-freeze-feasibility-spike` is empty (no product, fixture, snapshot or dependency change).

## Next Phase Readiness

- 27-03 can consume `build_literal_arms`, `tuning_screen`, `tuning_ranking_block`, the nine condition keys and the empty-block contract to wire the personal track.
- 27-04 can reuse `default_proof` and the report sections for the docs/limitation work.
- The committed track remains diagnostic-only; final evidence artifacts under `bench/` are produced by 27-06.

## Self-Check: PASSED

---
*Phase: 27-evidence-gate-verdict*
*Completed: 2026-12-01*
