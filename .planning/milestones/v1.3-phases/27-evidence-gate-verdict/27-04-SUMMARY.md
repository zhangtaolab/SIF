---
phase: 27-evidence-gate-verdict
plan: "04"
subsystem: testing
tags: [personal-track, two-track-verdict, held-out, bootstrap, keep-default, evidence-gate]

requires:
  - phase: 27-evidence-gate-verdict
    provides: "27-03 personal-mode runbook and two-track verdict; 27-06 committed-track evidence"
  - phase: 26-anchor-arm-deterministic-cache
    provides: "shipped anchor: route and SearchOptions.anchor_terms"
provides:
  - "Merged two-track evidence artifact: bench/anchor-verdict.json personal block status=ran (keep-default / evidence sufficient) and regenerated 27-VERDICT.md"
  - "A real personal-corpus held-out measurement at N=114 on the operator-approved corpus"
affects: [27-05-docs-and-verdict-report]

actuals:
  tokens: 24022
  tasks: 2
  commits: 1
  plan_head_before: "a7907670c67da2b5f1c3f115a6a534d51f1184ad"
  plan_head_after: "14ea86be326532ea6ae2535359f3431068074a00"

tech-stack:
  added: []
  patterns:
    - "Option A real run: dry-run stage table confirmed by the operator, then a detached --run-stages run that exits 0"
    - "Operator inputs (corpus root, interpreter, decision) live only in gitignored .planning/tmp/phase-27/"

key-files:
  created: []
  modified:
    - .planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json
    - .planning/phases/27-evidence-gate-verdict/27-VERDICT.md

key-decisions:
  - "Operator chose option A with the approved corpus; the personal track ran end to end and exited 0"
  - "Personal verdict keep-default with evidence sufficient: held-out N=114 clears the 101 floor, but the main pair is 0.0 held-out and -0.007695 tuning, so adopt is unreachably false"
  - "No default, product, dependency or fixture change; defaults_changed stays false"

patterns-established:
  - "A real personal track runs to a keep-default / sufficient verdict under the same nine-condition rule as the committed track"

requirements-completed: [EVL-01, EVL-03, EVL-04, EVL-05]

coverage:
  - id: D1
    description: "Personal-corpus track ran end to end and merged into the authoritative artifact"
    requirement: EVL-01
    verification:
      - kind: integration
        ref: "scripts/four_arm_eval.py --track personal --run-stages --corpus <approved root> (exit 0)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Two-track verdict is self-consistent and defaults are unchanged"
    requirement: EVL-05
    verification:
      - kind: automated_ui
        ref: "python assertions over bench/anchor-verdict.json (decision, evidence_status, defaults_changed, min_heldout, personal status, rule consistency)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Recorded personal evidence is protected from a committed rerun without --force"
    requirement: EVL-05
    verification:
      - kind: integration
        ref: "scripts/four_arm_eval.py --track committed (exit 2, artifact byte-identical)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Artifacts contain no absolute home/corpus paths, scratch is clean, and no product, dependency or fixture changed"
    requirement: EVL-04
    verification:
      - kind: other
        ref: "regex scan for /Users/ and /home/ over three artifacts; git status --porcelain .planning/tmp; git status --porcelain -- src pyproject.toml uv.lock tests/fixtures"
        status: pass
    human_judgment: false
  - id: D5
    description: "Operator confirms the personal block matches the corpus and interpreter they approved"
    verification: []
    human_judgment: true
    rationale: "Only the operator knows which corpus and interpreter they approved; grep cannot verify the artifact's corpus is the one they named. Harvested at end of phase under human_verify_mode=end-of-phase."

duration: 43min
completed: 2026-12-01
status: complete
---

# Phase 27 Plan 04: Personal-Corpus Track and Two-Track Verdict Summary

**Real personal-corpus verdict merged: keep-default / evidence sufficient at held-out N=114 (corpus fingerprint ac774aa32bb394d2), anchor vs lex 0.0 held-out and -0.007695 tuning, with no default, product or dependency change.**

