---
phase: 27-evidence-gate-verdict
plan: "05"
subsystem: documentation
tags: [evidence-gate, four-arm, anchor, keep-default, docs, quality-gate, contract-freeze]

requires:
  - phase: 27-evidence-gate-verdict
    provides: "Merged two-track evidence in bench/anchor-verdict.json (personal status ran, diagnostics restored)"
  - phase: 26-anchor-arm-deterministic-cache
    provides: "Shipped anchor: route and the v1.2.5 contract-freeze method"
provides:
  - "User docs and project records stating the Phase 27 verdict, with every number traceable to bench/anchor-verdict.json"
  - "The paper-numbers and LFM Open License v1.0 declarations in the evidence section"
  - "A recorded local equivalent of the full gate set, including the ty baseline comparison"
affects: [27-verification, v1.4-anc-f1-f3]

actuals:
  tokens: 5741
  tasks: 2
  commits: 2
  plan_head_before: "691c7fdec17e8014bc9de1ef583606036ad0458c"
  plan_head_after: "57886fbb9650f2707196f50ccf717b587071530c"

tech-stack:
  added: []
  patterns:
    - "Every documented number is read from the authoritative artifact and pinned by an assertion, never copied from memory"

key-files:
  created: []
  modified:
    - docs/benchmarking.md
    - docs/search-algorithms.md
    - docs/changelog.md
    - .planning/PROJECT.md
    - .planning/phases/27-evidence-gate-verdict/27-VALIDATION.md

key-decisions:
  - "The verdict is recorded as keep-default with evidence status sufficient; adopt is only a recommendation and v1.3 changes no default"
  - "The committed fixture track is documented as a reproducible comparison only; the personal track at held-out N=114 is the verdict track"
  - "Paper numbers are declared non-transferable and the LFM Open License v1.0 constraint is recorded in the evidence section"
  - "The ty gate compares against the 14-diagnostic baseline; those 14 predate the phase and no src/ change was made for them"

patterns-established:
  - "The docs evidence section cites the artifact content_sha256 prefix so prose and artifact can be matched mechanically"

requirements-completed: [EVL-01, EVL-02, EVL-03, EVL-04, EVL-05]

coverage:
  - id: D1
    description: "docs/benchmarking.md Anchor Four-Arm Evidence Gate section with decision, evidence status, reasons, four arms, gates, gain gap, per-leg, costs, latency, tuning, default proof, personal track, limitation, declarations, artifacts and reproduction"
    requirement: EVL-01
    verification:
      - kind: unit
        ref: ".venv/bin/python -m pytest tests/test_docs.py -q --no-cov (23 passed)"
        status: pass
      - kind: other
        ref: "python assertion over bench/anchor-verdict.json and docs/benchmarking.md (content_sha256 prefix, Decision line, personal status, verbatim paper-numbers sentence)"
        status: pass
    human_judgment: false
  - id: D2
    description: "docs/search-algorithms.md states the keep-default verdict and points at docs/benchmarking.md"
    requirement: EVL-01
    verification:
      - kind: other
        ref: "python assertion: no future-tense Phase 27 sentence; 'docs/benchmarking.md' present"
        status: pass
    human_judgment: false
  - id: D3
    description: "docs/changelog.md Unreleased/Added entry for the runbook and verdict"
    verification:
      - kind: other
        ref: "grep -c 'Four-arm anchor evidence runbook' docs/changelog.md (1)"
        status: pass
    human_judgment: false
  - id: D4
    description: ".planning/PROJECT.md one Phase 27 verdict Key Decisions row and the Phase 27 Active item checked"
    requirement: EVL-05
    verification:
      - kind: other
        ref: "python assertion: 'Phase 27 verdict' count == 1; '- [x] 四臂评测产出配对 delta' present and the unchecked form absent"
        status: pass
    human_judgment: false
  - id: D5
    description: "27-VALIDATION.md Manual-Only rows record the actual personal-run, rerun and latency results"
    requirement: EVL-01
    verification: []
    human_judgment: true
    rationale: "The personal-run row restates an operator-run track on an operator-approved corpus; only the operator can confirm that provenance, matching the end-of-phase check recorded in 27-04."
  - id: D6
    description: "Local equivalent of the full gate set is green: pytest and coverage, ruff, ty baseline, docs-generate, MCP contracts, anchor injection, scratch cleanliness"
    requirement: EVL-04
    verification:
      - kind: other
        ref: "pytest --ignore=tests/unit/inference/test_reranker.py -q (3411 passed, 1 skipped, 94.16%); ruff check/format src tests scripts; ty baseline gate; make docs-generate; MCP tests (13 passed); test_anchor_injection.py (14 passed)"
        status: pass
    human_judgment: false
  - id: D7
    description: "Zero-change proof: product code, build files, MCP frozen paths and bench fixtures unchanged"
    requirement: EVL-03
    verification:
      - kind: other
        ref: "git diff --exit-code v1.2.5..HEAD -- <9 MCP paths> (0); 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src (0; `51529ce6` is the v1.3.0 release version bump, and every later `src/` change belongs to the owner-approved 1.3.1-1.3.4 releases, none of them a Phase 27 commit); 7e11372e..HEAD -- tests/fixtures/bench (0)"
        status: pass
    human_judgment: false

