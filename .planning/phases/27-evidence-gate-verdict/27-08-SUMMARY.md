---
phase: 27-evidence-gate-verdict
plan: "08"
subsystem: documentation
tags: [evidence-gate, supersession-note, dated-record, personal-track, zero-change-proof]

# Dependency graph
requires:
  - phase: 27-evidence-gate-verdict
    provides: "the 27-04 and 27-05 records, which still narrated the 2026-12-01 personal numbers as current, plus the 27-07 phase-boundary restatements inside 27-05"
  - phase: 27-evidence-gate-verdict
    provides: "bench/anchor-verdict.json as regenerated on 2026-12-04 — the single authority (D-14)"
provides:
  - "A dated 2026-12-04 supersession pointer at the top of 27-04-SUMMARY.md and 27-05-SUMMARY.md"
  - "A 2026-12-04 regeneration note at the end of each file whose numbers are read from the artifact, not retyped"
  - "The 2026-12-01 measurement preserved verbatim as the record of that run"
affects: [27-VERIFICATION, milestone-close]

# Actuals (#2632) — same scale as the plan estimate (chars/4 over the realized diff)
actuals:
  tokens: 1237
  tasks: 2
  commits: 2
  plan_head_before: "76a8bd1f349ebd305b8026d259ef9f620109468a"
  plan_head_after: "98ab8e8b75a7058bee8d206379c81c6792180eda"

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "A dated record is superseded by appending, never by substitution: the old numbers stay verbatim and every new value names the old one it replaces"
    - "A record note's numbers are read from the authority by the gate at run time, so a mistyped value fails the gate instead of shipping"

key-files:
  created: []
  modified:
    - .planning/phases/27-evidence-gate-verdict/27-04-SUMMARY.md
    - .planning/phases/27-evidence-gate-verdict/27-05-SUMMARY.md

key-decisions:
  - "Both edits are insertions only (17 + 15 added lines, 0 deleted), so the 2026-12-01 measurement stays readable as the record of that run"
  - "The two literals `re-run in full` and `2026-12-01 scratch DB` are written unbackticked and unparaphrased, because the plan gates assert them verbatim"
  - "The gate payloads were extracted from PLAN.md into /tmp/gsd-27-08-task1.py and /tmp/gsd-27-08-task2.py and run from files, avoiding the 27-07 shell-substitution hazard; both were red before the edits and green after"
  - "The numbers in both notes were read from bench/anchor-verdict.json at run time by the gate, never typed from memory: N=105, -0.003665, 3a54adb528b4d8bc, e23c048e6863, 8bf3874120"

patterns-established:
  - "Red-before-green proof for a doc gate: run the extracted payload on the unfixed tree first and record that it exits 1 at the expected assertion, then fix and re-run"

requirements-completed: [EVL-01, EVL-03]

coverage:
  - id: D1
    description: "27-04-SUMMARY.md carries a 2026-12-04 top-of-file pointer and a dated regeneration note whose personal numbers equal bench/anchor-verdict.json"
    requirement: EVL-01
    verification:
      - kind: other
        ref: ".venv/bin/python /tmp/gsd-27-08-task1.py (payload extracted verbatim from 27-08-PLAN.md) — exit 0, prints 27-04 supersession note matches the artifact"
        status: pass
      - kind: other
        ref: "grep -c '^## Regeneration Note (2026-12-04, evidence regeneration)$' 27-04-SUMMARY.md -> 1"
        status: pass
    human_judgment: false
  - id: D2
    description: "27-05-SUMMARY.md carries the same dated pointer and note, with the 27-07 phase-boundary restatements still intact"
    requirement: EVL-01
    verification:
      - kind: other
        ref: ".venv/bin/python /tmp/gsd-27-08-task2.py — exit 0, prints 27-05 supersession note matches the artifact"
        status: pass
      - kind: other
        ref: "grep -c '^## Regeneration Note (2026-12-04, evidence regeneration)$' 27-05-SUMMARY.md -> 1"
        status: pass
    human_judgment: false
  - id: D3
    description: "Zero-change scope held: bench/, 27-VERDICT.md, 27-VERIFICATION.md, src, scripts, tests, pyproject.toml and uv.lock are all clean"
    requirement: EVL-03
    verification:
      - kind: other
        ref: "git status --porcelain on bench + 27-VERDICT.md + 27-VERIFICATION.md -> empty; git diff --stat HEAD -- src scripts tests pyproject.toml uv.lock -> empty; git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock -> exit 0"
        status: pass
      - kind: unit
        ref: ".venv/bin/python -m pytest tests/test_docs.py -q --no-cov (23 passed)"
        status: pass
    human_judgment: false