> **Superseded (2026-12-04):** the personal-corpus numbers in this file are the 2026-12-01 measurement. See *Regeneration Note (2026-12-04, evidence regeneration)* at the end of this file and read current values from `bench/anchor-verdict.json`.

## Performance

- **Duration:** 43 min
- **Started:** 2026-12-01T02:43:16Z
- **Completed:** 2026-12-01T03:26:37Z
- **Tasks:** 2 (Task 1 hard human checkpoint; Task 2 auto)
- **Files modified:** 2 tracked (the CSV stayed byte-identical)

## Accomplishments

- Re-ran the two read-only preflight commands. `venv_torch` and `venv_sentence_transformers` now read true (the operator had the locked deps installed outside the plan run; the first preflight read them false), `instrument_matches` and `disk_headroom_ok` are true, and `model_cache_entries` was empty before the run. The committed artifact's `instrument_sha256` still equals the current `scripts/four_arm_eval.py` (`9bab90deee27…`).
- Verified the operator-supplied interpreter (`import sif, torch, sentence_transformers` succeeds; `sif.__file__` resolves to this repo's `src/sif`), then confirmed the `--dry-run` stage table matches the operator-approved table (collection add, index update, index embed --chunk-strategy auto, eval --personal --all --min-heldout 101 --json; only paths differ).
- Ran the personal track end to end (detached; stdout/stderr to a log, exit code to a file). It exited 0 in about 35 minutes: 5341 documents indexed and embedded with the shipped default embedder `modelscope` / `Qwen/Qwen3-Embedding-0.6B` / 1024 dims (downloaded on first use), then replayed and merged.
- Merged a real personal block: `status=ran`, `corpus.label=ScholarCopilot-Dev`, `documents=5341`, `fingerprint=ac774aa32bb394d2`, `retrieval=hybrid`, `top_k=10`, `queries={tuning:83, heldout:114}`, `saved_run_sha256=f1575c81…`, `query_set_fingerprint=305815cd13f4d0cd`.
- Final verdict: `decision=keep-default`, `evidence_status=sufficient`, `defaults_changed=false`, `min_heldout_for_epsilon_win=101`. Main pair anchor vs lex: tuning n=83 mean -0.007695, CI [-0.018646, 0.0], floor 0.012048, helped/hurt/unchanged 0/3/80; held-out n=114 mean 0.0, CI [0.0, 0.0], floor 0.008772, 0/0/114; overall n=197 mean -0.003241858. Rejection reasons: `personal_tuning_screen_failed`, `heldout_ci_includes_zero`, `heldout_mean_delta_below_epsilon`, `heldout_not_strictly_above_noise_floor`.
- Secondary diagnostic pair hybrid+anchor vs hybrid: held-out n=114 mean 0.0; tuning n=83 mean -0.006669. Per-leg held-out both 0.0 (title n=55, body n=59); per-language en n=114 0.0; the only insufficient group is `leg=body/language=en/length=medium`.
- Costs recorded honestly: the rules anchor backend reports `generator_calls=0`, `cache_hits=0`, `cache_hit_rate=None`; the LLM diagnostic arm is `not_run` (no local GGUF) with `enters_decision=false`. Personal p50/p95 latency is attached (e.g. lex p50 2.63 ms, hybrid p50 50.60 ms) and excluded from the content digest.
- Overwrite guard verified: an unforced `--track committed` rerun exited 2 and left `anchor-verdict.json` byte-identical. Artifact content digest is now `d028698d4a202f0a8610ae0ba9eb2142e4880595c89c75d012a6f6e8517a6249`.
- Quality gate green with zero code change: `ruff check src tests scripts` passed, `ruff format --check` reports 261 files formatted, and the local full suite (`.venv/bin/python -m pytest --ignore=tests/unit/inference/test_reranker.py -q`) reports 3410 passed, 1 skipped at 94.16% coverage.

## Task Commits

Each task was handled atomically:

1. **Task 1: hard human checkpoint (preflight + operator decision)** - no commit (preflight and decision are gitignored scratch)
2. **Task 2: personal-track run and two-track merge** - `14ea86be` (feat: artifact JSON + report; CSV byte-identical)

**Plan metadata:** committed separately after this SUMMARY (docs: complete plan).

## Files Created/Modified

- `.planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json` - authoritative artifact; personal block now `ran`, verdict recomputed (generated)
- `.planning/phases/27-evidence-gate-verdict/27-VERDICT.md` - regenerated report with the Personal corpus track section (generated)
- `.planning/phases/27-evidence-gate-verdict/bench/four-arm-delta.csv` - unchanged; the committed-fixture rows are the same 57 lines (staged for completeness, no diff)
- Scratch only, never committed: `.planning/tmp/phase-27/personal-preflight.json`, `.planning/tmp/phase-27/personal-decision.json`, `.planning/tmp/phase-27/personal.db*`, and the run log/exit files

## Decisions Made

- Applied the operator's option A: the approved corpus root and the operator-chosen interpreter (`/Users/forrest/GitHub/SIF/.venv/bin/python`) were used. Both absolute paths live only in gitignored scratch; the committed artifacts carry only the corpus label `ScholarCopilot-Dev` and the fingerprint.
- Ran the personal stage table only after the operator had approved it; my `--dry-run` matched the approved table in stage count, flags, collection name and env, differing only in paths.
- Committed the generated artifacts without hand-editing any number and without changing the instrument. The verdict is recorded as produced.

## Deviations from Plan

None - the plan executed as written. The operator answered option A with the corpus root and interpreter, so the Task 1 checkpoint resumed into Task 2's option-A branch, and the Task 2 verify block passed as specified.

## Issues Encountered

**Merge path drops the committed `diagnostics.vec_anchor_gain_gap` block (pre-existing instrument defect, not fixed here).**

- The 27-06 committed artifact carried a top-level `diagnostics.vec_anchor_gain_gap` with measured tuning/held-out gain gaps for the `vec:`+anchor vs `hybrid+anchor` diagnostic arm (EVL-02 / SC1).
- The merged artifact's top-level `diagnostics` is now `{}`, so the report's "Diagnostic arm and gain gap" gain-gap rows render `None`. The secondary pair (`hybrid+anchor` vs `hybrid`) is still reported; only the `vec:`+anchor gain gap was lost.
- Root cause: `merge_personal` calls `build_artifact(committed=committed_block)` where `committed_block` is `tracks.committed_fixture`, which does not contain a `diagnostics` key, so `build_artifact` pops an empty mapping into the top-level `diagnostics`. The committed-fixture block (arms, rows, main/secondary pairs, per-leg, latency, default proof) is byte-identical to HEAD; only `diagnostics`, the new personal block, and the verdict changed.
- Not auto-fixed: the orchestrator's dispatch states the instrument is final and this plan's files are the three artifacts only; editing `scripts/four_arm_eval.py` would change its SHA-256, invalidate the recorded `instrument_sha256` and force a full committed + personal re-run. This is a defect for a follow-up code plan (fix `merge_personal`/`build_artifact` to carry the existing top-level `diagnostics`, add a regression test, then re-run committed and re-merge). It is a gap for the phase verifier to weigh against EVL-02/SC1.

## Threat Flags

None - no network endpoint, auth path, file-access pattern, or schema change was introduced beyond the operator-approved embedder use. T-27-14 (provenance) is upheld by the unchanged `instrument_sha256` and the two-track rule; T-27-15 (disclosure) was honored at the checkpoint (remote-capable embedder disclosed) and personal paths stay in gitignored scratch; T-27-16 (tampering) is proven by the unforced committed rerun exiting 2; T-27-SC (dependency install) was never triggered by the plan (the operator installed the interpreter deps outside it).

## User Setup Required

None beyond what the operator already provided at the checkpoint (approved corpus, interpreter, decision).

## Next Phase Readiness

- The authoritative artifact now carries a real `personal_corpus` block (`ran`) and a self-consistent `keep-default` / `sufficient` verdict with `defaults_changed=false`; 27-05 can write the `docs/benchmarking.md` evidence + limitation and the verdict narrative.
- Open gap for the verifier: the `vec:`+anchor gain gap is absent from the merged artifact because of the merge-path defect above. Fixing it belongs to a code plan that also re-runs the committed track (new instrument hash) and re-merges the existing personal saved run.
- The operator's end-of-phase human check remains: confirm the personal block (`status=ran`, label `ScholarCopilot-Dev`) matches the corpus and interpreter they approved.

## Self-Check: PASSED

- `.planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json` - FOUND (personal status `ran`)
- `.planning/phases/27-evidence-gate-verdict/bench/four-arm-delta.csv` - FOUND (57 lines, unchanged)
- `.planning/phases/27-evidence-gate-verdict/27-VERDICT.md` - FOUND (GENERATED header, Personal track section)
- Commit `14ea86be` - FOUND (ancestor of HEAD)

## Regeneration Note (2026-12-01)

The open issue recorded above ("Merge path drops the committed `diagnostics.vec_anchor_gain_gap` block") is fixed (WINDOWS entry 16, quick task 261201-gag): `merge_personal` now carries the existing committed artifact's top-level `diagnostics` through unchanged, pinned by `test_personal_merge_carries_the_committed_diagnostics_unchanged`. The evidence was regenerated on 2026-12-01 with the repaired instrument: the three artifacts were backed up under the gitignored scratch root, the committed track was re-run with `--force`, and this plan's saved personal run was re-merged from the scratch DB by replay only, so nothing was re-indexed or re-embedded.

- `reproducibility.instrument_sha256`: `588d73cf2979ee94cfe4922150f90d55e750060804fe94e018fb3c6882e24c8e` (replaces `9bab90deee27…` in Accomplishments above).
- Merged `content_sha256`: `a672bc864453c02f1964fa41bc6f9944092241451089f118387cd20915d927b7`, replacing `d028698d…` in Accomplishments above. The personal block equals the one this summary records in every field except its own `latency` observations; that block-level copy is hardware-timed and does enter the content digest (only the top-level `latency` key is excluded), so the merged digest is not stable across replays.
- `diagnostics.vec_anchor_gain_gap` is back in the merged artifact, identical to the 27-06 block, and the two gain-gap rows of `27-VERDICT.md` carry numbers again.

## Regeneration Note (2026-12-01, review fixes)

Quick task 261201-sf4 fixed code-review findings CR-01, CR-02, WR-01, WR-03 and WR-09 in the instrument and regenerated the evidence on 2026-12-01 after the three artifacts were backed up under the gitignored scratch root, the committed track was re-run with `--force`, and this plan's saved personal run was re-merged from the scratch DB by replay only, twice, so nothing was re-indexed or re-embedded.

- `reproducibility.instrument_sha256`: `01553d1a42b4de84ddd9d3bb9f7f7dc98776f0c4d8d1df680d9a4e3785f0e582` (replaces `588d73cf2979…` in the note above).
- Merged `content_sha256`: `bf03bc917df6e9310cceb8e4b763a1f47df2d045f81a6ec0963163a709f2c477`, replacing `a672bc86…` in the note above, with the personal block equal to the recorded one in every field except its own `latency` observations and the verdict unchanged (`keep-default`, evidence `sufficient`, `defaults_changed` false, the same four reasons); and the statement that the block-level `latency` no longer enters the content digest (WR-01), so two consecutive re-merges share one `content_sha256` and the note above no longer holds where it says the merged digest is not stable across replays.

## Regeneration Note (2026-12-01, review fixes round 2)

Quick task 261201-x11 fixed code-review findings WR-02 and IN-03 in the instrument and its docs and regenerated the evidence on 2026-12-01 after the three artifacts were backed up under the gitignored scratch root, the committed track was re-run with `--force`, and this plan's saved personal run was re-merged from the scratch DB by replay only, twice, so nothing was re-indexed or re-embedded.

- `reproducibility.instrument_sha256` `261fb0575682cc7bb3cc8d63e0dd616e0265608397d9a336059faf3b56e0da22` (replaces `01553d1a42b4…` in the note above); merged `content_sha256` `bbb3f31b6328f2c795f87ed0f3dae8ad3c34c50d940551a021b3dac09bdb2b54`, replacing `bf03bc91…` in the note above, with the personal block equal to the recorded one in every field except its own `latency` observations and the verdict unchanged (`keep-default`, evidence `sufficient`, `defaults_changed` false, the same four reasons).

## Regeneration Note (2026-12-04, evidence regeneration)

The Phase 27 evidence was regenerated on 2026-12-04 with the post-fix-round-3 instrument, and the personal-corpus numbers this file records moved. This was not a replay, and two things explain the move: the 2026-12-01 scratch DB and saved run no longer existed, so the personal track was re-run in full with --run-stages (the whole `.planning/tmp/phase-27` scratch directory, personal DB and saved run, is gone, so all 5341 documents were re-collected, re-indexed and re-embedded), and the approved corpus content changed since 2026-12-01 as well (the fingerprint hashes `path + checksum + size` and carries no mtime, so the difference is content, not a touch). The committed fixture track reproduced its earlier digest exactly.

- `reproducibility.instrument_sha256`: `8bf3874120…` (replaces `261fb0575682…` in the note above) — code-review fix round 3 changed the instrument, so this regeneration cannot share a digest with the 2026-12-01 one.
- Personal block, still `status: ran`: `corpus.label` `ScholarCopilot-Dev`, 5341 documents, `corpus.fingerprint` `3a54adb528b4d8bc` (replaces `ac774aa32bb394d2` in Accomplishments above), `retrieval` hybrid, `top_k` 10.
- Main pair `anchor` vs `lex`, held-out: n=105, mean delta -0.003665, 95% CI [-0.010334, 0.0], noise floor 0.009524, helped/hurt/unchanged 0/2/103 — replaces n=114, mean 0.0, CI [0.0, 0.0], floor 0.008772, 0/0/114 in Accomplishments above.
- Main pair tuning: n=93, mean delta -0.004631, 0/1/92 — replaces n=83, mean -0.007695, 0/3/80 in Accomplishments above.
- Main pair overall: n=198, mean delta -0.00411851 — replaces n=197, mean -0.003241858 in Accomplishments above.
- `saved_run_sha256`: `02421baf…` (replaces `f1575c81…` in Accomplishments above); `query_set_fingerprint`: `0d60764e75777542` (replaces `305815cd13f4d0cd` in Accomplishments above).
- Merged `content_sha256`: `e23c048e6863…` (replaces `a672bc864453…` in the note above). The committed fixture track is unchanged (`f613c5f2b514…`, CSV byte-identical).

The verdict did not move: the artifact still reports `decision: keep-default`, `evidence_status: sufficient` and `defaults_changed: false`, with the same four rejection reasons (`personal_tuning_screen_failed`, `heldout_ci_includes_zero`, `heldout_mean_delta_below_epsilon`, `heldout_strictly_above_noise_floor`), and held-out N=105 still clears the `min_heldout_for_epsilon_win` floor of 101. Only the measured values moved, so the nature of what this plan delivered is unchanged. Read current values from `bench/anchor-verdict.json` and `27-VERDICT.md`; the wording of this note follows `27-UAT.md`'s `Evidence regeneration note (2026-12-04)`.

