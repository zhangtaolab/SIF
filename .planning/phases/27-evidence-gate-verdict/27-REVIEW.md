---
phase: 27-evidence-gate-verdict
reviewed: 2026-12-01T14:37:33Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - docs/benchmarking.md
  - scripts/four_arm_eval.py
  - tests/unit/scripts/test_four_arm_eval.py
findings:
  critical: 0
  warning: 8
  info: 6
  total: 14
  necessity: 2
status: issues_found
---

# Phase 27: Code Review Report

**Reviewed:** 2026-12-01T14:37:33Z
**Depth:** standard
**Files Reviewed:** 3
**Status:** issues_found

## Summary

No `<structural_findings>` block was provided, so every finding below is a narrative finding from direct code review. The three submitted files were reviewed at standard depth; the Python files were read in full and the changed Markdown section was checked against the committed evidence at `.planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json`.

Verification performed this pass:
- `sha256(scripts/four_arm_eval.py)` equals the artifact's `reproducibility.instrument_sha256` (`01553d1a42b4…`), and recomputing `content_digest` over the on-disk artifact reproduces `content_sha256` `bf03bc917df6…` exactly — the committed evidence matches the current instrument and the values quoted in `docs/benchmarking.md:497`.
- Every gate/arm/per-leg/per-language number quoted in the Phase 27 doc section matches the artifact.
- `ruff check` and `ruff format --check` are clean on both Python files; `pytest tests/unit/scripts/test_four_arm_eval.py` reports `59 passed`.
- The five findings that the prior pass recorded as fixed are confirmed fixed in this tree: `personal_ran = status == "ran"` (CR-01), the dry-run allowlist + `SIF_ANCHOR_API_KEY/_BASE` removal (CR-02), the nested personal-latency strip in `content_digest` (WR-01), the `committed_heldout_positive` rename (WR-03), and the `--out-dir` reproduction commands (WR-09). They are therefore not re-reported.

The remaining defects are not caught by lint or the existing suite. The most material ones are evidence-integrity and evidence-accuracy issues: the overwrite guard does not key on the saved-run/query-set identity it is meant to protect (WR-06); the documented "resume" workflow cannot resume because `collection add` is not idempotent (WR-05); the generated limitation text and one doc sentence contradict the personal track that already ran (WR-02); and the personal block records the wrong anchor provenance for the `anchor` arm (WR-10). No functional or security blocker remains: the verdict logic itself resolves to the same `keep-default` / `sufficient` result the artifact and docs record.

## Warnings

### WR-02: Artifact/report limitation still says the personal track has not supplied N ≥ 101, but it ran with N = 114

**File:** `scripts/four_arm_eval.py:2014` (`build_limitation` at `:1942-1954`; doc at `docs/benchmarking.md:487`)
**Issue:** `build_artifact` always computes `heldout_n = int(working["queries"]["heldout"])`, i.e. the committed fixture's 20 held-out queries, and never consults the personal block. The committed artifact therefore states "… until the personal corpus track supplies held-out N >= 101", while the same artifact's `tracks.personal_corpus.queries.heldout` is `114` and its held-out gate `n` is `114`. The generated `27-VERDICT.md:167` and `docs/benchmarking.md:487` repeat the stale sentence immediately below sections that report N = 114.
**Fix:** When the personal status is `"ran"`, derive the limitation from the personal held-out N (e.g. `personal.get("main_pair", {}).get("heldout", {}).get("n")`), or drop the "until the personal track supplies" clause and phrase the limitation as committed-track-only. Regenerate the artifact/report and correct the docs sentence.

### WR-04: `redact_paths` does not redact Windows absolute paths (privacy control fails off-POSIX)