duration: 3min
completed: 2026-12-04
status: complete
---

# Phase 27 Plan 08: Dated Supersession Notes for the 27-04 and 27-05 Records Summary

**Two dated 2026-12-04 supersession notes plus top-of-file pointers make 27-04-SUMMARY.md and 27-05-SUMMARY.md defer to bench/anchor-verdict.json (held-out N=105 / -0.003665 / `3a54adb528b4d8bc`) while every 2026-12-01 number stays verbatim as the record of that run; the verdict is unchanged and no artifact, code or dependency moved.**

## Performance

- **Duration:** 3 min
- **Started:** 2026-12-04T14:18:51Z
- **Completed:** 2026-12-04T14:21:38Z
- **Tasks:** 2
- **Files modified:** 2 (both insertions only)

## Accomplishments

- Added `> **Superseded (2026-12-04):** …` to the top of both files, directly under the bold lead paragraph, pointing at the end-of-file note and at `bench/anchor-verdict.json` as the place to read current values.
- Added `## Regeneration Note (2026-12-04, evidence regeneration)` at the end of both files, in the same English voice as the three earlier 2026-12-01 notes, listing each current value against the 2026-12-01 value it replaces.
- Recorded all three reasons the numbers moved, in both notes: code-review fix round 3 changed the instrument; the 2026-12-01 scratch DB and saved run no longer existed, so the personal track was re-run in full with `--run-stages` rather than replayed; and the approved corpus content changed (the fingerprint hashes `path + checksum + size` with no mtime, so it is not a touch).
- Recorded that the verdict did not move: `keep-default` / `sufficient` / `defaults_changed=false`, the same four rejection reasons, and held-out N=105 still clearing the `min_heldout_for_epsilon_win` floor of 101 — only the measured values changed.
- Proved the gates are not vacuous: both `<automated>` payloads exited 1 at `AssertionError: dated supersession note missing` on the unfixed tree before the edits, and exit 0 after them.

## Task Commits

Each task was committed atomically:

1. **Task 1: add the 2026-12-04 supersession note to 27-04-SUMMARY.md** - `3abdd6f7` (docs)
2. **Task 2: add the 2026-12-04 supersession note to 27-05-SUMMARY.md** - `98ab8e8b` (docs)

**Plan metadata:** committed separately after this SUMMARY (docs: complete plan).

## Files Created/Modified

- `.planning/phases/27-evidence-gate-verdict/27-04-SUMMARY.md` - top-of-file supersession pointer plus `## Regeneration Note (2026-12-04, evidence regeneration)`; 17 insertions, 0 deletions
- `.planning/phases/27-evidence-gate-verdict/27-05-SUMMARY.md` - the same two additions; 15 insertions, 0 deletions

## The Two Notes As Written

### 27-04-SUMMARY.md

Top-of-file pointer (inserted under the bold lead paragraph, before `## Performance`):

> **Superseded (2026-12-04):** the personal-corpus numbers in this file are the 2026-12-01 measurement. See *Regeneration Note (2026-12-04, evidence regeneration)* at the end of this file and read current values from `bench/anchor-verdict.json`.

End-of-file note (appended after `## Regeneration Note (2026-12-01, review fixes round 2)`):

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

### 27-05-SUMMARY.md

Top-of-file pointer (inserted under the bold lead paragraph, before `## Performance`):

> **Superseded (2026-12-04):** the personal-corpus numbers this file records are the 2026-12-01 measurement. See *Regeneration Note (2026-12-04, evidence regeneration)* at the end of this file and read current values from `bench/anchor-verdict.json`.

