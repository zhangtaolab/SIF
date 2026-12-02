---
phase: 27-evidence-gate-verdict
fixed_at: 2026-12-02T01:47:21Z
review_path: /Users/forrest/GitHub/SIF/.planning/phases/27-evidence-gate-verdict/27-REVIEW.md
iteration: 1
findings_in_scope: 9
fixed: 9
skipped: 0
status: all_fixed
---

# Phase 27: Code Review Fix Report

**Fixed at:** 2026-12-02T01:47:21Z
**Source review:** `/Users/forrest/GitHub/SIF/.planning/phases/27-evidence-gate-verdict/27-REVIEW.md`
**Iteration:** 1

**Summary:**
- Findings in scope: 9 (all Warning-tier; `fix_scope: critical_warning`)
- Fixed: 9
- Skipped: 0

**Out of scope:** the six Info-tier findings (IN-01, IN-02, IN-04, IN-05, IN-07, IN-08) were not applied. WR-02 and IN-03 were already fixed before this review and were not re-applied.

## Fixed Issues

### WR-04: `redact_paths` does not redact Windows absolute paths

**Files modified:** `scripts/four_arm_eval.py`, `tests/unit/scripts/test_four_arm_eval.py`
**Commit:** 0808f59d
**Applied fix:** Added a Windows drive-letter/UNC alternative (`(?:[A-Za-z]:[\\/]|\\\\)[^\s"']*`) before the POSIX fallback so `C:\...`, `D:\...` and `\\server\share\...` tokens become `[abs-path]`. Added a regression test covering a mixed drive/UNC detail and the same detail through `insufficient_personal_block`.

### WR-05: The personal stage table cannot resume — `collection add` fails on a reused scratch DB

**Files modified:** `scripts/four_arm_eval.py`, `tests/unit/scripts/test_four_arm_eval.py`
**Commit:** e8c2336c
**Applied fix:** Added `_existing_collection_path`, a read-only SQLite probe of the scratch index's `collections` row. `_run_personal_stages` now skips a `collection_add_<n>` stage when the scratch DB already records the same resolved root (resume works; `index update`/`index embed` continue incrementally), and records `stage_failed` with a "different root / use a fresh --scratch-root" detail when the name is bound to another root. Updated the `build_personal_commands` docstring that previously claimed resume while the duplicate-name refusal made it unreachable. Added probe, skip, and conflict tests.

### WR-06: The overwrite guard's identity omits `saved_run_sha256` and `query_set_fingerprint`

**Files modified:** `scripts/four_arm_eval.py`, `tests/unit/scripts/test_four_arm_eval.py`
**Commit:** 94135075
**Applied fix:** Extended `artifact_identity` with the personal block's `saved_run_sha256` and `query_set_fingerprint`, so a same-fingerprint run with a different saved run or query set is refused without `--force`. Extended the overwrite-guard test with one differing-saved-run and one differing-query-set case.

### WR-07: `--llm-anchor-gguf` is validated only after the full personal stage budget is spent

**Files modified:** `scripts/four_arm_eval.py`, `tests/unit/scripts/test_four_arm_eval.py`
**Commit:** bb39a2e1
**Applied fix:** Factored `_llm_anchor_gguf_error` and call it in `run_personal_track` for `--run-stages`/`--saved-run` before `scratch_root.mkdir` and before any stage runs; `_replay_saved_personal` repeats the check defensively. Added a test that a missing GGUF refuses with exit 2 before any stage or scratch directory is created.

### WR-08: Broad `except ValueError` in the replay launders internal invariant errors as `saved_run_invalid`

**Files modified:** `scripts/four_arm_eval.py`, `tests/unit/scripts/test_four_arm_eval.py`
**Commit:** 9014ddcd
**Applied fix:** Removed `_classify_personal_value_error` and narrowed the translation to exactly `load_saved_run`, `require_matching_corpus`, and `resolve_saved_targets`, each mapped to its own reason (`saved_run_invalid`, `corpus_fingerprint_mismatch`, `saved_target_unresolved`). Any `ValueError` from the replay itself now propagates to `main`'s exit-1 path. Added a test where an internal replay `ValueError` exits 1 via `main` and the recorded artifact bytes are unchanged.

### WR-10: Personal-track `anchor` cost records the wrong anchor provenance

