---
phase: 27-evidence-gate-verdict
plan: "03"
subsystem: search-evidence
tags: [personal-track, two-track-verdict, literal-mode, per-language-gates, insufficient-evidence, llm-diagnostic-arm]

requires:
  - phase: 27-evidence-gate-verdict
    provides: "27-01 committed runbook, five arms, artifact writers, exit-code mapping"
  - phase: 27-evidence-gate-verdict
    provides: "27-02 tuning adequacy, strict tuning ranking, default proof, literal-mode arms"
  - phase: 26-anchor-arm-deterministic-cache
    provides: "AnchorResolver, SearchOptions.anchor_terms, shipped anchor: route"
  - phase: 25-contract-freeze-feasibility-spike
    provides: "query-only signal and the frozen fixture discipline"
provides:
  - "scripts/four_arm_eval.py: personal stage plan, literal replay, per-leg/per-language gates, optional LLM diagnostic arm, two-track verdict, insufficient path, merge guard, personal CLI"
  - "tests/unit/scripts/test_four_arm_eval.py: 11 new personal-track and verdict tests (29 total in the file)"
affects: [27-04, 27-05, 27-06]

actuals:
  tokens: 18267
  tasks: 2
  commits: 4
  plan_head_before: e71f2f4892d204f65e9b23a3c84cb8e510ddb847
  plan_head_after: 7cdd182a79483c903db14e832347c0050a10c04b

tech-stack:
  added: []
  patterns:
    - "Two-track verdict: committed fixture is a reproducible comparison, personal corpus is the only adopt-eligible track"
    - "Every rejection names its reason; every missing-evidence path writes an insufficient block and exits 3"
    - "Personal blocks are aggregate-only: no query text, document ids or absolute paths"
    - "Merge provenance: the committed artifact's instrument_sha256 must equal the current script"

key-files:
  created: []
  modified:
    - "scripts/four_arm_eval.py"
    - "tests/unit/scripts/test_four_arm_eval.py"

key-decisions:
  - "The personal block stores per_leg/per_language as leg/language to held-out gate maps and keeps tuning gates under the additive per_leg_tuning/per_language_tuning keys, so the verdict口径 is explicit and tuning stays diagnostic"
  - "The optional LLM generator arm is a separate enters_decision=false block; decide_anchor_default never reads it"
  - "Insufficient blocks mirror the ran block's key shape with empty evidence values, so consumers never branch on missing keys"
  - "The merge guard compares the recorded instrument_sha256 with the current script hash before recomputing the verdict"

patterns-established:
  - "RED evidence for new functions uses the pytest JUnit XML reporter, a supported classifier adapter"
  - "Personal latency is recorded per arm with the 27-01 key shape and excluded from the content digest"

requirements-completed: [EVL-01, EVL-02, EVL-03, EVL-04, EVL-05]

coverage:
  - id: D1
    description: "Personal stage plan saves a run with --min-heldout 101 and pins the shipped default environment"
    requirement: "EVL-01"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_personal_stage_commands_save_the_run_with_min_heldout_101"
        status: pass
    human_judgment: false
  - id: D2
    description: "Literal-mode replay grades by document id and refuses a corpus fingerprint mismatch"
    requirement: "EVL-01"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_personal_replay_grades_by_document_id"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_personal_replay_refuses_a_corpus_fingerprint_mismatch"
        status: pass
    human_judgment: false
  - id: D3
    description: "Personal blocks report per-leg, per-language and leg x language gates; sub-10 groups are named, not zeroed"
    requirement: "EVL-03"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_personal_replay_grades_by_document_id"
        status: pass
    human_judgment: false
  - id: D4
    description: "Personal blocks are aggregate-only and the optional LLM diagnostic arm never enters the decision"
    requirement: "EVL-04"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_personal_replay_is_aggregate_only"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_personal_llm_diagnostic_arm_is_labelled_and_isolated"
        status: pass
    human_judgment: false
  - id: D5
    description: "Adopt requires every condition; absent, insufficient or direction-disagreeing evidence stays keep-default"
    requirement: "EVL-05"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_absent_personal_corpus_is_insufficient"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_adopt_requires_every_condition"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_two_track_direction_disagreement_never_adopts"
        status: pass
    human_judgment: false
  - id: D6
    description: "Merge requires the same instrument, protects recorded personal evidence, and the dry run spawns no subprocess"
    requirement: "EVL-05"
    verification:
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_personal_merge_requires_matching_instrument"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_committed_rerun_never_clobbers_personal_block"
        status: pass
      - kind: unit
        ref: "tests/unit/scripts/test_four_arm_eval.py#test_personal_dry_run_invokes_no_subprocess"
        status: pass
    human_judgment: false