duration: 7min
completed: 2026-12-01
status: complete
---

# Phase 27 Plan 05: Verdict Documentation and Full Local Gates Summary

**The Phase 27 keep-default verdict, its four-arm and personal-track evidence, the non-transferable paper-numbers and LFM license declarations, and a zero-change gate record now live in the user docs and project records.**

> **Superseded (2026-12-04):** the personal-corpus numbers this file records are the 2026-12-01 measurement. See *Regeneration Note (2026-12-04, evidence regeneration)* at the end of this file and read current values from `bench/anchor-verdict.json`.

## Performance

- **Duration:** 7 min
- **Started:** 2026-12-01T10:43:30Z
- **Completed:** 2026-12-01T10:50:21Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments

- Added `## Anchor Four-Arm Evidence Gate (Phase 27)` to `docs/benchmarking.md` with: the bold `Decision: keep-default - no default changed` line and the artifact's four rejection reasons verbatim; the verdict-track explanation (`min_heldout_for_epsilon_win = 101`); the four-arm plus `vec:+anchor` table (nDCG@10 / Recall@10 / Hit@10, 6 decimals); held-out and tuning gate rows for the main (`anchor` vs `lex`) and secondary (`hybrid+anchor` vs `hybrid`) pairs; the gain gap (tuning 0.142254 absolute / 0.184753 relative, held-out 0.184272 / 0.277397); per-leg (all held-out N=5, insufficient) and per-language (insufficient: fixture has no language field); costs (`generator_calls = 0`, `cache_hits = 0`, no hit rate) and latency as a local observation; tuning adequacy (0.127246 vs Phase 25's 0.130203, different mechanisms) and the four-arm tuning ranking; the default proof against `heldout_defaults.json`; the full personal track (status `ran`, N=114, fingerprint `ac774aa32bb394d2`, all gate tables); the limitation; the verbatim paper-numbers and LFM license declarations; artifact paths and `content_sha256` prefix `a672bc864453`; and a reproduction block.
- Added the Phase 27 row to the Evidence Table and the runbook commands to `## Commands and Reproduction`.
- Reworded `docs/search-algorithms.md` so the rule-anchor paragraph is past tense and the Status section states `keep-default` / `sufficient`, both pointing at `docs/benchmarking.md`.
- Added the `Four-arm anchor evidence runbook` entry to `docs/changelog.md` Unreleased / Added.
- Added exactly one `Phase 27 verdict` Key Decisions row to `.planning/PROJECT.md` and checked the Phase 27 Active item; `git diff 7e11372e -- .planning/PROJECT.md` shows 2 insertions / 1 deletion (the new row plus the checkbox flip).
- Updated the three Manual-Only Verifications rows in `27-VALIDATION.md` and signed off the five locally confirmable Validation Sign-Off items; `nyquist_compliant` and Approval were left untouched.
- Ran the full local gate set. No product code, dependency, contract, fixture or default changed.

