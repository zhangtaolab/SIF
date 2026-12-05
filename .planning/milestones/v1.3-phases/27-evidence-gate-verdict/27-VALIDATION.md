---
phase: "27"
slug: "evidence-gate-verdict"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-11-30"
---

# Phase 27 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. This map was
> reconciled against the written plans and audited on 2026-12-01 (see Audit Findings),
> then re-audited the same day after the review fix `3f594c9c` (see Re-audit), and again
> on 2026-12-02 after the review fix `969f7c07` (see Re-audit (2026-12-02)).

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.3 + pytest-cov 7.1.0 |
| **Config file** | `pyproject.toml` → `[tool.pytest.ini_options]` (`addopts = --cov=src/sif ...`), `[tool.coverage.report] fail_under = 90` |
| **Quick run command** | `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov` |
| **Full suite command** | `.venv/bin/python -m pytest --ignore=tests/unit/inference/test_reranker.py -q` (local form) |
| **Estimated runtime** | ~15 seconds (quick, 70 tests); ~240 seconds (full) |

The local form keeps `--ignore=tests/unit/inference/test_reranker.py` because those tests build
against the real model cache (accepted risk T-19-36). The earlier note that `.venv` lacks `torch`
no longer holds since the 2026-12-01 rebuild. `make test` resolves to a bare `pytest` from the
base interpreter, so it is not used.

---

## Sampling Rate

- **After every task commit:** Run `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov`
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