End-of-file note (appended after `## Self-Check: PASSED`):

## Regeneration Note (2026-12-04, evidence regeneration)

Every personal-corpus number this file records was measured on 2026-12-01 and is superseded by the 2026-12-04 regeneration, which ran with the post-fix-round-3 instrument. Three things explain the move: the instrument itself changed in code-review fix round 3; the 2026-12-01 scratch DB and saved run no longer existed, so the personal track was re-run in full with --run-stages instead of being replayed (the whole `.planning/tmp/phase-27` scratch directory is gone, so all 5341 documents were re-collected, re-indexed and re-embedded); and the approved corpus content changed since 2026-12-01 (the fingerprint hashes `path + checksum + size` and carries no mtime, so the difference is content, not a touch).

- Held-out: N=105, mean delta -0.003665 (replaces N=114 / 0.0 in Accomplishments and Decisions Made above).
- Tuning: N=93, mean -0.004631 (replaces 83 / -0.007695 above).
- `corpus.fingerprint`: `3a54adb528b4d8bc` (replaces `ac774aa32bb394d2` above).
- Artifact `content_sha256` prefix: `e23c048e6863` (replaces `a672bc864453` above).
- `reproducibility.instrument_sha256` prefix: `8bf3874120` (replaces `261fb0575682` above).

The verdict is unchanged: `keep-default` / `sufficient` / `defaults_changed=false` with the same four rejection reasons, so nothing this plan argued changes. The Phase 27 section of `docs/benchmarking.md` has already been synced to the regenerated numbers, so read numbers from that section and from `bench/anchor-verdict.json` (and `27-VERDICT.md`), never from the older values in the body of this file. The wording of this note follows `27-UAT.md`'s `Evidence regeneration note (2026-12-04)`.

## Verification Results

The plan's seven checks, run from the repo root after both task commits:

| # | Check | Observed | Result |
|---|-------|----------|--------|
| 1 | `.venv/bin/python -c` reading `bench/anchor-verdict.json` | `105 -0.003665 3a54adb528b4d8bc e23c048e6863 8bf3874120` | pass (exact match) |
| 2 | both SUMMARY `<automated>` payloads | `27-04 supersession note matches the artifact` exit 0; `27-05 supersession note matches the artifact` exit 0 | pass |
| 3 | `git status --porcelain` on `bench`, `27-VERDICT.md`, `27-VERIFICATION.md` | empty, exit 0 | pass |
| 4 | `git diff --stat HEAD -- src scripts tests pyproject.toml uv.lock` | empty, exit 0 | pass |
| 5 | `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock` | exit 0 | pass |
| 6 | anchored heading count `grep -c '^## Regeneration Note (2026-12-04, evidence regeneration)$'` | `27-04: 1`, `27-05: 1` | pass (exactly one each) |
| 7 | manual cross-check against `## Personal corpus track` in `27-VERDICT.md` (non-blocking) | fingerprint `3a54adb528b4d8bc`; held-out N=105 / -0.003665 / CI [-0.010334, 0.000000] / floor 0.009524 / 0/2/103; tuning N=93 / -0.004631 / 0/1/92; 5341 documents, hybrid, top_k 10 | pass — both notes, the report and the artifact agree |

Scoped regression guard (the plan changes no product code, so this stands in for the full suite): `.venv/bin/python -m pytest tests/test_docs.py -q --no-cov` -> `23 passed in 0.59s`, exit 0.

## Red-Before-Green: The Gates Actually Assert

Both `<automated>` payloads carry no backticks and no `$`, so they were safe to run inline; they were still written to `/tmp/gsd-27-08-task1.py` and `/tmp/gsd-27-08-task2.py` and executed from those files, per the 27-07 hazard note:

- **Before the edits (HEAD `76a8bd1f`):** both payloads exited 1 at `AssertionError: dated supersession note missing`. The gates do fail on the unfixed tree and are not vacuously green.
- **After the edits:** both exit 0 with their printed confirmation line.

