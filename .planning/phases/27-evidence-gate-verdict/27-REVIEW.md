---
phase: 27-evidence-gate-verdict
reviewed: 2026-12-02T01:23:09Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - docs/benchmarking.md
  - scripts/four_arm_eval.py
  - tests/unit/scripts/test_four_arm_eval.py
findings:
  critical: 0
  warning: 9
  info: 6
  total: 15
  necessity: 1
status: issues_found
---

# Phase 27: Code Review Report

**Reviewed:** 2026-12-02T01:23:09Z
**Depth:** standard
**Files Reviewed:** 3
**Status:** issues_found

## Summary

This is an incremental re-review. The prior report reviewed the same three files at base `a77e3209`; the only source delta since that base is commit `969f7c07` — the stale personal-track clause removed from `build_limitation`, its test updated first, three sentences changed in `docs/benchmarking.md`, and the committed evidence (`bench/anchor-verdict.json`, `27-VERDICT.md`) regenerated in the same phase commit. No `<structural_findings>` block was provided, so every finding below is a narrative finding from direct code review.

Verification performed this pass:
- `sha256(scripts/four_arm_eval.py)` equals the artifact's `reproducibility.instrument_sha256` (`261fb0575682…`), and recomputing `content_digest` over the on-disk artifact reproduces the recorded `content_sha256` `bbb3f31b6328…` exactly. The docs' artifact line (`docs/benchmarking.md:497`) matches both.
- The regenerated artifact is consistent with the current instrument: `limitation` equals `build_limitation(20)` exactly, and `27-VERDICT.md:167` and `docs/benchmarking.md:487` carry that same committed-track-only text.
- Every Phase 27 gate/arm/per-leg/per-language number quoted in the docs still matches the artifact, including the personal held-out rows (N=114), the group table, the ranking, and the four rejection reasons.
- The docs' contract-layer claims were checked: the MCP contract tests (`test_wire_transcripts.py` + `test_packaging.py`) report `13 passed`; `src/` is zero-diff since `8babd7a1`; `pyproject.toml`/`uv.lock` changed only in `8babd7a1` since `v1.2.5`.
- `ruff check` and `ruff format --check` are clean on both Python files; `pytest tests/unit/scripts/test_four_arm_eval.py` reports `59 passed` (the coverage-floor failure is a single-file-run artifact, not a defect).

Fixed since the prior report (not re-reported): **WR-02** — `build_limitation` no longer claims the personal track has yet to supply N ≥ 101; the clause is gone from the code, the regenerated artifact/report, and the docs, and the test now asserts the text speaks for the committed track only. **IN-03** — the docs now say "the gate's three held-out conditions — the CI excludes zero, the 0.01 epsilon and the 1/N floor — all fail", matching the artifact's four rejection reasons (the fourth, `personal_tuning_screen_failed`, is the tuning screen and is named separately).

Nothing critical remains. Seven prior warnings and five prior info items still apply unchanged; this pass adds two warnings (W-12, W-13) and one info item, and reclassifies prior IN-05 from necessity to plain dead-code quality per the necessity rubric (unreachable code is code quality, not necessity; the `necessity:` count is 1, IN-02).

## Warnings

### WR-04: `redact_paths` does not redact Windows absolute paths (privacy control fails off-POSIX)

**File:** `scripts/four_arm_eval.py:755-771` (regex at `:771`)
**Issue:** The docstring promises "any remaining absolute-path token becomes `[abs-path]`", but the fallback regex is `(?<![\w])/[^\s"']*` — POSIX-only. Re-verified this pass against the actual function: `C:\Users\Public\secret\note.md`, `D:\data\corpus\a.md`, and `\\server\share\x.md` all pass through unchanged. The codebase explicitly handles `sys.platform == "win32"` elsewhere (e.g. `src/sif/cli/commands/watch.py:438-441`), and the personal-block `detail` is exactly the surface the T-27-11 aggregate-only mitigation protects.
**Fix:** Add a Windows/UNC alternative, e.g.
```python
result = re.sub(r"""(?<![\w])(?:[A-Za-z]:[\\/]|\\\\)[^\s"']*""", "[abs-path]", result)
```
and add a regression test seeding a `C:\…` / `\\server\…` detail.

### WR-05: The personal stage table cannot resume — `collection add` fails on a reused scratch DB

**File:** `scripts/four_arm_eval.py:1403-1449` (docstring claim at `:1414`)
**Issue:** `build_personal_commands` always emits `collection add <root> --name phase27-<i>` first, and `run_personal_track`/`_run_personal_stages` never delete or reuse-check the scratch DB. `collection add` raises `ClickException("Collection 'phase27-1' already exists")` on a duplicate name (`src/sif/cli/commands/collection.py:56-58`). Re-running `--track personal --run-stages` against the default fixed scratch root therefore fails at stage 1 and is recorded as `stage_failed`; the docstring's "The embed stage omits `--force` so a resumed run continues incrementally" is unreachable because the first stage refuses.
**Fix:** Make the collection stage idempotent (probe `sif collection show` and skip when it exists), or delete/recreate the scratch DB for a fresh `--run-stages` run and document that a fresh `--scratch-root` is required instead of claiming resume.