duration: 10min
completed: 2026-12-01
status: complete
---

# Phase 27 Plan 03: Evidence Gate & Verdict Summary

**The instrument now has its verdict track: a guarded personal-corpus stage plan, a literal-mode replay that grades by document id and reports per-leg x per-language gates, a nine-condition two-track verdict that never adopts on absent or disagreeing evidence, and a merge guard that refuses a different instrument.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-12-01T01:38:54Z
- **Completed:** 2026-12-01T01:49:37Z
- **Tasks:** 2 (both TDD RED/GREEN)
- **Files modified:** 2 (+1625 / -45)

## Accomplishments

- Added `personal_env` and `build_personal_commands`: the personal stage table is `collection add phase27-N` per root, `index update`, `index embed --chunk-strategy auto` (no `--force`), and `eval --personal --all --min-heldout 101 ... --json` (no `--no-save`). Every command carries `[python, -m, sif.cli.main, -q, --index, db]`, removes the API key / index path / prompt / model pins, pins the factory ranking (`SIF_RRF_K=60`), and never sets `SIF_CACHE_DIR`.
- Added `replay_personal_track`: recomputes the corpus fingerprint (`require_matching_corpus`), resolves targets by document id (`resolve_saved_targets`), grades all five arms through `evaluate_known_items`, and reports the main pair, secondary pair, tuning adequacy/ranking, per-leg, per-language, leg x language and length groups. Every gate uses the held-out split as the verdict口径; tuning gates stay diagnostic. Groups below `SUPPRESS_BELOW` are named in `insufficient_groups` rather than rendered as zero.
- Added the optional LLM generator arm as an isolated diagnostic: `AnchorResolver.resolve` supplies terms through `SearchOptions.anchor_terms` on the literal BM25 pipeline, and the block records `backend`, `generator_calls`, `cache_hits`, `cache_hit_rate` and `fallback_reasons` with `enters_decision: false`. Two `decide_anchor_default` calls with and without the block are identical.
- Rewrote `decide_anchor_default` as the full two-track rule. `adopt` requires the committed tuning adequacy, a ran personal track, held-out N >= 101, a sufficient held-out gate, the tuning screen, a CI excluding zero, mean delta >= 0.01, a strict 1/N floor, and both tracks agreeing in direction. Every unmet condition appends a named reason; `defaults_changed` is always false.
- Added `insufficient_personal_block` and `redact_paths`, and `run_personal_track`: path guards run before any write, the dry run prints the stage plan without spawning a subprocess, a saved-run fingerprint mismatch maps to `corpus_fingerprint_mismatch` without loading an embedder, and every insufficient path writes the block and exits 3.
- Added `merge_personal`: it refuses a missing artifact or a different `instrument_sha256` with a `--track committed` remedy, recomputes the verdict, preserves the committed latency, and writes the three same-source artifacts.
- Extended the CLI and report: `--corpus`, `--corpus-label`, `--require-language`, `--scratch-root`, `--db`, `--saved-run`, `--run-stages`, `--llm-anchor-gguf`, `--insufficient-reason`, `--insufficient-detail`, `--dry-run`, plus a Personal corpus track report section.

## Task Commits

Each task landed as a TDD RED→GREEN pair:

1. **Task 1 RED: failing personal-track tests** - `d4a2a076` (test)
2. **Task 1 GREEN: stage plan + literal replay** - `a1550060` (feat)
3. **Task 2 RED: failing verdict/merge/dry-run tests** - `06f07dbe` (test)
4. **Task 2 GREEN: two-track verdict + merge guard + personal CLI** - `7cdd182a` (feat)

**Plan metadata:** committed separately after this SUMMARY (docs: complete plan).

## Files Created/Modified

- `scripts/four_arm_eval.py` — personal constants and env, stage builder, timed replay, group-gate wiring, LLM diagnostic arm, two-track decision, insufficient block, merge guard, stage runner, personal CLI, report section.
- `tests/unit/scripts/test_four_arm_eval.py` — 11 new tests (5 personal-track, 6 verdict/merge/dry-run) and the bench SavedRun helper; 29 tests total.

## Decisions Made

