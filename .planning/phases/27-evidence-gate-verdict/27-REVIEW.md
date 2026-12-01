---
phase: 27-evidence-gate-verdict
reviewed: 2026-12-01T12:14:13Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - docs/benchmarking.md
  - docs/changelog.md
  - docs/search-algorithms.md
  - scripts/four_arm_eval.py
  - tests/unit/scripts/test_four_arm_eval.py
findings:
  critical: 2
  warning: 9
  info: 3
  total: 14
  necessity: 1
status: issues_found
---

# Phase 27: Code Review Report

**Reviewed:** 2026-12-01T12:14:13Z
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

No `<structural_findings>` block was provided, so every finding below is a narrative finding from direct code review. The two Python files are new in this phase and were reviewed in full; the Markdown files were reviewed against `git diff 35a0718fdb3f2a7bd9dbf0db150b97f1ddaea124 HEAD` and against the committed evidence at `.planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json` (instrument hash and content hash both match the current `scripts/four_arm_eval.py`, and the documented gate/mean/ranking numbers reproduce from the artifact). `ruff check` and `ruff format --check` are clean and `tests/unit/scripts/test_four_arm_eval.py` reports 55 passed, so none of the findings are caught by lint or the existing suite; they are semantic defects in the verdict logic, the reproducibility digest, the personal-stage lifecycle, and the redaction/reporting surfaces.

The most serious issue is that the verdict rule treats an `insufficient` personal block as a track that *ran*: `personal_ran` is computed as `status not in (None, "not_run")`, which is true for `"insufficient"`. That makes the script record six fabricated held-out failure reasons and `personal_track_ran: true` for a track that has no held-out data — directly contradicting the module's "missing evidence is recorded, never fabricated" invariant. The second blocker is credential exposure: `--dry-run --json` echoes every `SIF_*` value in the stage environment, including `SIF_ANCHOR_API_KEY` and a credentialed `SIF_ANCHOR_API_BASE` URL (reproduced below).

### Critical Issues

### CR-01: `insufficient` personal evidence is treated as a run track, fabricating held-out rejection reasons

**File:** `scripts/four_arm_eval.py:668-672` (affects the block at `676-706`)
**Issue:** `personal_ran` is defined as `personal is not None and status not in (None, "not_run")`. The three statuses the script ever writes are `"not_run"`, `"insufficient"`, and `"ran"`, so this expression is **true for `"insufficient"`**. The subsequent `if personal_ran:` block then descends into absent data (`_personal_heldout_gate` returns `{}`, `_personal_tuning_screen` returns `None`) and appends six meaningless reasons: `personal_heldout_below_101`, `heldout_below_suppress_floor`, `personal_tuning_screen_failed`, `heldout_ci_includes_zero`, `heldout_mean_delta_below_epsilon`, `heldout_not_strictly_above_noise_floor`, while `conditions["personal_track_ran"]` is recorded as `True`. I reproduced this against the committed artifact:

```
reasons ['personal_track_insufficient:no_approved_corpus', 'personal_heldout_below_101',
         'heldout_below_suppress_floor', 'personal_tuning_screen_failed',
         'heldout_ci_includes_zero', 'heldout_mean_delta_below_epsilon',
         'heldout_not_strictly_above_noise_floor']
personal_track_ran condition: True
```