### WR-06: The overwrite guard's identity omits `saved_run_sha256` and `query_set_fingerprint`

**File:** `scripts/four_arm_eval.py:2463-2478` (guard at `:2501-2508`)
**Issue:** `artifact_identity` keys on decision, evidence status, fixture SHA, personal status/reason, and corpus fingerprint only. `saved_run_sha256` and `query_set_fingerprint` are recorded in the personal block but excluded from identity (model identity and `top_k` are also omitted). A second personal run on the *same corpus fingerprint* but a *different saved run / query set* — the docs call such runs non-comparable: "the saved query set is the pairing contract" — can share decision/status/fingerprint and overwrite the recorded evidence without `--force`, defeating the guard's stated purpose of protecting recorded evidence from a different identity.
**Fix:** Extend the tuple:
```python
personal_saved = personal.get("saved_run_sha256") if isinstance(personal, Mapping) else None
personal_qset = personal.get("query_set_fingerprint") if isinstance(personal, Mapping) else None
return (..., fingerprint, personal_saved, personal_qset)
```
and add a test that a differing `saved_run_sha256` raises the `--force` refusal.

### WR-07: `--llm-anchor-gguf` is validated only after the full personal stage budget is spent

**File:** `scripts/four_arm_eval.py:967-971` (check) vs `:1097-1107` (`run_stages` dispatch)
**Issue:** The absolute-and-exists check for `--llm-anchor-gguf` lives in `_replay_saved_personal`, which the `--run-stages` path calls only after `collection add`, `index update`, `index embed`, and `eval` have run. A typo'd relative or missing GGUF path therefore burns the whole (potentially hours-long; `STAGE_TIMEOUT_SECONDS = harrier_eval.STAGE_TIMEOUT_SECONDS = 6h`) index/embed budget before returning `EXIT_REFUSED`. The other path guards (`assert_within_scratch`, `resolve_corpus_roots`) run before the stages in `run_personal_track`; this check should too.
**Fix:** Validate `llm_anchor_gguf` in `run_personal_track` alongside the other path guards (before `_run_personal_stages`) and return `EXIT_REFUSED` early.

### WR-08: Broad `except ValueError` in the replay launders internal invariant errors as `saved_run_invalid`

**File:** `scripts/four_arm_eval.py:1016-1018` (classifier at `:882-889`)
**Issue:** `_replay_saved_personal` wraps the entire replay — DB open, embedder load, arm construction, and `replay_personal_track` — in `except ValueError`, and `_classify_personal_value_error` maps any unmatched message to `INSUFFICIENT_SAVED_RUN_INVALID`. `replay_personal_track` and the metric helpers raise `ValueError` for genuine internal invariants (`noise_gate` length-mismatch guard at `src/sif/search/personal_bench.py:1919-1923`, `evaluate_known_items` cardinality checks, `zip(..., strict=True)` in `_personal_queries`). Those bugs are rewritten into a legitimate-looking `insufficient` artifact (exit 3, `keep-default`) instead of failing loudly, undermining the module's "never fabricate / never hide" posture.
**Fix:** Narrow the `except ValueError` to the three saved-run/refusal calls (`load_saved_run`, `require_matching_corpus`, `resolve_saved_targets`) and let unexpected `ValueError`s propagate to `main`'s `EXIT_FAIL` mapping; or map them to a distinct `insufficient` reason that still exits non-zero and names the internal error.

### WR-10: Personal-track `anchor` cost records the wrong anchor provenance

**File:** `scripts/four_arm_eval.py:1745` (call) with `:550-584` (label at `:564`) and `:1378-1384` (actual arm)
**Issue:** `replay_personal_track` computes `costs = {arm: cost_summary(arm, rules_resolution if arm == "anchor" else None) ...}`. For `arm == "anchor"`, `cost_summary` emits `anchor_source: "SearchPipeline.last_anchor_resolution (anchor: route)"` — true for the committed track, where `_anchor` uses the `anchor:` prefix — but the personal track's `anchor` arm comes from `build_literal_arms`, which injects `derive_rule_anchors` through `SearchOptions.anchor_terms` on the BM25 pipeline and never touches the `anchor:` route. The committed artifact's personal block confirms the wrong label is recorded:
```json
"anchor": {"anchor_source": "SearchPipeline.last_anchor_resolution (anchor: route)", ...}
```
**Fix:** Distinguish the source by track, e.g. pass an `anchor_source` argument into `cost_summary`, or label the personal `anchor` arm with the same injected-source string used for `hybrid+anchor`/`vec+anchor`.