**File:** `scripts/four_arm_eval.py:771` (roots loop at `:768-770`)
**Issue:** The docstring promises "any remaining absolute-path token becomes `[abs-path]`", but the fallback regex is `(?<![\w])/[^\s"']*` — POSIX-only. `Path.home()` covers the home prefix and explicit corpus roots cover their subtrees, but any other absolute Windows path survives. Verified against the actual function:
```
C:\Users\Public\secret\note.md  -> C:\Users\Public\secret\note.md   (unchanged)
D:\data\corpus\a.md             -> D:\data\corpus\a.md             (unchanged)
\\server\share\x.md             -> \\server\share\x.md             (unchanged)
```
Windows is a supported platform (e.g. `src/sif/cli/commands/watch.py:438`, and the changelog documents Windows test-suite work), and the personal-block `detail` is exactly the surface the T-27-11 aggregate-only mitigation protects.
**Fix:** Add a Windows/UNC alternative, e.g.
```python
result = re.sub(r"""(?<![\w])(?:[A-Za-z]:[\\/]|\\\\)[^\s"']*""", "[abs-path]", result)
```
and add a regression test seeding a `C:\…` / `\\server\…` detail.

### WR-05: The personal stage table cannot resume — `collection add` fails on a reused scratch DB

**File:** `scripts/four_arm_eval.py:1403-1449` (docstring claim at `:1414`, stage loop at `:1420-1433`)
**Issue:** `build_personal_commands` always emits `collection add <root> --name phase27-<i>` first, and `run_personal_track`/`_run_personal_stages` never delete or reuse-check the scratch DB. `collection add` raises `ClickException("Collection 'phase27-1' already exists")` on a duplicate name (`src/sif/cli/commands/collection.py:56-58`). Re-running `--track personal --run-stages` against the default fixed scratch root therefore fails at stage 1 and is recorded as `stage_failed`. The docstring at `:1414` explicitly claims "The embed stage omits `--force` so a resumed run continues incrementally", which is unreachable because the first stage refuses.
**Fix:** Make the collection stage idempotent (skip when the collection already exists, e.g. probe `sif collection show` first), or delete/recreate the scratch DB at the start of a fresh `--run-stages` run and document that a fresh `--scratch-root` is required instead of claiming resume.

### WR-06: The overwrite guard's identity omits `saved_run_sha256` and `query_set_fingerprint`

**File:** `scripts/four_arm_eval.py:2464-2479` (guard at `:2500-2509`)
**Issue:** `artifact_identity` keys on decision, evidence status, fixture SHA, personal status/reason, and corpus fingerprint only. Both `saved_run_sha256` and `query_set_fingerprint` are recorded in the personal block but excluded from identity. A second personal run on the *same corpus fingerprint* but a *different saved run / query set* (the docs call such runs non-comparable: "the saved query set is the pairing contract") can share decision/status/fingerprint and therefore overwrite the recorded evidence without `--force`, defeating the guard's stated purpose of protecting recorded personal evidence from a different identity.
**Fix:** Extend the tuple:
```python
personal_saved = personal.get("saved_run_sha256") if isinstance(personal, Mapping) else None
personal_qset = personal.get("query_set_fingerprint") if isinstance(personal, Mapping) else None
return (..., fingerprint, personal_saved, personal_qset)
```
and add a test that a differing `saved_run_sha256` raises the `--force` refusal.

### WR-07: `--llm-anchor-gguf` is validated only after the full personal stage budget is spent

**File:** `scripts/four_arm_eval.py:967-971` (check) vs `:1097-1107` (`_run_personal_stages` → `_replay_saved_personal`)
**Issue:** The absolute-and-exists check for `--llm-anchor-gguf` lives in `_replay_saved_personal`, which the `--run-stages` path calls only after `collection add`, `index update`, `index embed`, and `eval` have run. A typo'd relative or missing GGUF path therefore burns the whole (potentially hours-long, `STAGE_TIMEOUT_SECONDS = 6h`) index/embed budget before returning `EXIT_REFUSED`. The other path guards (`assert_within_scratch`, `resolve_corpus_roots`) run before the stages in `run_personal_track` and this check should too.
**Fix:** Validate `llm_anchor_gguf` in `run_personal_track` alongside the other path guards (before `_run_personal_stages`) and return `EXIT_REFUSED` early.

