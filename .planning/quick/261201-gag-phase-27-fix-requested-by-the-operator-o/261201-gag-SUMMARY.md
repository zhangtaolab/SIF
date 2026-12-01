---
phase: quick-261201-gag
plan: "01"
subsystem: "evidence-instrument"
tags: [four-arm-eval, personal-merge, diagnostics, anchor-verdict, windows-ledger, tdd]

requires:
  - phase: "27"
    provides: "the 27-06 committed-track evidence (content_sha256 ef267c09…) and the 27-04 personal block"
provides:
  - "merge_personal carries an existing artifact's top-level diagnostics through unchanged, pinned by a regression test"
  - "regenerated phase 27 evidence: diagnostics.vec_anchor_gain_gap restored, committed block and CSV byte-identical, personal block reproduced by replay"
  - "WINDOWS entry 16 fixed; dated regeneration notes appended to 27-06-SUMMARY.md and 27-04-SUMMARY.md"
affects: ["27-05", "phase-27-verification"]

actuals:
  tokens: 5321
  tasks: 3
  commits: 1
plan_head_before: "d600ef4e50c4b35c5b3853a7a8169e407c07fe62"
plan_head_after: "1c2e22086c2608adb34b29f96086944e3fd716ff"

tech-stack:
  added: []
  patterns: ["TDD RED/GREEN on a one-hunk script fix", "carry diagnostics like committed latency: build_artifact hoists what merge_personal passes"]

key-files:
  created: []
  modified:
    - "scripts/four_arm_eval.py"
    - "tests/unit/scripts/test_four_arm_eval.py"
    - ".planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json"
    - ".planning/phases/27-evidence-gate-verdict/27-VERDICT.md"
    - ".planning/phases/27-evidence-gate-verdict/27-06-SUMMARY.md"
    - ".planning/phases/27-evidence-gate-verdict/27-04-SUMMARY.md"
    - ".planning/WINDOWS.md"

key-decisions:
  - "Record the carry-through explanation as one comment line above the changed committed= argument instead of editing the merge_personal docstring, so the script diff stays a single hunk under -U0."
  - "Keep one atomic commit for the fix, test, regenerated evidence, two notes and ledger; no per-task commits (the instrument hash and artifacts must agree at every commit)."
  - "Re-merge by replay on the existing scratch DB only (no --run-stages, no re-index, no re-embed)."

requirements-completed: [QUICK-261201-GAG]

duration: "about 10 min"
completed: 2026-12-01
status: complete
---

# Quick 261201-gag: Repair the Phase 27 merge and regenerate the evidence

**`merge_personal` now carries the committed top-level `diagnostics` through unchanged (regression-tested RED→GREEN), and the regenerated Phase 27 evidence restores `diagnostics.vec_anchor_gain_gap` with the committed block and CSV byte-identical and the personal block reproduced by replay.**

## Performance