### WR-11: Every `ClickException` in the replay is recorded as `no_embedder`, including DB-open and identity-mismatch failures

**File:** `scripts/four_arm_eval.py:1013-1015` (DB open at `:974`, embedder load at `:983`, identity check at `:989-992`)
**Issue:** The `try` block covers `open_initialized_database(db_path, Database)`, which translates DB-open/schema failures into a `click.ClickException` (`src/sif/cli/error_handling.py:47,52`); `sif_eval._search_identity_check`, which raises `ClickException` on a stored/current embedding-dimension mismatch (`src/sif/cli/commands/eval.py:261-269`); and `sif_eval._load_embedder`, which raises `ClickException` for model failures. All three are caught by `except click.ClickException` and recorded as `INSUFFICIENT_NO_EMBEDDER`. A scratch-DB permission/disk failure or a dimension mismatch is thus reported as "no embedder", misdirecting recovery and contradicting the helper's own docstring ("pre-model refusals first, then the embedder").
**Fix:** Separate the DB open from the embedder load so DB failures map to a DB-oriented reason (e.g. `stage_failed` with the remedy detail), keep `no_embedder` for `_load_embedder` only, and map the identity-mismatch `ClickException` to its own reason.

### WR-12: `merge_personal`'s preconditions are enforced only after the full personal stage budget runs

**File:** `scripts/four_arm_eval.py:1097-1107` (stage dispatch) and `:828-861` (`merge_personal` refusals)
**Issue:** `run_personal_track` does not check that the target artifact directory contains a committed artifact whose `instrument_sha256` matches the current script before dispatching `_run_personal_stages`. `merge_personal` is the only enforcement point: it raises "no committed artifact at …; run --track committed first" (`:846`) or "committed artifact was produced by a different instrument" (`:852-855`) only after `collection add`, `index update`, `index embed`, and `eval` have completed (each stage has a 6-hour timeout). Any edit to the runbook invalidates the recorded instrument hash until the committed track is regenerated, so an operator who edits the script and then runs `--track personal --run-stages` spends the whole collection/embed/eval budget and only then gets exit 2 telling them to run the committed track first. The docs present the personal command with no `--out-dir` (`docs/benchmarking.md:507`) and separately recommend a fresh `--out-dir` for a committed rerun (`:510`); pointing personal at a directory with no committed artifact has the same late-refusal outcome. The eval stage's `run_path` captured in `_run_personal_stages` is not printed on this path, so the spent run is not directly reusable via `--saved-run`.
**Fix:** Factor the artifact-existence and instrument-hash checks into a helper and call it at the start of `run_personal_track` whenever `run_stages` or `saved_run` is requested (keep `merge_personal` calling it too). Also surface the eval stage's `run_path` before merging — at least on refusal — so a completed stage run can be replayed with `--saved-run` + `--db`.

### WR-13: The authoritative committed artifact is never verified by any test

**File:** `tests/unit/scripts/test_four_arm_eval.py:144-148, 628-639` with `scripts/four_arm_eval.py:2022-2032` and `docs/benchmarking.md:497`
**Issue:** No test loads `four_arm_eval.ARTIFACT_PATH` or recomputes its digest. The only "committed" digest test (`test_committed_rerun_has_identical_content_digest`) compares three *in-memory* reruns produced by `committed_artifact()`, and `test_default_hybrid_arm_reproduces_snapshot` pins the held-out snapshot, not the anchor artifact. A stale artifact (script edited without regenerating the artifact), a hand-edited artifact, or a CSV/report drifted from the JSON would pass CI while the docs quote the digest (`docs/benchmarking.md:497`) and `merge_personal` treats the artifact's committed block as authoritative. This delta is the concrete example: the `build_limitation` change required regenerating `anchor-verdict.json`, `27-VERDICT.md`, and the docs together; had the regeneration been skipped, `pytest` would still be green while the artifact's limitation text contradicted the code and docs. The current tree is consistent (digest and instrument both match), so this is a guard gap, not current drift.
**Fix:** Add a test that loads the committed artifact and asserts, at minimum:
```python
loaded = json.loads(four_arm_eval.ARTIFACT_PATH.read_text(encoding="utf-8"))
assert four_arm_eval.content_digest(loaded) == loaded["reproducibility"]["content_sha256"]
assert loaded["limitation"] == four_arm_eval.build_limitation(
    loaded["tracks"]["committed_fixture"]["queries"]["heldout"]
)
```
Optionally also assert `render_csv(rows) == four_arm_eval.CSV_PATH.read_text(encoding="utf-8")` and that the report re-render matches `27-VERDICT.md` modulo `<out-dir>` paths. An `instrument_sha256 == sha256_file(...)` assertion would also catch any script edit before regeneration; that is the D-14 intent, but it makes comment-only edits fail until the artifact is regenerated.