### WR-08: Broad `except ValueError` in the replay launders internal invariant errors as `saved_run_invalid`

**File:** `scripts/four_arm_eval.py:1016-1018` (classifier at `:882-889`)
**Issue:** `_replay_saved_personal` wraps the entire replay — DB open, embedder load, arm construction, and `replay_personal_track` — in `except ValueError`, and `_classify_personal_value_error` maps any unmatched message to `INSUFFICIENT_SAVED_RUN_INVALID`. `replay_personal_track` and the metric helpers can raise `ValueError` for genuine internal invariants (`noise_gate` length-mismatch guard, `evaluate_known_items` cardinality checks, `zip(..., strict=True)` in `_personal_queries`). Those bugs are rewritten into a legitimate-looking `insufficient` artifact (exit 3, `keep-default`) instead of failing loudly, undermining the module's "never fabricate / never hide" posture.
**Fix:** Narrow the `except ValueError` to the three saved-run/refusal calls (`load_saved_run`, `require_matching_corpus`, `resolve_saved_targets`) and let unexpected `ValueError`s propagate to `main`'s `EXIT_FAIL` mapping; or map them to a distinct `insufficient` reason that still exits non-zero and names the internal error.

### WR-10: Personal-track `anchor` cost records the wrong anchor provenance

**File:** `scripts/four_arm_eval.py:1745` (call) with `:557-565` (label) and `:1378-1384` (actual arm)
**Issue:** `replay_personal_track` computes `costs = {arm: cost_summary(arm, rules_resolution if arm == "anchor" else None) ...}`. For `arm == "anchor"`, `cost_summary` emits `anchor_source: "SearchPipeline.last_anchor_resolution (anchor: route)"` — true for the committed track, where `_anchor` uses the `anchor:` prefix (`:356-357`). But the personal track's `anchor` arm comes from `build_literal_arms`, which injects `derive_rule_anchors` through `SearchOptions.anchor_terms` on the BM25 pipeline (`:1378-1384`) and never touches the `anchor:` route. The committed artifact's authoritative personal block therefore records a construction path that did not run:
```json
"anchor": {"anchor_source": "SearchPipeline.last_anchor_resolution (anchor: route)", ...}
```
**Fix:** Distinguish the source by track, e.g. pass an `anchor_source` argument into `cost_summary`, or label the personal `anchor` arm with the same injected-source string used for `hybrid+anchor`/`vec+anchor`.

### WR-11: A DB-open `ClickException` is recorded as `no_embedder`

**File:** `scripts/four_arm_eval.py:1013-1015` (DB open at `:974`, embedder load at `:983`)
**Issue:** The `try` block covers `open_initialized_database(db_path, Database)`, which translates DB-open/schema failures into `click.ClickException` (`src/sif/cli/error_handling.py:47,52`), and `sif_eval._load_embedder`, which raises `ClickException` for model failures. Both are caught by `except click.ClickException` and recorded as `INSUFFICIENT_NO_EMBEDDER`. A scratch-DB permission/disk failure is thus reported as "no embedder", misdirecting recovery, contradicting the helper's own docstring ("pre-model refusals first, then the embedder").
**Fix:** Separate the DB open from the embedder load so DB failures map to a DB-oriented reason (e.g. `stage_failed` with the remedy detail), and keep `no_embedder` for the `_load_embedder` call only.

## Info

### IN-01: Stale `--track` help text says the personal track lands in a later plan

**File:** `scripts/four_arm_eval.py:2537`
**Issue:** `--track`'s help reads `"Evidence track to run (personal lands in a later Phase 27 plan)"`, but the personal track is fully implemented and is the verdict track.
**Fix:** `"Evidence track to run: committed fixture (comparison) or personal corpus (verdict)"`.