The final `decision`/`evidence_status` still come out `keep-default`/`insufficient` (the fabricated conditions are all `False`, so `adopt`/`sufficient` stay false), which is why the existing test `test_absent_personal_corpus_is_insufficient` (asserts only containment) does not catch it. But `merge_personal` writes these fabricated reasons and condition flags into the authoritative artifact and the generated `27-VERDICT.md`, so any insufficient-evidence run — the common path when no approved corpus exists — records false held-out failures. This violates the module's stated D-01 invariant that missing evidence is recorded, never fabricated.
**Fix:**
```python
status = personal.get("status") if isinstance(personal, Mapping) else None
personal_ran = status == "ran"
conditions[CONDITION_PERSONAL_TRACK_RAN] = personal_ran
if personal is None or status == "not_run":
    reasons.append(REASON_PERSONAL_NOT_RUN)
elif status == "insufficient":
    reasons.append(f"{REASON_PERSONAL_INSUFFICIENT}:{personal.get('reason')}")
elif not personal_ran:
    reasons.append(f"{REASON_PERSONAL_INSUFFICIENT}:{status}")
if personal_ran:
    ...  # held-out block only for real runs
```
Also tighten `test_absent_personal_corpus_is_insufficient` to assert the exact `reasons` tuple (e.g. `list(insufficient.reasons) == ["personal_track_insufficient:no_approved_corpus"]`) and that `conditions["personal_track_ran"] is False`.

### CR-02: `--dry-run --json` prints `SIF_ANCHOR_API_KEY` and credentialed API-base URLs to stdout

**File:** `scripts/four_arm_eval.py:1053-1063` (env filter at `1057-1059`)
**Issue:** The dry-run payload serializes every key of the stage environment that starts with `SIF_`: `{key: value for key, value in command.env.items() if key.startswith("SIF_")}`. The stage environment is `personal_env(os.environ)`, a full copy of the process environment that removes only `harrier_eval.REMOVED_ENV` + model pins. `REMOVED_ENV` removes `SIF_API_KEY` but **not** `SIF_ANCHOR_API_KEY` / `SIF_ANCHOR_API_BASE` (confirmed real settings in `src/sif/config/settings.py:227,236`). Reproduced:

```
SIF_ANCHOR_API_KEY=SUPERSECRET_TEST_VALUE SIF_ANCHOR_API_BASE=https://user:pass@example.test/api \
  .venv/bin/python scripts/four_arm_eval.py --track personal --run-stages \
  --corpus /tmp/nonexistent-corpus --scratch-root /tmp/phase27-dryrun --dry-run --json
# stdout contains: "SIF_ANCHOR_API_KEY": "SUPERSECRET_TEST_VALUE"
#                  "SIF_ANCHOR_API_BASE": "https://user:pass@example.test/api"
```

This is a credential-exposure defect: a dry-run is the natural "show me the plan without spending the budget" command, and its output is routinely pasted into logs, issues, or planning artifacts. It is the one place the runbook prints raw environment values.
**Fix:** Emit only an explicit allowlist of non-secret keys (the pins the runbook actually sets), never an arbitrary `SIF_`-prefixed echo:
```python
SAFE_DRY_RUN_ENV = frozenset(harrier_eval.PINNED_RANKING_ENV)
...
"env": {k: command.env[k] for k in sorted(SAFE_DRY_RUN_ENV) if k in command.env},
```
Add a regression test that seeds `SIF_ANCHOR_API_KEY` and asserts the marker is absent from `--dry-run --json` stdout.

## Warnings

### WR-01: Personal latency contaminates `content_sha256`, contradicting the declared digest exclusions

**File:** `scripts/four_arm_eval.py:282-288` (with `:1791` and `:1976`)
**Issue:** `content_digest` pops only top-level `generated_at`, `environment`, `latency`, and `reproducibility`. But `replay_personal_track` stores a `"latency"` mapping *inside* the personal block (`:1791`), and `build_artifact` copies the whole personal block into `tracks.personal_corpus` (`:1976`). That nested, hardware-dependent timing is therefore part of the digest. Verified against the committed artifact — mutating `tracks.personal_corpus.latency.hybrid.p50_ms` changes `content_digest(...)`, while the block declares `"content_digest_excludes": ["generated_at","environment","latency","reproducibility"]` and `docs/benchmarking.md` says latency is "excluded from its content digest". Consequence: rerunning the personal track over identical evidence yields a different `content_sha256`, so the fingerprint the docs quote (`a672bc864453`) is not a reproducible content identity for the personal artifact. The latency is also duplicated (nested in the block *and* under `latency.personal_corpus`).
**Fix:** Strip the nested latency in `content_digest`, and stop duplicating it in the block:
```python
personal = working.get("tracks", {}).get("personal_corpus")
if isinstance(personal, Mapping):
    personal.pop("latency", None)
```
(or drop the `"latency"` key from the returned personal block entirely, keeping only `artifact["latency"]["personal_corpus"]`). Add a test mirroring `test_latency_fields...`: mutate personal latency, assert the digest is unchanged.