## Info

### IN-01: Stale `--track` help text says the personal track lands in a later plan

**File:** `scripts/four_arm_eval.py:2536`
**Issue:** `--track`'s help reads `"Evidence track to run (personal lands in a later Phase 27 plan)"`, but the personal track is fully implemented and is the verdict track.
**Fix:** `"Evidence track to run: committed fixture (comparison) or personal corpus (verdict)"`.

### IN-02: Generality without instantiation — the `personal` parameter of `committed_artifact` has no caller

**File:** `scripts/four_arm_eval.py:2035-2047`
**Category:** necessity
**Issue:** `committed_artifact(*, personal: Mapping[str, Any] | None = None)` branches on `personal` to inject a personal block, but the only production call site (`main` at `:2676`) and every test call site (`tests/unit/scripts/test_four_arm_eval.py:147,629,630`) call it with no arguments; the real merge path is the separate `merge_personal`. A fresh grep finds no caller passing `personal=` anywhere in `scripts/`, `tests/`, or `src/`, so the `personal is not None` branch has no instantiation. (This is not a test seam: no test exercises the parameter either.)
**Fix:** Drop the `personal` parameter (and the branch), or route `merge_personal` through it if it was meant to be the single construction path.

### IN-04: `redact_paths` replaces the home prefix before corpus roots, so under-home roots lose their basename

**File:** `scripts/four_arm_eval.py:763-771`
**Issue:** The home directory is substituted first, so for a corpus root under `$HOME` (the common layout) the root's resolved absolute string no longer matches and the "each corpus root becomes its basename" behavior never fires; the leftover path is collapsed to `[home][abs-path]`. No path leaks, but the documented, useful basename is lost.
**Fix:** Apply the roots replacement before the home replacement (or resolve roots relative to home) so under-home corpora still render their basename.

### IN-05: `build_limitation`'s `>= 101` branch is unreachable in production

**File:** `scripts/four_arm_eval.py:1942-1953` (called at `:2013`)
**Issue:** In production `heldout_n` is always the committed fixture's count (`working["queries"]["heldout"]`), and the frozen fixture is pinned by `FIXTURE_SHA256` with `_assert_fixture_unchanged` refusing any change; it has 20 held-out queries, so `build_limitation` always takes the `< 101` branch. The `>= 101` branch is exercised only by tests calling `build_limitation(101/114)` directly. (Judgment: a future phase could regenerate the fixture with > 101 held-out queries, but that requires editing the hash constant, i.e. a code change.) Classified as dead-code quality rather than necessity per the necessity rubric, which places unreachable code in category 3.
**Fix:** Either drop the unused branch and document the committed track as permanently below the floor, or keep it with a comment naming the future fixture change that would exercise it.

### IN-07: `--force` on the committed track also discards the recorded personal verdict block

**File:** `scripts/four_arm_eval.py:2501-2508` (guard) with `:2035-2047` and `:2674-2677`
**Issue:** `main` in committed mode builds the artifact via `committed_artifact()` with `personal=None`, so its personal block is `not_run`. With `--force`, `write_committed_artifact` skips the identity guard and overwrites the whole artifact, replacing a recorded `status: "ran"` personal block (and flipping `evidence_status` from `sufficient` to `insufficient`) until the operator re-merges by replay. `docs/benchmarking.md:510` invites `--force` as the override for the exit-2 refusal without stating that it also erases the personal verdict track. The evidence is committed to git so it is recoverable, and the two-step regenerate-then-re-merge workflow is the intended one, but the consequence is surprising.
**Fix:** When regenerating the committed track, carry over an existing personal block unchanged unless the personal stage explicitly rewrites it, or print a loud warning and require a distinct `--reset-personal` flag.

### IN-08: The docs' blanket provenance sentence overstates what comes from the artifact

**File:** `docs/benchmarking.md:369` (claim) vs `:457` (contract-layer numbers)
**Issue:** The section says "Every number below comes from `.planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json`", but the "Default proof" paragraph below quotes `9` frozen MCP paths, `13 passed` MCP contract tests, `v1.2.5`, and `8babd7a1` — none of which the artifact contains. These were verified independently this pass (`pytest tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py` → 13 passed; `git diff --stat 8babd7a1..HEAD -- src` empty; `pyproject.toml`/`uv.lock` only in `8babd7a1`), but the provenance sentence would have a reader believe they are artifact-sourced.
**Fix:** Scope the sentence to the artifact-sourced evidence tables, or attribute the contract-layer numbers to their commands, e.g. "All measurement numbers below come from anchor-verdict.json; the contract-layer checks in Default proof are reproducible with the commands in the phase verification."

---

_Reviewed: 2026-12-02T01:23:09Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