### IN-02: Generality without instantiation — the `personal` parameter of `committed_artifact` has no caller

**File:** `scripts/four_arm_eval.py:2036-2048`
**Category:** necessity
**Issue:** `committed_artifact(*, personal: Mapping[str, Any] | None = None)` branches on `personal` to inject a personal block, but the only production call site (`main` at `:2677`) and every test call site call it with no arguments; the real merge path is the separate `merge_personal`. `grep` finds no caller passing `personal=` anywhere in `scripts/`, `tests/`, or `src/`, so the `personal is not None` arm has no instantiation.
**Fix:** Drop the `personal` parameter (and the branch), or route `merge_personal` through it if it was meant to be the single construction path.

### IN-03: Docs say the personal gate has "two held-out conditions" while three fail

**File:** `docs/benchmarking.md:473`
**Issue:** The paragraph says "the gate's two held-out conditions — 0.01 epsilon and strictly above the floor — fail", but the gate's winner additionally requires the 95% CI to exclude zero, and the artifact's own rejection reasons include `heldout_ci_includes_zero` alongside the epsilon and floor reasons (the held-out CI is `[0.000000, 0.000000]`). The prose undercounts the failures it is explaining.
**Fix:** Say "three held-out conditions — the CI excludes zero, the 0.01 epsilon, and the 1/N floor — all fail".

### IN-04: `redact_paths` replaces the home prefix before corpus roots, so under-home roots lose their basename

**File:** `scripts/four_arm_eval.py:765-770`
**Issue:** The home directory is substituted first, so for a corpus root under `$HOME` (the common layout) the root's resolved absolute string no longer matches and the "each corpus root becomes its basename" behavior never fires; the leftover path is collapsed to `[home][abs-path]`. Verified against the actual function (synthetic child of `$HOME`): root basename not shown, output `error at [home][abs-path]`; a control root outside home correctly renders `error at fake-corpus/file.md`. No path leaks, but the documented, useful basename is lost.
**Fix:** Apply the roots replacement before the home replacement (or resolve roots relative to home) so under-home corpora still render their basename.

### IN-05: `build_limitation`'s `>= 101` branch is unreachable in production

**File:** `scripts/four_arm_eval.py:1942-1954` (called at `:2014`)
**Category:** necessity
**Issue:** In production `heldout_n` is always the committed fixture's count (`working["queries"]["heldout"]`), and the frozen fixture is pinned by `FIXTURE_SHA256` with `_assert_fixture_unchanged` refusing any change; it has 20 held-out queries, so `build_limitation` always takes the `< 101` branch. The `>= 101` branch is exercised only by tests calling `build_limitation(101/114)` directly. (Judgment: a future phase could regenerate the fixture with > 101 held-out queries, but that requires editing the hash constant, i.e. a code change.)
**Fix:** Either drop the unused branch and document the committed track as permanently below the floor, or keep it with a comment naming the future fixture change that would exercise it.

### IN-07: `--force` on the committed track also discards the recorded personal verdict block

**File:** `scripts/four_arm_eval.py:2500-2509` (guard) with `:2036-2048` and `:2674-2681`
**Issue:** `main` in committed mode builds `artifact` via `committed_artifact()` with `personal=None`, so its personal block is `not_run`. With `--force`, `write_committed_artifact` skips the identity guard and overwrites the whole artifact, replacing a recorded `status: "ran"` personal block (and flipping `evidence_status` from `sufficient` to `insufficient`) until the operator re-merges by replay. `docs/benchmarking.md:510` invites `--force` as the override for the exit-2 refusal without stating that it also erases the personal verdict track. The evidence is committed to git so it is recoverable, and the two-step regenerate-then-re-merge workflow is the intended one, but the consequence is surprising.
**Fix:** When regenerating the committed track, carry over an existing personal block unchanged unless the personal stage explicitly rewrites it, or print a loud warning and require a distinct `--reset-personal` flag.

---

_Reviewed: 2026-12-01T14:37:33Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