### WR-02: The artifact and generated report still say the personal track has not supplied N ≥ 101 after it ran with N = 114

**File:** `scripts/four_arm_eval.py:1951` (and `build_limitation` at `1922-1934`)
**Issue:** `build_artifact` computes `heldout_n = int(working["queries"]["heldout"])`, i.e. always the committed fixture's 20 held-out queries, and never consults the personal block. The committed artifact therefore contains:

> "The committed bench fixture has 20 held-out queries, below the 101 needed ... until the personal corpus track supplies held-out N >= 101."

while the same artifact's `tracks.personal_corpus.queries.heldout` is `114` and its held-out gate has `n: 114`. The generated `27-VERDICT.md` shows the contradiction directly: line 121 `- Held-out N: 114`, line 167 the stale "until the personal corpus track supplies held-out N >= 101". `docs/benchmarking.md:487` repeats the same stale sentence directly below the personal-track section that reports N=114.
**Fix:** Make the limitation depend on the personal track, e.g. compute from `personal.get("main_pair", {}).get("heldout", {}).get("n")` when the personal status is `"ran"`, or phrase it as a committed-track-only limitation without the "until the personal track supplies" clause. Regenerate the artifact/report and correct `docs/benchmarking.md:487`.

### WR-03: `tracks_agree_in_direction` inspects only the committed track; the docs claim an agreement that does not hold

**File:** `scripts/four_arm_eval.py:708-712` (docs: `docs/benchmarking.md:373`)
**Issue:** `direction_ok = committed_gate.get("mean_delta", 0.0) > 0` and `CONDITION_TRACKS_AGREE_IN_DIRECTION` is set from it; the personal track's direction is never read (the `REASON_DIRECTION_DISAGREEMENT` branch only fires when the *committed* delta is ≤ 0). The name and the docs ("Both tracks agree in direction") promise a two-track comparison that is not implemented. In the committed artifact the condition is recorded `true`, yet the personal held-out main-pair delta is `0.000000` (and the personal tuning delta is `-0.007695`), so the tracks do not agree in direction. The decision is not wrong (adopt independently requires a personal epsilon/CI win), but the artifact's condition and the docs are misleading.
**Fix:** Either implement the comparison the name promises and reconcile the verdict, e.g. `direction_ok = committed_delta > 0 and (personal_delta is None or personal_delta > 0)` — note this would set the real run's condition false and may flip `evidence_status` to `insufficient`, requiring regeneration — or rename the condition to `committed_heldout_positive` and correct `docs/benchmarking.md:373` to stop claiming the personal track agrees.

### WR-04: `redact_paths` does not redact Windows absolute paths, so the T-27-11 redaction control fails on a supported platform

**File:** `scripts/four_arm_eval.py:738-754` (regex at `754`)
**Issue:** The docstring promises "any remaining absolute-path token becomes `[abs-path]`", but the fallback regex is `(?<![\w])/[^\s"']*` — POSIX-only. `Path.home()` replacement covers the home prefix and explicit corpus roots cover their subtrees, but any other absolute Windows path (`C:\Temp\...`, `D:\...`, a UNC `\\server\share\...`, or a Windows scratch/DB path not under home) survives redaction and lands in the committed personal block's `detail`. Windows is a supported platform (the changelog documents the Windows test suite work), and the personal-block detail is exactly the surface the T-27-11 aggregate-only threat mitigation is meant to protect.
**Fix:**
```python
result = re.sub(r"""(?<![\w])(?:[A-Za-z]:[\\/]|\\\\)[^\s"']*""", "[abs-path]", result)
```
Add a test asserting a `C:\...`/`\\server\...` detail is redacted.