Task IDs follow the written plans (`27-0N`, task index). Every `-k` command below was re-measured on
2026-12-01 after the review fix. The number in the status column is what it selects; the whole file
passes (70 tests), so each selection passes. The six instrument rows cover all 70 tests of the
file. A few tests belong to two rows: `two_track_direction_disagreement_never_adopts` is both a gate
rule and a verdict rule, and four others pin a behaviour that two tasks share.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 27-01-01 | 01 | 1 | EVL-01, EVL-03, EVL-05 | T-27-01 / T-27-02 | The decision reads only the two main-pair gates; a changed fixture hash is refused before any write; artifacts carry no absolute path | unit (zero model) | `pytest tests/unit/scripts/test_four_arm_eval.py -k "structurally_unadmissible or same_source or refuses_different_track or tampered_fixture" -q --no-cov` | ✅ | ✅ green (4) |
| 27-01-02 | 01 | 1 | EVL-01, EVL-02, EVL-04 | T-27-03 / T-27-04 | Display means come from `math.fsum` and gates from `noise_gate`; rule-anchor costs read zero and never a hit rate | unit (zero model) | `pytest tests/unit/scripts/test_four_arm_eval.py -k "four_arms_evaluate or recall_at_10 or diagnostic_arm_gain_gap or per_language_is_insufficient or latency_fields or missing_sqlite_vec or committed_json" -q --no-cov` | ✅ | ✅ green (7) |
| 27-02-01 | 02 | 2 | EVL-03, EVL-05 | T-27-05 / T-27-06 | Adequacy reads the tuning split only; a failed adequacy spends no four-arm budget; the committed track can never adopt | unit | `pytest tests/unit/scripts/test_four_arm_eval.py -k "tie_rule or adequacy or boundaries or never_adopt or preflight or limitation_text" -q --no-cov` | ✅ | ✅ green (9) |
| 27-02-02 | 02 | 2 | EVL-03, EVL-04, EVL-05 | T-27-07 | A default arm that misses the snapshot fails the run; constants mirror the shipped values; non-finite floats are refused | unit | `pytest tests/unit/scripts/test_four_arm_eval.py -k "reproduces_snapshot or snapshot_mismatch or anchor_route_equals or constants_match or display_means or rerun_has_identical or non_finite" -q --no-cov`; `pytest tests/unit/search/test_bench_snapshot.py -q --no-cov` | ✅ | ✅ green (7 + 15) |
| 27-03-01 | 03 | 3 | EVL-01, EVL-02, EVL-03, EVL-04, EVL-05 | T-27-08 / T-27-09 / T-27-11 | Untrusted saved-run JSON is validated and every failure maps to an insufficient block; a missing or relative GGUF path is refused before the embedder loads | unit | `pytest tests/unit/scripts/test_four_arm_eval.py -k "stage_commands or personal_replay or llm_diagnostic or failed_personal_stage or eval_stage_without or llm_anchor_gguf or unavailable_embedder or unresolved_saved_target or invalid_saved_run or required_languages or small_per_leg or ran_llm_diagnostic" -q --no-cov` | ✅ | ✅ green (16) |
| 27-03-02 | 03 | 3 | EVL-01, EVL-03, EVL-05 | T-27-09 / T-27-10 / T-27-12 | Paths outside the scratch root and merges without a same-instrument artifact are refused; failure details are redacted; absent evidence stays `keep-default`; the dry run prints only the four pinned ranking keys and never credentials; the ninth condition reads the committed held-out delta | unit | `pytest tests/unit/scripts/test_four_arm_eval.py -k "absent_personal or disagreement or merge or never_clobber or dry_run or prints_exactly_the_pinned_ranking_keys or committed_heldout_positive or every_condition or refusals_exit_two or stage_oserror or redacts or renders_the_personal_block or json_prints_one_machine_summary_after" -q --no-cov` | ✅ | ✅ green (18) |
| 27-06-01 | 06 | 4 | EVL-01, EVL-02, EVL-03, EVL-04, EVL-05 | T-27-13 / T-27-SC | Two independent runs share one content digest; the committed block's measured values are pinned; the content digest excludes the nested personal latency, so a replay is digest-stable | unit + shell gates | `pytest tests/unit/scripts/test_four_arm_eval.py -k "rerun_has_identical or latency_never_enters or structurally_unadmissible" -q --no-cov`; plan verify lines 108-116, re-run 2026-12-01 (adequacy values, two-run digest, instrument hash) | ✅ | ✅ green (3 + gates) |
| 27-04-01 | 04 | 5 | EVL-01, EVL-03, EVL-05 | T-27-14 / T-27-15 | Hard human gate: nothing runs on a personal corpus without an explicit operator choice | human gate + probes | probes at `27-04-PLAN.md` lines 119-124, run before dispatch on 2026-12-01 | n/a | ✅ answered (option A) |
| 27-04-02 | 04 | 5 | EVL-01, EVL-03, EVL-04, EVL-05 | T-27-15 / T-27-16 | A committed re-run never clobbers recorded personal evidence; the merge carries the committed diagnostics | shell assert + unit | `pytest tests/unit/scripts/test_four_arm_eval.py -k "never_clobbers or carries_the_committed" -q --no-cov`; plan verify line 155 (read-only), re-run 2026-12-01 | ✅ | ✅ green (2 + gate) |
| 27-05-01 | 05 | 6 | EVL-01 to EVL-05 (ROADMAP SC4) | T-27-18 | Doc numbers come from the artifact and cite its content digest | docs tests + shell gates | `pytest tests/test_docs.py -q --no-cov`; both docs generators, re-run 2026-12-01 with zero diff; the artifact assert at `27-05-PLAN.md` line 169, re-run 2026-12-01 (exit 0) | ✅ | ✅ green |
| 27-05-02 | 05 | 6 | — | T-27-17 / T-27-SC | Product code, dependencies, MCP paths and fixtures are unchanged | shell gates | the three zero-diff commands, re-run 2026-12-01 (all empty); `pytest tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py -q --no-cov` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

Not re-run in this audit, on purpose: the two plan commands that invoke the instrument on its
default output path (`27-04-PLAN.md` line 158, which must exit 2 at the overwrite guard). The
guard they exercise is pinned by `test_committed_rerun_never_clobbers_personal_block` and
`test_overwrite_guard_refuses_different_track`.

---

## Wave 0 Requirements