**Files modified:** `scripts/four_arm_eval.py`, `tests/unit/scripts/test_four_arm_eval.py`
**Commit:** 00e2d4e6
**Applied fix:** Added `PERSONAL_ANCHOR_SOURCE` and an `anchor_source` keyword to `cost_summary`; `replay_personal_track` now labels its literal injected-terms `anchor` arm with `derive_rule_anchors (pure function, injected via SearchOptions.anchor_terms)`, while the committed track keeps the `SearchPipeline.last_anchor_resolution (anchor: route)` label. Added assertions for both labels.

### WR-11: Every `ClickException` in the replay is recorded as `no_embedder`

**Files modified:** `scripts/four_arm_eval.py`, `tests/unit/scripts/test_four_arm_eval.py`
**Commit:** e56a828d
**Applied fix:** Split the single `ClickException` handler into three scopes: an index-open/schema failure maps to `stage_failed` with `{"stage": "database_open", ...}`, `_load_embedder` failures keep `no_embedder`, and `_search_identity_check` failures map to a new `embedder_identity_mismatch` reason (added to `INSUFFICIENT_REASONS`, so it is also a valid `--insufficient-reason`). Added tests for the DB failure and the identity-mismatch failure.

### WR-12: `merge_personal`'s preconditions are enforced only after the full personal stage budget runs

**Files modified:** `scripts/four_arm_eval.py`, `tests/unit/scripts/test_four_arm_eval.py`
**Commit:** 9e3f8b6e
**Applied fix:** Factored the artifact-exists / instrument-hash / committed-track checks into `_committed_artifact_for_merge`; `merge_personal` and `run_personal_track` (for `--run-stages`/`--saved-run`) both call it, so an unmergeable run refuses before collection/index/embed/eval. `_run_personal_stages` now prints the eval stage's saved `run_path` to stderr before merging so a refused merge still leaves a replayable `--saved-run` path. Added a refusal-before-budget test (direct and via `main`) and a saved-run-path reporting test.

### WR-13: The authoritative committed artifact is never verified by any test

**Files modified:** `tests/unit/scripts/test_four_arm_eval.py`
**Commit:** 6120a261
**Applied fix:** Added `test_committed_artifact_matches_its_recorded_digest_limitation_and_csv`, which loads `ARTIFACT_PATH`, recomputes `content_digest` against the recorded `content_sha256`, asserts `limitation == build_limitation(committed held-out N)`, asserts `render_csv(rows)` equals the committed CSV, and asserts the report on disk carries the artifact's limitation text. The instrument hash is intentionally not asserted because editing the script legitimately stales it until the committed evidence is regenerated (documented operator step, not a unit-test side effect).

## Verification

- **Location:** the main checkout — `workflow.use_worktrees` is `false`, so no isolated worktree was created and no worktree cleanup ran. All numbers below are reproducible from this tree.
- **Tests:** `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov` -> **70 passed** (baseline 59, plus 11 new regression tests).
- **Lint/format:** `ruff check` and `ruff format --check` are clean on both modified Python files.
- **Per-fix tier 1 re-read + pytest execution**; Python syntax verified by import/pytest (tier 2). No fix was rolled back.
- No uncommitted source changes remain; only this untracked `27-REVIEW-FIX.md` exists for the orchestrator to commit.

## Evidence staleness after these fixes (important)

`scripts/four_arm_eval.py` changed, so the committed evidence's recorded instrument hash is now stale:

- Recorded at `.planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json` -> `reproducibility.instrument_sha256 = 261fb0575682...`
- New script digest -> `8bf3874120ce03b8bc4cf4004426afd8fa66e490989edcbad0a63a818a07cc30`
- `docs/benchmarking.md:497` cites the old `261fb0575682` digest.

Per the fix-run instructions, the evidence artifact, `27-VERDICT.md`, and the docs digest were **not** regenerated or edited. The orchestrator must run the documented regeneration (`--track committed`, then re-merge the personal track) and re-verification afterwards. The artifact's `content_sha256` itself is unaffected (the digest excludes `reproducibility`), which the new WR-13 test confirms against the current on-disk artifact.

## Notes on adapted fixes

- WR-05 was implemented as a read-only DB probe plus skip/refuse rather than by deleting the scratch DB or adding a `collection show` subprocess stage; this preserves the tested stage-table shape and keeps resume incremental.
- WR-08/WR-11 introduced one new insufficient reason code (`embedder_identity_mismatch`); no docs enumerate the reason codes, so no doc update was required.
- WR-13's report check asserts only that the artifact's limitation text appears in the report; a full re-render comparison is not asserted because the committed report's dict-iteration row order differs from the JSON's sorted key order.

---

_Fixed: 2026-12-02T01:47:21Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