- **Duration:** about 10 min (dispatched 2026-12-01T09:18Z, SUMMARY written 09:28Z; corrected by the orchestrator from the executor's estimate)
- **Completed:** 2026-12-01T09:28:23Z
- **Tasks:** 3
- **Files modified:** 7 committed (the regenerated `bench/four-arm-delta.csv` is byte-identical and drops out of the commit by design)

## Accomplishments

- Fixed the defect: `merge_personal` passed `tracks.committed_fixture` (which never stores `diagnostics`) as `committed`, so `build_artifact` popped an empty mapping into the top-level `diagnostics` and the 27-04 personal merge blanked `diagnostics.vec_anchor_gain_gap`. The one-hunk fix passes `committed={**committed_block, "diagnostics": existing.get("diagnostics", {})}`, mirroring how the merge already forwards the committed `latency`.
- Added `test_personal_merge_carries_the_committed_diagnostics_unchanged` (shown RED before the fix, GREEN after) and a second scenario proving an empty committed block stays empty (the merge never recomputes or fabricates it).
- Regenerated the Phase 27 evidence with the repaired instrument: committed track re-run with `--force`, then the saved personal run re-merged by replay. The committed block and `four-arm-delta.csv` are byte-identical to the recorded evidence; the personal block equals the 27-04 record in every field except its own hardware-timed `latency`; the verdict stays `keep-default` / `sufficient` / `defaults_changed false`.
- Appended dated regeneration notes to `27-06-SUMMARY.md` and `27-04-SUMMARY.md` (append-only) and closed WINDOWS entry 16.

## TDD

- **RED** (before the fix): `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov -k carries_the_committed_diagnostics --junit-xml=.gsd/tdd-evidence/261201-gag/red-task1.xml` → `1 failed, 29 deselected in 1.13s`, failing on `assert merged["diagnostics"] == committed_diagnostics` (merged was `{}`). Classifier: `gsd_run check tdd-red-evidence .gsd/tdd-evidence/261201-gag/red-task1.json --raw` → `RED_EVIDENCE_OK` (reason `target_test_failed`); semantic assessment: the target test executed and failed on the planned diagnostics-equality assertion, not on an import, collection, fixture or syntax fault.
- **GREEN** (after the fix): `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov` → `30 passed in 9.52s` (29 existing tests plus the new regression test).

## Task Commits

One atomic commit (COMMIT OWNERSHIP — the operator requires the fix, test, evidence, notes and ledger to land together):

1. **Task 1 + Task 2 + Task 3** - `1c2e2208` (fix)
   Subject: `fix(27): carry the committed diagnostics through the personal merge and regenerate the evidence`
   7 files changed, 174 insertions(+), 84 deletions(-).

_Tasks 1 and 2 each ended with their changes uncommitted by design; the single commit carries both phases of the TDD cycle (RED test + GREEN fix) with the regenerated artifacts._

## Files Created/Modified

- `scripts/four_arm_eval.py` — `merge_personal` passes the existing artifact's top-level `diagnostics` to `build_artifact`; exactly one hunk (`@@ -852 +852,2 @@ def merge_personal(`).
- `tests/unit/scripts/test_four_arm_eval.py` — `test_personal_merge_carries_the_committed_diagnostics_unchanged`.
- `.planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json` — regenerated: committed block and CSV byte-identical, restored `diagnostics`, re-merged personal block. Committed-only `content_sha256` `ef267c09e6a98b8abf353ff4d323052c4b9badeed7af43f871d20df5c9625bc1`; merged `content_sha256` `a672bc864453c02f1964fa41bc6f9944092241451089f118387cd20915d927b7`.
- `.planning/phases/27-evidence-gate-verdict/bench/four-arm-delta.csv` — regenerated, byte-identical to the pre-fix backup (not in the commit).
- `.planning/phases/27-evidence-gate-verdict/27-VERDICT.md` — regenerated report; both gain-gap rows carry numbers again.
- `.planning/phases/27-evidence-gate-verdict/27-06-SUMMARY.md` — appended `## Regeneration Note (2026-12-01)`.
- `.planning/phases/27-evidence-gate-verdict/27-04-SUMMARY.md` — appended `## Regeneration Note (2026-12-01)`.
- `.planning/WINDOWS.md` — entry 16 `fixed` with `resolved_at` (open 0 / fixed 13 / total 16).

Gitignored scratch (never committed): `.planning/tmp/phase-27/pre-fix-backup/`, `remerge-run.log`, `quality-suite.log`, and `.gsd/tdd-evidence/261201-gag/`.

## Regeneration Record

- New `reproducibility.instrument_sha256`: `588d73cf2979ee94cfe4922150f90d55e750060804fe94e018fb3c6882e24c8e` (equals the current script; differs from `9bab90deee27…`).
- Committed-only run (`--track committed --force`, exit 3): `content_sha256` `ef267c09e6a98b8abf353ff4d323052c4b9badeed7af43f871d20df5c9625bc1`, `diagnostics.vec_anchor_gain_gap` identical to the 27-06 block, personal `not_run`, CSV byte-identical.
- Re-merge by replay (exit 0; saved run `eval-ac774aa32bb3-20261201T031822839996Z.json`): merged `content_sha256` `a672bc864453c02f1964fa41bc6f9944092241451089f118387cd20915d927b7`. The merged artifact equals the recorded one outside the restored `diagnostics`, the volatile blocks and the personal block's own `latency`; headline numbers equal 27-04 (held-out n 114 mean 0.0, 0/0/114; tuning n 83 mean -0.007695, 0/3/80; overall n 197 mean -0.003241858; secondary pair 0.0 held-out / -0.006669 tuning; per-leg title 55 / body 59; en 114; the one insufficient group). Unforced `--track committed` rerun exits 2 with the JSON byte-identical.
- 27-05 can now read `diagnostics.vec_anchor_gain_gap` again.

## Quality Gate (run before the commit)

- `.venv/bin/ruff check src tests scripts` → `All checks passed!`
- `.venv/bin/ruff format --check src tests scripts` → `261 files already formatted`
- `.venv/bin/python -m pytest --ignore=tests/unit/inference/test_reranker.py -q` → `3411 passed, 1 skipped, 27 warnings in 218.87s (0:03:38)`; coverage `TOTAL 12657 739 94%` / `Required test coverage of 90.0% reached. Total coverage: 94.16%`.

## Decisions Made

- Carry-through moved from the docstring to a single comment line above `committed=` (see Deviations), keeping the script diff to one hunk.
- One atomic commit; no per-task commits (COMMIT OWNERSHIP).
- Re-merge replays the saved run on the existing scratch DB; no personal stage, index or embed is re-run.

## Deviations from Plan

**1. [Plan defect, operator-directed resolution] Docstring sentence moved to a comment line**
- **Found during:** Task 1
- **Issue:** Task 1 step 2 asked for two edits to `merge_personal` — a docstring sentence (lines ~818-825) and the changed `committed=` argument (line 852) — while the `T1_DIFF` gate requires the whole script diff to be exactly one hunk under `git diff -U0`. 27 unchanged lines separate them, so both could not hold at once.
- **Fix:** Per the orchestrator's note, the docstring was left untouched; the carry-through sentence ("the existing artifact's top-level `diagnostics` is carried through unchanged; not recomputed") is a single comment line directly above the changed `committed=` argument. The script diff is exactly one hunk (`@@ -852 +852,2 @@`).
- **Files modified:** `scripts/four_arm_eval.py`
- **Verification:** `git diff -U0 HEAD -- scripts/four_arm_eval.py | grep -c '^@@'` = 1; ruff check and format clean; 30 passed.

**2. [Expected, COMMIT OWNERSHIP] No per-task commits; `four-arm-delta.csv` drops out of the commit**
- **Found during:** Task 1 / Task 2
- **Issue:** The executor's default is one commit per task, and the CSV is listed in the commit pathspec.
- **Fix:** The single atomic commit at Task 3 step 6 is the only commit; Tasks 1 and 2 left their changes uncommitted. The regenerated CSV is byte-identical to the pre-fix backup, so it produces no diff and is absent from the commit (still within the allowed path set).
- **Files modified:** none beyond item 1 and the planned artifacts.
- **Verification:** `git show --name-only HEAD` lists exactly the 7 required changed files; the CSV is a byte-identical regeneration, not a change.

**Total deviations:** 2 (1 plan-defect resolution, 1 commit-ownership bookkeeping). **Impact:** none on behaviour or evidence — the fix is one hunk, every acceptance criterion and TDD gate holds, and the commit holds exactly the planned paths.

## TDD Gate Compliance

The RED evidence (`RED_EVIDENCE_OK`) precedes the implementation, and the GREEN run passes 30 tests. The `test(...)`/`fix(...)` commit split described in `references/tdd.md` is intentionally not used: the plan's COMMIT OWNERSHIP mandates a single atomic commit so the instrument hash and the artifacts agree at every commit. The single commit `1c2e2208` carries both the regression test and the fix. This is the expected outcome for this plan, not a violation.

## Issues Encountered

None. Both stop rules did not fire: the committed-only digest stayed `ef267c09…`, and the replay reproduced every recorded personal number (outside its own `latency`).

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness

- 27-05 can read `diagnostics.vec_anchor_gain_gap` from `bench/anchor-verdict.json` again; both `27-VERDICT.md` gain-gap rows carry the 27-06 numbers and the placeholder row is gone.
- The fix and regenerated evidence are on `dev` in `1c2e2208`, unpushed.

## Self-Check: PASSED

- `scripts/four_arm_eval.py` — FOUND (one-hunk fix).
- `tests/unit/scripts/test_four_arm_eval.py` — FOUND (`test_personal_merge_carries_the_committed_diagnostics_unchanged`).
- `bench/anchor-verdict.json` — FOUND (diagnostics restored, committed block byte-identical).
- `bench/four-arm-delta.csv` — FOUND (byte-identical to backup).
- `27-VERDICT.md` — FOUND (gain-gap rows carry numbers).
- `27-06-SUMMARY.md`, `27-04-SUMMARY.md` — FOUND (one dated regeneration note each, append-only).
- `.planning/WINDOWS.md` — FOUND (entry 16 fixed).
- Commit `1c2e2208` — FOUND (ancestor of HEAD).