- [x] `tests/unit/scripts/test_four_arm_eval.py` — landed with plan `27-01`; extended by `27-02`, `27-03`, quick tasks `261201-gag` and `261201-sf4` the two Nyquist audits and review fix round 3 (30 → 70 tests)
- [x] `tests/unit/scripts/__init__.py` — exists; the spec-loading pattern from `test_chunk_sweep.py` is reused
- [x] No new shared fixture: `tests.support.bench.build_bench_db` + `ConceptEmbedder` remain the substrate
- [x] Framework install: none

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Personal-corpus replay through the real file-DB path with the real embedder (`_replay_saved_personal` success branch) | EVL-01, EVL-03, EVL-04, EVL-05 | Needs the operator-approved corpus and a real embedder | Ran as option A on 2026-12-01 and re-run in full on 2026-12-04 (the instrument changed, and the 2026-12-01 scratch DB and saved run were gone): `tracks.personal_corpus.status: ran`, held-out N=105 (the 2026-12-01 run measured N=114), label `ScholarCopilot-Dev`, fingerprint `3a54adb528b4d8bc`. Verdict unchanged (`keep-default` / `sufficient`). Every branch around it (stage plan, replay, merge, verdict, all failure paths) is unit-tested with injected doubles. |
| Operator check that the personal block names the corpus they approved (`27-04` Task 2) | EVL-01 | Only the operator knows which corpus they approved | Open human check. Read the `Personal corpus track` section of `27-VERDICT.md` and confirm the label. Carried to UAT. |
| Specific p50/p95 latency values | EVL-04 | Non-deterministic by design; recorded, never asserted | Block shape, non-negativity and exclusion from the content digest are tested (`test_latency_fields_are_present_and_non_negative`, `test_committed_rerun_has_identical_content_digest`, `test_personal_latency_never_enters_the_content_digest`). |

*Every requirement has automated verification; these rows are real-environment and human checks that supplement it.*

---

## Audit Findings (2026-12-01)

**Method.** The planner's seed map was provisional (task IDs and rows followed the researcher's
decomposition, every row `⬜ pending`). It was rebuilt from the written plans, then each behaviour
was checked against what the instrument's tests actually execute: line and branch coverage of
`scripts/four_arm_eval.py`, followed by read-only probes of every unexecuted branch.

**Result.** Before the audit the 30 tests executed 87% of the instrument's lines and no test at
all ran on several guards the verdict depends on. 22 behaviours had no test that could fail. The
operator chose "Fix all gaps"; two passes of `gsd-nyquist-auditor` added 25 tests, with no
implementation change.

| Pass | Gaps | Tests added | Lines executed | Missed branches |
|------|------|-------------|----------------|-----------------|
| before | — | — | 87% | 38 |
| after pass 1 | 17 | 20 | 96% | 13 |
| after pass 2 | 5 | 5 | 97% | 8 |

**Pass 1 (17 gaps, 20 tests).** Failed tuning adequacy skips the four-arm budget (2 tests); default-arm
snapshot mismatch fails the run; tampered fixture refused before any write; non-finite floats refused
and negative zero normalized; missing sqlite-vec fails clearly; failed personal stage and an eval
payload without `run_path` recorded as insufficient (2 tests); relative or missing GGUF path refused
before the embedder loads; unavailable embedder recorded; unresolved saved target and invalid saved
run recorded with their reasons (2 tests); insufficient details redacted; three personal-track
refusals exit 2; merge without a committed artifact refused; stage `OSError` exits 1; the report
renders the personal block's rows; LLM fallback reasons tallied; `--require-language` reaches the
eval command; `--json` prints one machine summary.

**Pass 2 (5 gaps, 5 tests).** Found by re-measuring after pass 1: an artifact with no committed
block is refused on merge; `--json` prints one summary after a personal stage run; a per-leg group
under 10 queries is named in `insufficient_groups`; the report renders an LLM arm that ran; the
limitation text at and above N=101.

**Mutation proof.** 33 source-level mutants of `scripts/four_arm_eval.py`, applied in memory (the
file on disk was never edited), each run against the whole test file: 28 for pass 1 and 5 for pass
2. All 33 were killed, each only by new tests (one by two of them). Under every mutant all 30
pre-existing tests stayed green, which is what shows the gaps were real. None survived, none
errored, and the run guard against writes inside the repository never tripped. The runner and its
log were kept in scratch and are not committed; the mutant list is in the table below.