## Task Commits

Each task was committed atomically:

1. **Task 1: verdict docs and project records** - `8a448ced` (docs)
2. **Task 2: local gate results in the validation record** - `57886fbb` (docs)

**Plan metadata:** committed after this SUMMARY (docs: complete plan).

## Files Created/Modified

- `docs/benchmarking.md` - new Phase 27 evidence section, Evidence Table row, reproduction commands
- `docs/search-algorithms.md` - past-tense rule-anchor sentence and keep-default Status
- `docs/changelog.md` - Unreleased / Added runbook and verdict entry
- `.planning/PROJECT.md` - one Key Decisions row and the Active checkbox
- `.planning/phases/27-evidence-gate-verdict/27-VALIDATION.md` - Manual-Only results and Sign-Off checkboxes

## Gate Results

| Gate | Command (as run) | Result |
|------|------------------|--------|
| Full suite (local fallback) | `.venv/bin/python -m pytest --ignore=tests/unit/inference/test_reranker.py -q` | `3411 passed, 1 skipped, 27 warnings in 217.99s (0:03:37)`; coverage `TOTAL 12657 739 94%`, `Required test coverage of 90.0% reached. Total coverage: 94.16%`; no failed/error line; exit 0 |
| Ruff lint | `.venv/bin/ruff check src tests scripts` | `All checks passed!`; exit 0 (ruff 0.15.10) |
| Ruff format | `.venv/bin/ruff format --check src tests scripts` | `261 files already formatted`; exit 0 |
| ty baseline | `.venv/bin/ty check src/sif` piped through the plan's baseline comparator | `ty diagnostics: 14 reported, 14 in baseline \| new: [] \| no longer reported: []`; gate exit 0 (ty itself exits 1 on those 14) |
| Docs generation | `make docs-generate && git diff --exit-code docs/cli-reference.md docs/configuration.md` | generator exit 0; diff exit 0 |
| MCP contracts | `.venv/bin/python -m pytest tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py -q --no-cov` | `13 passed in 0.41s`; exit 0 |
| Anchor isolation | `.venv/bin/python -m pytest tests/unit/search/test_anchor_injection.py -q --no-cov` | `14 passed in 0.61s`; exit 0 |
| MCP frozen paths | `git diff --exit-code v1.2.5..HEAD -- <9 paths>` | exit 0 |
| Build files and src (phase boundary) | `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src` | exit 0 — 2026-12-04: `51529ce6` is the v1.3.0 release version bump; the 1.3.1-1.3.4 releases changed `src/` and none of them is a Phase 27 commit, so the range is measured at the phase boundary rather than at `HEAD`. The 2026-12-01 form of this command is recorded at `27-05-PLAN.md:220` |
| Bench fixtures | `git diff --exit-code 7e11372e..HEAD -- tests/fixtures/bench` | exit 0 |
| Scratch cleanliness | `test -z "$(git status --porcelain .planning/tmp)"` | exit 0 |
| Docs tests | `.venv/bin/python -m pytest tests/test_docs.py -q --no-cov` | `23 passed in 0.58s` |
| Quick validation run | `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py tests/unit/search/test_bench_snapshot.py -q --no-cov` | `45 passed in 10.60s` (wall 10.86 s) |

The 14 ty diagnostics are the 2026-12-01 baseline: `src/sif/embedding/embedder.py` (2 `invalid-assignment`, 2 `deprecated`) and `src/sif/search/rerank.py` (10). `src/` has zero diff over the phase boundary `8babd7a1..51529ce6^` (the later owner-approved 1.3.1-1.3.4 releases do change `src/`, and none of them is a Phase 27 commit), so they predate Phase 27; they are already recorded in STATE.md's Deferred Items for a task after this phase, and nothing under `src/` was edited for them. The scoping is audited as T-27-17 in `27-SECURITY.md`.

Two stale statements in the plan were kept as written rather than "fixed": the `--ignore=tests/unit/inference/test_reranker.py` form was run exactly as specified even though the rebuilt `.venv` now carries torch (the ignore form is a local-equivalent gate; 6-cell CI remains the authoritative full gate), and the quick run now reports 45 tests (the instrument file holds 30 of them) rather than the plan's earlier count.