### WR-05: The personal stage table cannot resume — `collection add` fails on a reused scratch DB, contradicting the resume docstring

**File:** `scripts/four_arm_eval.py:1391-1413`
**Issue:** `build_personal_commands` always emits `collection add <root> --name phase27-<i>` first. `collection_add` raises `ClickException("Collection 'phase27-1' already exists")` on a duplicate name (`src/sif/cli/commands/collection.py:56-58`), and nothing in `run_personal_track`/`_run_personal_stages` deletes or cleans the scratch DB. Re-running `--track personal --run-stages` with the same `--scratch-root`/`--db` (the default is the fixed `.planning/tmp/phase-27/personal.db`) fails at stage 1 and is recorded as `stage_failed`, then the merge is refused by the overwrite guard. The docstring at `1391-1396` explicitly says "The embed stage omits `--force` so a resumed run continues incrementally", which is not achievable because `collection add` is not idempotent.
**Fix:** Make the collection stage idempotent (skip when `CollectionRepository.exists(name)`, or probe `sif collection show` before adding), or delete/recreate the scratch DB at the start of a fresh run and document that a fresh `--scratch-root` is required instead of claiming resume.

### WR-06: The overwrite guard's identity omits `saved_run_sha256` and `query_set_fingerprint`, so different personal evidence on the same corpus is overwritten without `--force`

**File:** `scripts/four_arm_eval.py:2444-2459`
**Issue:** `artifact_identity` includes decision, evidence status, fixture SHA, personal status/reason, and corpus fingerprint only. Both `saved_run_sha256` and `query_set_fingerprint` are recorded in the personal block, but excluded from identity. A second personal run on the *same corpus fingerprint* but a *different saved run/query set* (which the docs call non-comparable: "the saved query set is the pairing contract, and a changed synthesizer produces a different set") can share the same decision/status/fingerprint and therefore overwrite the recorded evidence silently, defeating the guard's stated purpose of protecting recorded personal evidence from a different identity.
**Fix:** Add the recorded run identity to the tuple, e.g.:
```python
return (..., fingerprint,
        personal.get("saved_run_sha256") if isinstance(personal, Mapping) else None,
        personal.get("query_set_fingerprint") if isinstance(personal, Mapping) else None)
```
and add a test that a different `saved_run_sha256` triggers `--force`.

### WR-07: `--llm-anchor-gguf` is validated only after the full personal stage budget has been spent

**File:** `scripts/four_arm_eval.py:950-954` (check) vs `:1078-1088` (stage call)
**Issue:** The absolute-and-exists check for `--llm-anchor-gguf` lives in `_replay_saved_personal`, which `_run_personal_stages` calls *after* running `collection add`, `index update`, `index embed`, and `eval` (`:1078-1088`). A typo'd relative or missing GGUF path therefore burns the whole (potentially hours-long, `STAGE_TIMEOUT_SECONDS = 6h`) index/embed budget and only then returns `EXIT_REFUSED`. The early path guards (`assert_within_scratch`, `resolve_corpus_roots`) run before the stages; the GGUF check should too.
**Fix:** Validate `llm_anchor_gguf` in `run_personal_track` next to the other path guards (before `scratch_root.mkdir`/`_run_personal_stages`) and return `EXIT_REFUSED` early.

### WR-08: The broad `except ValueError` in the replay maps internal invariant errors to `saved_run_invalid`