| Mutant disables | Killed only by |
|-----------------|----------------|
| adequacy guard in `run_committed_track` | `test_failed_tuning_adequacy_skips_the_four_arm_budget` |
| preflight exit code on failed adequacy | `test_failed_tuning_adequacy_preflight_exits_three` |
| snapshot-mismatch guard | `test_default_arm_snapshot_mismatch_fails_the_run` |
| fixture-hash guard | `test_tampered_fixture_is_refused_before_any_write` |
| non-finite refusal; negative-zero normalization | `test_non_finite_floats_are_refused_and_negative_zero_is_normalized` |
| sqlite-vec guard | `test_missing_sqlite_vec_fails_clearly` |
| non-zero stage exit; `KeyError` no longer caught | `test_failed_personal_stage_is_recorded_as_insufficient`; `test_eval_stage_without_run_path_is_recorded_as_insufficient` |
| GGUF path guard | `test_llm_anchor_gguf_must_be_an_existing_absolute_path` |
| `no_embedder` reason | `test_unavailable_embedder_is_recorded_as_insufficient` |
| target classifier; `ValueError` reason | `test_unresolved_saved_target_is_recorded_with_its_reason`; `test_invalid_saved_run_is_recorded_with_its_reason` |
| corpus-root loop; home replacement in `redact_paths` | `test_insufficient_detail_redacts_home_roots_and_absolute_paths` |
| unknown-reason guard, scratch-path guard, no-mode refusal (function and CLI) | `test_personal_track_refusals_exit_two` |
| missing-artifact guard; missing committed block | `test_personal_merge_without_a_committed_artifact_is_refused`; `test_personal_merge_refuses_an_artifact_without_a_committed_track` |
| `OSError` → exit 1 mapping | `test_personal_stage_oserror_exits_one` |
| report loops for per-leg, per-language, per-leg × per-language, costs | `test_report_renders_the_personal_block_gate_rows` |
| LLM-arm report block | `test_report_renders_a_ran_llm_diagnostic_arm` |
| fallback tally | `test_llm_diagnostic_arm_tallies_fallback_reasons` |
| `--require-language` loop | `test_required_languages_reach_the_eval_stage_command` |
| `--json` summary (committed; personal stage) | `test_committed_json_prints_one_machine_summary`; `test_personal_json_prints_one_machine_summary_after_a_failed_stage` |
| `leg=` group naming | `test_small_per_leg_group_is_named_in_insufficient_groups` |
| limitation floor | `test_limitation_text_names_both_sides_of_the_heldout_floor` |

**Four brief values were wrong and corrected by the auditor** (the tests assert the real
behaviour): `round_floats` keeps tuples; the stage-failure `detail` is a string, not a dict; the
eval-without-`run_path` `detail` is a string too, and its runner stub must answer all four
stages; and the redaction regex consumes the semicolon after an absolute path.

**Gates on the final tree (2026-12-01).** `ruff check src tests` and `ruff format --check src tests`
clean. Full suite in the local form: 3436 passed, 1 skipped at 94.17% coverage (the phase's
earlier record was 3411 passed; the 25 new tests account for the difference). The committed
evidence under `bench/` was byte-identical before and after the audit.

**Still never executed (the remaining 3%).** Import fallbacks and the `__main__` guard; two
defensive branches that cannot be reached with the current stage table or fixture (the
`saved_path is None` arm, `arm_summary` with zero evaluations); formatting defaults for `None`
cells and default report paths; the real-embedder replay path (first manual row above); the
corrupt-artifact branch (observation 3 below); and, since the review fix, the guard in
`content_digest` for a `tracks.personal_corpus` that is not a mapping (see Re-audit).

**Observations, not test gaps (passed to the security record and the code review).**

1. `--json` prints nothing on the `--insufficient-reason` path although its help text promises a
   machine-readable summary. The other personal-track paths do print one, and two tests now pin
   that. The instrument was final for Phase 27, so this was not changed.
2. The `detail` of an `insufficient` block is a stringified Python dict for stage failures, and it
   can keep a relative document path from the personal corpus after `redact_paths` has removed the
   home directory, corpus roots and absolute paths. The committed evidence is unaffected because its
   personal block is `ran`.
3. `_existing_artifact` treats an unreadable or non-mapping artifact file as absent, so the
   overwrite guard does not run for it. Left without a test on purpose: whether that is the wanted
   behaviour is an owner decision, and a test would fix it.
4. A corpus root reached through a symlinked directory (macOS `/tmp`) is redacted by the generic
   absolute-path rule instead of being replaced by its basename, because `redact_paths`
   substitutes only the resolved form. Nothing leaks either way.

### Re-audit (2026-12-01, after the review fix)

**Why.** Quick task `261201-sf4` (`3f594c9c`) changed five behaviours in the instrument after the
audit above and added three tests, so the map and the mutation evidence were measured again.

**Method.** The fix diff was read hunk by hunk, and every behaviour it introduced was turned into
source-level mutants, applied in memory as before. The whole pre-fix source was run as well. Line
and branch coverage was re-measured, and every test was routed through the map's `-k` rows.

**Result.** One behaviour had no test that could fail; it has one now. The map had lost two tests.