## Decisions Made

- Recorded `keep-default` / `sufficient` exactly as the artifact states, including the four rejection reasons verbatim; the docs never present adopt as a default switch.
- Documented `hybrid+anchor` as ANC-04's diagnostic arm that ranks first on tuning yet is not promotable, with `anchor` first among promotable arms.
- Used the personal track (N=114) for the verdict narrative and the committed track strictly as a reproducible comparison with a 0.05 floor at N=20.
- Left `pdf`/`b0.json` roles explicit: `bench/b0.json` is a BM25-only saved run, never the default baseline.

## Deviations from Plan

None - plan executed as written. The only judgement calls were the two stale plan statements above, which were executed in their specified form and reported here rather than altered.

## Issues Encountered

None. Every verify command reached its expected exit code on the first attempt.

## Threat Flags

None - no new network endpoint, auth path, file-access pattern, or schema change. T-27-17 (defaults and product code) is proven by the three scoped zero-diff checks and `defaults_changed=false`; T-27-18 (documentation spoofing) by the artifact-pinned assertions, the verbatim paper-numbers sentence and the LFM license sentence; T-27-SC (dependency install) was never triggered.

## Known Stubs

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 27 documentation and records are complete for verification: the verdict, evidence, declarations and gate results are in place and mechanically traceable to `bench/anchor-verdict.json`.
- 6-cell CI is not locally executable in this plan and is handed to the orchestrator after push, as with Phase 26.
- The ty debt (14 baseline diagnostics) stays on record for a follow-up task after Phase 27.

## Self-Check: PASSED

- `docs/benchmarking.md` - FOUND (`Anchor Four-Arm Evidence Gate`, `anchor-verdict.json`, `LFM Open License v1.0`)
- `docs/search-algorithms.md` - FOUND (keep-default Status, `docs/benchmarking.md`)
- `docs/changelog.md` - FOUND (`Four-arm anchor evidence runbook`)
- `.planning/PROJECT.md` - FOUND (one `Phase 27 verdict` row, Phase 27 Active item checked)
- `.planning/phases/27-evidence-gate-verdict/27-VALIDATION.md` - FOUND (Manual-Only results, Sign-Off checked)
- Commit `8a448ced` - FOUND (ancestor of HEAD)
- Commit `57886fbb` - FOUND (ancestor of HEAD)

## Regeneration Note (2026-12-04, evidence regeneration)

Every personal-corpus number this file records was measured on 2026-12-01 and is superseded by the 2026-12-04 regeneration, which ran with the post-fix-round-3 instrument. Three things explain the move: the instrument itself changed in code-review fix round 3; the 2026-12-01 scratch DB and saved run no longer existed, so the personal track was re-run in full with --run-stages instead of being replayed (the whole `.planning/tmp/phase-27` scratch directory is gone, so all 5341 documents were re-collected, re-indexed and re-embedded); and the approved corpus content changed since 2026-12-01 (the fingerprint hashes `path + checksum + size` and carries no mtime, so the difference is content, not a touch).

- Held-out: N=105, mean delta -0.003665 (replaces N=114 / 0.0 in Accomplishments and Decisions Made above).
- Tuning: N=93, mean -0.004631 (replaces 83 / -0.007695 above).
- `corpus.fingerprint`: `3a54adb528b4d8bc` (replaces `ac774aa32bb394d2` above).
- Artifact `content_sha256` prefix: `e23c048e6863` (replaces `a672bc864453` above).
- `reproducibility.instrument_sha256` prefix: `8bf3874120` (replaces `261fb0575682` above).

The verdict is unchanged: `keep-default` / `sufficient` / `defaults_changed=false` with the same four rejection reasons, so nothing this plan argued changes. The Phase 27 section of `docs/benchmarking.md` has already been synced to the regenerated numbers, so read numbers from that section and from `bench/anchor-verdict.json` (and `27-VERDICT.md`), never from the older values in the body of this file. The wording of this note follows `27-UAT.md`'s `Evidence regeneration note (2026-12-04)`.