**File:** `scripts/four_arm_eval.py:999-1001` (classifier at `865-872`)
**Issue:** `_replay_saved_personal` wraps the entire replay — database open, embedder load, arm construction, `replay_personal_track` — in `except ValueError` and maps any unmatched message to `INSUFFICIENT_SAVED_RUN_INVALID`. `replay_personal_track` and the metric helpers can raise `ValueError` for genuine internal invariants (`noise_gate` length mismatch, `evaluate_known_items` "Expected one evaluation per ...", group-gate length checks). Those bugs are laundered into a legitimate-looking `insufficient` evidence artifact (exit 3) instead of failing loudly, undermining the "never fabricate/never hide" posture.
**Fix:** Narrow the `except ValueError` to the three saved-run/refusal calls (`load_saved_run`, `require_matching_corpus`, `resolve_saved_targets`) and let unexpected `ValueError`s propagate to `main`'s `EXIT_FAIL` mapping; or add a distinct `INSUFFICIENT_INTERNAL_ERROR` that is recorded and still exits non-zero loudly.

### WR-09: The documented committed reproduction command exits 2 on the committed evidence, not the documented exit 3

**File:** `docs/benchmarking.md:501-508` (also `:538-540`)
**Issue:** The "Artifacts and reproduction" block presents `.venv/bin/python scripts/four_arm_eval.py --track committed` as reproduction and says "Exit code 3 ... is the expected outcome for the committed track". On the checked-in tree the artifact already carries a `personal_corpus` block with `status: "ran"`; `write_committed_artifact`'s guard (`scripts/four_arm_eval.py:2481-2489`) sees an existing non-`not_run` personal status and a differing identity (new run's personal status is `not_run`) and refuses with exit 2 before writing. I reproduced this against a temp copy of the committed artifact:

```
exit=2 unchanged=yes
REFUSED: refusing to overwrite anchor-verdict.json: recorded evidence identity differs from this run; pass --force to replace it
```

So the documented reproduction does not regenerate the committed track; it is a no-op refusal. The same command appears as step 7 under "Commands and Reproduction".
**Fix:** Show the reproduction with a fresh `--out-dir` (e.g. `--out-dir /tmp/phase27-repro`), and state that without `--out-dir` the command targets the committed evidence and is refused with exit 2 unless `--force` is passed.

## Info

### IN-01: Stale `--track` help text says the personal track lands in a later plan

**File:** `scripts/four_arm_eval.py:2513-2518`
**Issue:** `--track`'s help reads `"Evidence track to run (personal lands in a later Phase 27 plan)"`, but the personal track is fully implemented and is the verdict track. The CLI surface misdescribes its own capability.
**Fix:** Change to `"Evidence track to run: committed fixture (comparison) or personal corpus (verdict)"`.

### IN-02: Generality without instantiation — the `personal` parameter of `committed_artifact` has no caller

**File:** `scripts/four_arm_eval.py:2016`
**Category:** necessity
**Issue:** `committed_artifact(*, personal: Mapping[str, Any] | None = None)` branches on `personal` to inject a personal block, but the only call site (`main` at `:2657`) and all test call sites (`tests/unit/scripts/test_four_arm_eval.py:146,628,629`) call `committed_artifact()` with no arguments. The real merge path is `merge_personal`. The `personal is not None` arm therefore has no instantiation for the life of the module; it is a phantom generalization (verified by `grep -rn "committed_artifact(" scripts tests src`).
**Fix:** Drop the `personal` parameter (and the `personal_block` branch), or route `merge_personal` through it if that was the intended single construction path.

### IN-03: Docs say the personal gate has "two held-out conditions" but the artifact records three failing

**File:** `docs/benchmarking.md:473`
**Issue:** The paragraph says "the gate's two held-out conditions — 0.01 epsilon and strictly above the floor — fail", but the gate's winner requires three positive conditions (CI excludes zero, epsilon, noise floor) and the artifact's own rejection reasons include `heldout_ci_includes_zero` alongside the epsilon and floor reasons. The prose undercounts the failures it is explaining.
**Fix:** Say "three held-out conditions — the CI excludes zero, the 0.01 epsilon, and the 1/N noise floor — all fail" (the held-out CI is `[0.000000, 0.000000]`).

---

_Reviewed: 2026-12-01T12:14:13Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