| Check | Before the re-audit | After |
|-------|---------------------|-------|
| Tests in the file | 58 | 59 |
| Lines of the instrument executed | 97% (925 of 947) | the same 925 of 947 |
| Fix mutants killed | 10 of 13 | 12 of 13 |
| Tests selected by at least one map row | 56 of 58 | 59 of 59 |

**The gap.** The CR-02 fix has two layers. One removes the anchor credentials from the stage
environment, and `test_personal_dry_run_never_echoes_credentials` kills its mutant. The other is
the allowlist: the dry run prints only the four pinned ranking keys. Two mutants of that line
survived the whole file, one that prints every `SIF_*` key of the stage environment and one that
prints none. The stage environment is built from the whole `os.environ`, and 42 `SIF_*` settings
reach it unremoved (none credential-like by name), so the first survivor was a real difference.
The existing test plants only the three variables that the first layer removes. The older
`test_personal_dry_run_invokes_no_subprocess` checks only that printed keys start with `SIF_`,
which an empty dictionary also satisfies.

**Fix.** One test, `test_personal_dry_run_prints_exactly_the_pinned_ranking_keys` (row 27-03-02):
a planted unlisted `SIF_*` variable is not echoed, the four stages keep their order, and every
stage's printed `env` equals the four pinned ranking keys. No implementation change.

| Mutant disables | Killed only by |
|-----------------|----------------|
| removal of the anchor credentials from the stage environment | `test_personal_dry_run_never_echoes_credentials` |
| the dry-run allowlist: every `SIF_*` key printed; no key printed | `test_personal_dry_run_prints_exactly_the_pinned_ranking_keys` |
| the `ran` rule, so an `insufficient` block counts as a run (the CR-01 defect) | `test_absent_personal_corpus_is_insufficient`; `test_failed_personal_stage_is_recorded_as_insufficient` |
| the reason for an unknown personal status (none recorded; wrong prefix) | `test_absent_personal_corpus_is_insufficient` |
| the nested personal latency in `content_digest` (kept; `reason` stripped instead) | `test_personal_latency_never_enters_the_content_digest` |
| `committed_heldout_positive` (renamed back; always true; always false; reads the personal track) | the rename by 34 tests; the others by `test_two_track_direction_disagreement_never_adopts`, `test_adopt_requires_every_condition`, `test_committed_heldout_positive_is_the_recorded_condition` |

The whole pre-fix source fails six tests on the current file: the five the fix record names and
the new one. Under every mutant the write guard against paths inside the repository stayed
quiet, and the instrument on disk was not edited.

**Map.** Two fix tests were selected by no row. They are routed now:
`test_personal_latency_never_enters_the_content_digest` to 27-06-01 and
`test_committed_heldout_positive_is_the_recorded_condition` to 27-03-02.

**One survivor, left without a test.** Removing the `isinstance` guard that the fix added to
`content_digest`, for an artifact without a personal block, kills nothing. The instrument's only
artifact writer always stores that block as a dictionary, so the arm cannot be reached from
anything it writes. It is listed with the other defensive arms above.

**Gates on the re-audited tree.** `ruff check src tests scripts` and `ruff format --check src tests
scripts` are clean. The instrument's battery is 59 passed in about 15 seconds. The full suite in the
local form is 3440 passed, 1 skipped at 94.17% coverage (237 seconds). The committed evidence under
`bench/` is untouched.

### Re-audit (2026-12-02, after review fixes round 2)

**Why.** Quick task `261201-x11` (`969f7c07`) closed review findings WR-02 and IN-03. The
below-floor `build_limitation` text now speaks for the committed track only
(`scripts/four_arm_eval.py:1942-1952`, one line shorter than the audited version), the test that
pins it was changed first, and the docs sentence names the three failing held-out conditions. The
fix also regenerated the committed evidence with the changed instrument.

**Method.** The fix hunk and its test change were read. The pre-fix `build_limitation` was restored
in memory as a module attribute (the file on disk was never edited) and the changed test was run
against it. Line coverage of the instrument was re-measured, and every map `-k` row was re-checked
against the 59-test file; the changed test keeps its name, so its 27-02-01 row still selects it.

**Result.** No gap. The changed behaviour has a test that fails without it: with the pre-fix text,
`test_limitation_text_names_both_sides_of_the_heldout_floor` fails at
`assert four_arm_eval.build_limitation(20) == below`, and the test now also asserts that no
limitation output mentions the personal track.