Because each payload derives its expected values from the artifact itself, a hand-typed wrong fingerprint, N, delta, digest or instrument prefix, a missing note, a missing pointer, a missing reason phrase, or a rewritten 2026-12-01 value each fail rather than ship.

## How the 2026-12-01 Record Was Proven Intact

Four independent checks, because 'preserved verbatim' is the property this plan is really about:

- **Gate assertion group:** both payloads carry `assert 'ac774aa32bb394d2' in t and 'N=114' in t and 'a672bc864453' in t, 'the 2026-12-01 record must stay verbatim'` — all three literals are present in both files after the edits.
- **Zero deletions:** `git diff --numstat 76a8bd1f..HEAD` reports `17 0` for 27-04 and `15 0` for 27-05. Not one line was removed or rewritten; both edits are pure insertions.
- **No deleted files:** `git show --first-parent --diff-filter=D --name-only --pretty=format: 76a8bd1f..HEAD` is empty.
- **27-07's work survives:** the 27-05 payload asserts `'Build files and src (phase boundary)'`, exactly the Gate Results row 27-07 rewrote; that file's second boundary sentence and the `D7` `ref` are also still in place.

Scope exclusions were honoured: `27-UAT.md`, `27-VALIDATION.md`, `27-SECURITY.md`, `docs/benchmarking.md`, `PROJECT.md` and the dated `.planning/quick/2612*` records were not touched, since each already carries its own 2026-12-04 note or was already synced.

## Decisions Made

- Supersede by appending and pointing, never by substituting: both files keep the 2026-12-01 numbers as the record of that run and gain a pointer plus a dated note, so a reader can tell what was measured when.
- Every current value in both notes was read from `bench/anchor-verdict.json` by the gate at run time; nothing was typed from memory or copied from the plan's prose.
- The two asserted literals `re-run in full` and `2026-12-01 scratch DB` were written without backticks and without paraphrase, so the note reads slightly plainer than `27-UAT.md` does (`--run-stages` is backticked there). Exactness the gate requires was preferred over the formatting precedent.
- The 27-05 note points at the Phase 27 section of `docs/benchmarking.md` and at the artifact as the places to read numbers, and says explicitly not to read the older values in that file's body — that file records documentation work, so there is no per-value section to regenerate.

## Deviations from Plan

None - the plan executed as written. Both notes carry every required element: the three reasons, the verdict-unchanged statement, the authority pointers and the wording precedent.

## Issues Encountered

One mechanical miss, fixed in place with no side effect: the first attempt at the 27-04 append anchored on `replaces `bf03bc91…`` while the file says `replacing `bf03bc91…``, so the Edit was refused for a non-matching string. The file's tail was re-read and the exact text matched; the failed call wrote nothing, so there was nothing to revert.

## Threat Flags

None - no new network endpoint, auth path, file-access pattern or schema change. T-27-22 (repudiation) is mitigated by the dated notes plus the artifact-derived assertions; T-27-23 (tampering with the historical record) by the insertions-only diff, the retained-literal assertions and the untouched `bench/` and `27-VERDICT.md`; T-27-SC (dependency install) was never triggered, and `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock` still exits 0.

## Known Stubs

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `27-VERIFICATION.md` gaps item 2 (must-have 13, `partial`) is closed at the record level: every Phase 27 stage record that quotes personal-corpus numbers either carries its own 2026-12-04 note or points at the artifact.
- The verifier can regenerate `27-VERIFICATION.md`; nothing in this plan touched it, `bench/` or `27-VERDICT.md`.
- Not pushed; nothing is staged.

## Self-Check: PASSED

- `.planning/phases/27-evidence-gate-verdict/27-04-SUMMARY.md` - FOUND (2026-12-04 pointer + note, insertion-only diff)
- `.planning/phases/27-evidence-gate-verdict/27-05-SUMMARY.md` - FOUND (2026-12-04 pointer + note, 27-07 restatements intact)
- `.planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json` - FOUND (unmodified; every asserted number read from it)
- Commit `3abdd6f7` - FOUND (ancestor of HEAD)
- Commit `98ab8e8b` - FOUND (ancestor of HEAD)