- `per_leg`/`per_language` store leg/language to held-out gate maps (the verdict口径); tuning gates live under additive `per_leg_tuning` / `per_language_tuning` keys. This satisfies the acceptance shape (`per_leg` contains `title`/`body`) while keeping tuning diagnostic.
- `insufficient_personal_block` mirrors the ran block's keys with empty evidence, so downstream consumers never branch on a missing key.
- The personal latency sub-block is attached after `build_artifact` and rounded, keeping the content digest latency-free.
- The LLM arm uses a literal BM25 `SearchPipeline` built from the same scratch connection; its cost metadata is summed from `AnchorResolution` and its `cache_hit_rate` is `hits / (hits + calls)` or `None`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The replay signature needed the required-languages input**
- **Found during:** Task 2 (report/artifact contract)
- **Issue:** `replay_personal_track` must record `required_languages`, but the plan's signature did not pass it through.
- **Fix:** Added an additive keyword-only `required_languages=()` (and a `roots=()` keyword on `insufficient_personal_block` so its detail is redacted against the corpus roots).
- **Files modified:** `scripts/four_arm_eval.py`
- **Verification:** Task 1/2 tests and the full suite pass.
- **Committed in:** `7cdd182a` (Task 2 GREEN)

**2. [Rule 1 - Process] RED evidence used the pytest JUnit XML reporter**
- **Found during:** Task 1 RED
- **Issue:** the tdd reference's Python adapter reads `unittest` text output, which pytest does not emit; the classifier's JUnit adapter does parse pytest's `--junitxml`.
- **Fix:** captured each RED run with `--junitxml` and submitted the unchanged XML; both records returned `RED_EVIDENCE_OK` (`target_test_failed`). No test or product change.
- **Files modified:** none (evidence under `.gsd/tdd-evidence/27-03/`, gitignored).
- **Verification:** `gsd_run check tdd-red-evidence` accepted both tasks.

---

**Total deviations:** 1 auto-fixed (1 blocking API addition) + 1 process note.
**Impact on plan:** Additive only; no product behavior, default, dependency or fixture change.

## TDD Gate Compliance

- RED/GREEN commits exist for both tasks: `d4a2a076`→`a1550060` and `06f07dbe`→`7cdd182a`.
- RED evidence validated with `gsd_run check tdd-red-evidence` (`RED_EVIDENCE_OK` for `test_personal_replay_grades_by_document_id` and `test_adopt_requires_every_condition`; 5/5 and 6/6 target tests failed before each GREEN).
- Plan frontmatter `type: execute` and `workflow.tdd_mode: false` mean no orchestrator machine gate; the task-level cycle was still followed.

## Issues Encountered

None beyond the documented deviations.

## User Setup Required

None - no external service configuration required. The real personal-corpus run is plan 27-04's blocking-human checkpoint, not this plan.

## Verification

- `pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov -k "personal_replay or stage_commands or llm_diagnostic"` → **5 passed**.
- `pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov -k "absent_personal or disagreement or merge or never_clobber or dry_run or every_condition"` → **6 passed**.
- CLI option assertion (spec-loaded `build_parser()`) → **CLI OPTIONS OK**.
- Wave 0 audit → 12/12 names present.
- `pytest tests/unit/scripts/test_four_arm_eval.py tests/unit/search/test_bench_snapshot.py -q --no-cov` → **44 passed**.
- `ruff check src tests scripts` → All checks passed; `ruff format --check src tests scripts` → 261 files already formatted.
- Full suite: `.venv/bin/python -m pytest --ignore=tests/unit/inference/test_reranker.py -q` → **3410 passed, 1 skipped in 219.78s; coverage 94.18%** (baseline 3399 + 11 new tests).
- Scope: `git status --porcelain -- src pyproject.toml uv.lock tests/fixtures .planning/tmp` is empty; `bench/` and `27-VERDICT.md` do not exist (27-06 produces them).

## Next Phase Readiness

- 27-04 can drive `--track personal --run-stages --corpus ...` (or `--insufficient-reason`) at its blocking-human checkpoint; 27-06 can consume the finalized instrument hash.
- The instrument is finalized with this plan's commit `7cdd182a`; the committed evidence must be regenerated from this hash.
- No default, dependency, fixture or `src/sif` change; `adopt` remains evidence and a recommendation only.

## Self-Check: PASSED

---
*Phase: 27-evidence-gate-verdict*
*Completed: 2026-12-01*