| Check | After the 2026-12-01 re-audit | After `969f7c07` |
|-------|-------------------------------|------------------|
| Tests in the file | 59 | 59 |
| Lines of the instrument executed | 925 of 947 (98%) | 925 of 947 (98%) |
| Pre-fix `build_limitation` mutant | — | killed by the changed test |
| Tests selected by at least one map row | 59 of 59 | 59 of 59 |

**Digests re-checked.** `scripts/four_arm_eval.py` SHA-256 `261fb0575682…` equals the artifact's
`reproducibility.instrument_sha256`; the merged artifact's `content_sha256` is `bbb3f31b6328…`, and
`docs/benchmarking.md:497` cites both prefixes. The committed artifact's `limitation` string is the
new committed-track-only text.

**IN-03 is documentation only.** No measured number changed; the three failing held-out conditions
named in `docs/benchmarking.md` were cross-read against the artifact's committed gate block. Docs
prose has no runtime behaviour to pin; the 27-05-01 row's docs gates remain its coverage.

**Gates on the re-audited tree.** The instrument's battery is 59 passed in about 17 seconds (Python
3.10 `.venv`). The full suite was not re-run in this audit; the phase verifier runs it.

---

### Re-audit (2026-12-04, after review fix round 3 and the evidence regeneration)

The instrument changed again in `0808f59d..6120a261` (9 warning findings, 11 new tests), and the
evidence was regenerated with it the same day. Every row of the map above was re-measured on the
current tree with `.venv/bin/python -m pytest … -q --no-cov` (Python 3.13, `.venv` restored to the
lock file: sentence-transformers 5.4.1, transformers 5.5.4, modelscope 1.39.1, torch 2.15.0):

| Row | Selection | Measured |
|---|---|---|
| 27-01-01 | decision / fixture / artifact identity | 4 passed |
| 27-01-02 | means, costs, per-language, latency fields | 7 passed |
| 27-02-01 | tie rule, adequacy, boundaries, preflight | 9 passed |
| 27-02-02 | snapshot proof, constants, determinism | 7 passed + `test_bench_snapshot.py` 15 passed |
| 27-03-01 | stage commands, replay refusals, GGUF guard | 16 passed (was 15) |
| 27-03-02 | paths, merge, redaction, dry run, verdict branches | 18 passed (was 17) |
| 27-06-01 | determinism and digest stability | 3 passed |
| 27-04-02 | never-clobber and diagnostics carry-through | 2 passed |
| 27-05-01 | `tests/test_docs.py` | 23 passed |
| 27-05-02 | MCP contract tests | 13 passed |

Whole file: 70 tests pass (59 before the fix). The two counts that grew are the rows the new tests
land in: WR-04's Windows/UNC redaction test is selected by `redacts`, and the WR-05/WR-06 resume and
identity tests by the 27-03 selections. The shell gates were re-run too: both docs generators leave
the generator-owned files unchanged, the nine-path MCP command against `v1.2.5` is empty,
`tests/fixtures/bench` against `7e11372e` is empty, and the product zero-change gate is now measured
at the phase boundary (`8babd7a1..51529ce6^`) because the owner's 1.3.x releases afterwards changed
`src/` legitimately. `docs/benchmarking.md` cites the regenerated digests (`e23c048e6863` /
`8bf3874120`).

The manual-only rows stay manual-only for the same reasons. The personal-corpus row's measured
values moved with the corpus (held-out N 114 → 105, fingerprint `ac774aa32bb394d2` →
`3a54adb528b4d8bc`); its verdict did not. No new gap was found: `nyquist_compliant` stays `true`.

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 60s (quick run: 70 passed in about 15 s)
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-12-01 — COMPLIANT; re-audited 2026-12-01 and 2026-12-02 after the review fixes; re-audited 2026-12-04 after review fix round 3 and the evidence regeneration — COMPLIANT

## Validation Audit 2026-12-01

| Metric | Count |
|---|---|
| Gaps found | 22 |
| Resolved | 22 |
| Escalated | 0 |
| Tasks | 11 |
| Tests added | 25 |

## Validation Audit 2026-12-01

| Metric | Count |
|---|---|
| Gaps found | 1 |
| Resolved | 1 |
| Escalated | 0 |
| Tasks | 11 |
| Tests added | 1 |

## Validation Audit 2026-12-02

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
