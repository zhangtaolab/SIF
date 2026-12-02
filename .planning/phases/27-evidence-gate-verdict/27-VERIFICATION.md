---
phase: 27-evidence-gate-verdict
verified: 2026-12-02T01:33:35Z
status: passed
score: 12/12 must-haves verified
covered_files:
  - ".planning/phases/27-evidence-gate-verdict/27-01-PLAN.md"
  - ".planning/phases/27-evidence-gate-verdict/27-01-SUMMARY.md"
  - ".planning/phases/27-evidence-gate-verdict/27-02-PLAN.md"
  - ".planning/phases/27-evidence-gate-verdict/27-02-SUMMARY.md"
  - ".planning/phases/27-evidence-gate-verdict/27-03-PLAN.md"
  - ".planning/phases/27-evidence-gate-verdict/27-03-SUMMARY.md"
  - ".planning/phases/27-evidence-gate-verdict/27-04-PLAN.md"
  - ".planning/phases/27-evidence-gate-verdict/27-04-SUMMARY.md"
  - ".planning/phases/27-evidence-gate-verdict/27-05-PLAN.md"
  - ".planning/phases/27-evidence-gate-verdict/27-05-SUMMARY.md"
  - ".planning/phases/27-evidence-gate-verdict/27-06-PLAN.md"
  - ".planning/phases/27-evidence-gate-verdict/27-06-SUMMARY.md"
  - ".planning/phases/27-evidence-gate-verdict/27-VERDICT.md"
  - ".planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json"
  - ".planning/phases/27-evidence-gate-verdict/bench/four-arm-delta.csv"
  - "docs/benchmarking.md"
  - "docs/changelog.md"
  - "docs/search-algorithms.md"
  - "scripts/four_arm_eval.py"
  - "tests/unit/scripts/test_four_arm_eval.py"
covered_digest: "v4:sha256:95c39bfbcd4c57f4a97aa2eb3494160ed7a755f08b4c8892c33d7cad057d8970"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 11/11
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 27: Evidence Gate & Verdict Verification Report

**Phase Goal:** 用四臂评测 + 配对 bootstrap + held-out 门禁产出 adopt/keep-default verdict；`keep-default` 是有效交付。
**Verified:** 2026-12-02T01:33:35Z
**Status:** passed
**Re-verification:** Yes — regeneration after covered-file drift. The prior 27-VERIFICATION.md was routed `stale` because quick task 261201-x11 (`969f7c07`, review findings WR-02 + IN-03) changed five covered files (`27-04-SUMMARY.md`, `27-06-SUMMARY.md`, `docs/benchmarking.md`, `scripts/four_arm_eval.py`, `tests/unit/scripts/test_four_arm_eval.py`) and regenerated the evidence after the prior verifier ran. There were no gaps to close; every truth was re-checked against the current tree.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `lex` / `anchor` / `hybrid` / `hybrid+anchor` plus the `vec+anchor` diagnostic arm are evaluated by one evaluator on the same frozen fixture via `search_fn` injection; only `SearchOptions`/prefixes differ, and the personal track's literal mode is equivalent to the shipped prefix route (EVL-01; ROADMAP SC1) | ✓ VERIFIED | `scripts/four_arm_eval.py:338-377` hoists one `SearchPipeline` per arm and injects five closures; `evaluate_arm` (`:312-322`) uses `SearchEvaluator.evaluate_per_query`; anchors enter only via `replace(options, anchor_terms=...)`. Artifact `tracks.committed_fixture.arms.{tuning,heldout}` has exactly the five arms. `test_committed_four_arms_evaluate_on_frozen_fixture` and `test_anchor_route_equals_literal_anchor_terms` pass in the 59-test file. |
| 2 | Every arm/split reports nDCG@10, Recall@10 and Hit@10; Recall@10's denominator counts only grades > 0 (EVL-02; SC1) | ✓ VERIFIED | `build_rows`/`arm_summary` (`:1138-1198`) compute `total_relevant = sum(1 for grade in item.grades.values() if grade > 0)` and `recall_at_k(...)`. Artifact held-out means: nDCG@10 lex 0.75 / anchor 0.791699562 / hybrid 0.812015899 / hybrid+anchor 0.848562362 / vec+anchor 0.664290155; Recall@10 0.75 / 0.8 / 0.825 / 0.875 / 0.725; Hit@10 0.75 / 0.8 / 0.85 / 0.9 / 0.85. `test_recall_at_10_uses_positive_grade_denominator` passes. |
| 3 | The `vec+anchor` gain gap (absolute, relative, paired gate) is reported per split, marked diagnostic, enters no decision, and the arm is inert on the vector leg (EVL-02; SC1 / ANC-02) | ✓ VERIFIED | `_gain_gap` (`:1245+`) emits `absolute`, `relative`, `gate`, `hybrid_to_hybrid_anchor_delta`, `role=diagnostic`, `enters_decision=false`. Artifact `diagnostics.vec_anchor_gain_gap`: tuning absolute 0.142253864, held-out absolute 0.184272207, relative 0.184753 / 0.277397, gate mean_delta 0.18427215. The 27-04 merge-path defect that had dropped this block is fixed (`merge_personal` carries the top-level diagnostics through, `:867-874`; `test_personal_merge_carries_the_committed_diagnostics_unchanged` passes). `test_diagnostic_arm_gain_gap` passes. |
| 4 | Paired delta, 10,000 seed-0 bootstrap 95% CI, N, `1/N` noise floor and helped/hurt/unchanged all come from the shipped `noise_gate`, with no rewritten gate arithmetic (EVL-03; SC2) | ✓ VERIFIED | `gate()` (`:380-389`) returns `noise_gate(...).to_dict()`; `BOOTSTRAP_RESAMPLES=10_000`, `BOOTSTRAP_SEED=0` (`:77-78`). Artifact committed held-out main pair: n=20, mean_delta 0.04169955, CI [0.0, 0.12509865], floor 0.05, helped 1 / hurt 0 / unchanged 19, winner false. `test_gate_boundaries_at_n_100_and_n_101` passes. |
| 5 | Per-leg × per-language, p50/p95 latency, generator calls and cache-hit rate are reported; weak groups are named rather than zeroed and absent data is not invented (EVL-04; SC2) | ✓ VERIFIED | Committed `per_leg` groups by `category` (four gates, held-out N=5, all `sufficient=false`); committed `per_language.status=insufficient` ("fixture has no language field"); personal `per_leg` title/body, `per_language` en, `per_leg_language` title/body × en, `groups` and `insufficient_groups` naming `leg=body/language=en/length=medium`. Top-level `latency` is `reproducible=false` with per-arm p50/p95/samples/cold-start. Costs for every rules arm: `backend=rules`, `generator_calls=0`, `cache_hits=0`, `cache_hit_rate=None`. `test_per_language_is_insufficient_and_costs_are_zero`, `test_latency_fields_are_present_and_non_negative`, `test_small_per_leg_group_is_named_in_insufficient_groups` pass. |
| 6 | Tuning adequacy runs first and tuning-only; tuning ranking uses the strict 6-place epsilon boundary and only screens; held-out decides; the committed track can never adopt; gate boundaries are reproducible (EVL-03/04/05; SC2/SC3) | ✓ VERIFIED | `run_committed_track` (`:1863-1869`) enforces fixture hash → DB → `tuning_adequacy` → four arms; `tuning_adequacy` (`:427+`) builds only the tuning evaluator. Fresh preflight: exit 0, `passed=true`, n=36, mean_delta 0.1272458611111111, helped 6 / hurt 0 / unchanged 30, `heldout_read=false`, Phase 25 reference 0.130203 recorded as a different mechanism. Artifact `tuning_ranking`: hybrid+anchor first (tie group only it), candidate `anchor` rank 2 among all arms / rank 1 among promotable, screen passed. Committed block `admissible_for_adopt=false`, `diagnostic_only=true`. `test_tuning_adequacy_matches_the_phase_26_signal`, `test_tuning_preflight_never_evaluates_heldout`, `test_tuning_rank_tie_rule_is_strict_at_epsilon`, `test_committed_track_can_never_adopt` pass. |
| 7 | The default hybrid arm reproduces `tests/fixtures/bench/heldout_defaults.json` at 1e-9, and a mismatch fails the run rather than continuing (D-13; SC3) | ✓ VERIFIED | `default_proof` (`:1292+`); `run_committed_track` raises `ValueError` when `matches` is false (`:1877-1882`). Artifact `default_proof.matches=true`, hybrid held-out nDCG@10 0.812015899, Hit@10 0.85, baseline path the snapshot; a fresh committed run reproduced the same block. `test_default_hybrid_arm_reproduces_snapshot` and `test_default_arm_snapshot_mismatch_fails_the_run` pass. |
| 8 | The verdict is `keep-default` / evidence `sufficient`, `adopt` requires every condition (adequacy, personal ran, N≥101, gate sufficient, tuning screen, CI excludes 0, mean delta ≥0.01, strictly above 1/N, committed direction positive), reasons are named, and `defaults_changed=false` (EVL-05; SC3) | ✓ VERIFIED | `decide_anchor_default` (`:648-752`) implements the nine conditions and never reads a committed winner. Artifact: decision `keep-default`, evidence_status `sufficient`, defaults_changed false, reasons `[personal_tuning_screen_failed, heldout_ci_includes_zero, heldout_mean_delta_below_epsilon, heldout_not_strictly_above_noise_floor]`; the condition block records exactly those four false conditions. `test_adopt_requires_every_condition`, `test_two_track_direction_disagreement_never_adopts`, `test_committed_heldout_positive_is_the_recorded_condition` pass. |
| 9 | The personal verdict track ran (option A) at held-out N=114; the insufficient path exists and absent evidence never becomes a verdict; personal blocks are aggregate-only and the optional LLM arm never enters the decision (EVL-01/05; D-01/D-04/D-05) | ✓ VERIFIED | Artifact `tracks.personal_corpus.status=ran`, label `ScholarCopilot-Dev`, fingerprint `ac774aa32bb394d2`, documents 5341, queries tuning 83 / heldout 114, verdict keep-default / sufficient; `llm_generator_arm.status=not_run`, `enters_decision=false`. `insufficient_personal_block` and `--insufficient-reason` exist; `test_absent_personal_corpus_is_insufficient`, `test_personal_replay_grades_by_document_id`, `test_personal_replay_refuses_a_corpus_fingerprint_mismatch`, `test_personal_replay_is_aggregate_only`, `test_personal_llm_diagnostic_arm_is_labelled_and_isolated` pass. An absolute-path scan over all three artifacts finds no `/Users/` or `/home/`. |
| 10 | Three same-source artifacts exist (JSON authoritative, CSV/report derived), reruns share `content_sha256` and CSV bytes, `instrument_sha256` equals the current script, default locations are honored, and the overwrite/merge guards protect recorded personal evidence (EVL-01/03/05; D-14) | ✓ VERIFIED | `write_committed_artifact` (`:2492-2515`) writes the JSON atomically, then the CSV from `artifact["tracks"]["committed_fixture"]["rows"]`, then the report from the same artifact; `artifact_paths` (`:2050`) is the single resolver (default: JSON+CSV under `bench/`, report at `<phase dir>/27-VERDICT.md`; no `bench/27-VERDICT.md`). Two fresh `--out-dir` runs: exit 3/3, identical `content_sha256 f613c5f2b514…`, byte-identical CSV, and their `tracks.committed_fixture` + `diagnostics` blocks equal the committed artifact's; the committed CSV is byte-identical. The committed artifact's `instrument_sha256` `261fb0575682…` equals `sha256(scripts/four_arm_eval.py)`, and recomputing `content_digest` over the committed artifact equals its recorded `content_sha256 bbb3f31b6328…`. `merge_personal` (`:828-879`) requires the same instrument hash. `test_artifact_and_csv_are_same_source`, `test_overwrite_guard_refuses_different_track`, `test_committed_rerun_never_clobbers_personal_block`, `test_personal_merge_requires_matching_instrument`, `test_personal_latency_never_enters_the_content_digest`, `test_committed_rerun_has_identical_content_digest` pass. |
| 11 | Docs state the paper numbers are not transferable and record the LFM Open License v1.0 constraint; every documented number traces to the artifact; Evidence Table, reproduction commands, search-algorithms status, changelog, PROJECT.md Key Decision and validation records are updated (EVL-01..05; SC4) | ✓ VERIFIED | `docs/benchmarking.md:365-505` has the `Anchor Four-Arm Evidence Gate (Phase 27)` section: decision + four verbatim reasons (`:367`), four-arm/gate/gain-gap/per-leg/per-language/costs/latency/tuning/default-proof/personal tables, limitation, the verbatim non-transferable paper-numbers sentence (`:491`), LFM License §5 USD 10m + NOTICE sentence (`:493`), artifact `content_sha256` prefix `bbb3f31b6328` and instrument `261fb0575682` (`:497`), reproduction block (`:500-508`); Evidence Table row (`:565`). `docs/search-algorithms.md:359-363` states `keep-default` / `sufficient` and points at `docs/benchmarking.md`; the future-tense phrase is gone (0 matches). `docs/changelog.md:23` has the runbook/verdict entry. `.planning/PROJECT.md` has exactly one `Phase 27 verdict` Key Decision row (`:233`). `pytest tests/test_docs.py` 23 passed; the docs section cites the current digest and the IN-03 sentence correctly names the three failing held-out conditions. |
| 12 | No product/default change: `src/`, `pyproject.toml`, `uv.lock` zero-diff; bench fixtures zero-diff; 9 MCP frozen paths zero-diff; default path still does not import the anchor module; the full quality gate is green (SC3; EVL-05) | ✓ VERIFIED | `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock src` → 0; `7e11372e..HEAD -- tests/fixtures/bench` → 0; the 9 MCP frozen paths vs `v1.2.5` → 0; `git status --porcelain -- src pyproject.toml uv.lock tests/fixtures scripts tests/unit/scripts docs` empty. `tests/unit/search/test_anchor_injection.py` 14 passed. MCP contract tests + docs + bench snapshot: 51 passed (13 MCP contract tests inside). Orchestrator's full-suite run this session: 3485 passed, 1 skipped, 95.16% coverage. |

**Score:** 12/12 truths verified (0 present, behavior-unverified). The 54 individual plan-frontmatter truths are consolidated into these 12 rows; every ROADMAP SC1–SC4 and every distinct plan must-have theme is covered by at least one row.

### Deferred Items

None — no failed must-have is scheduled to a later milestone phase. (`ANC-F1` / `ANC-F3` are v1.4 work contingent on a future adopt verdict; they are not gaps in this phase's `keep-default` delivery.)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `scripts/four_arm_eval.py` | four-arm evidence runbook, gate semantics, personal track, same-source writers | ✓ VERIFIED | 2690 lines; all key functions present (`tuning_adequacy`, `default_proof`, `replay_personal_track`, `decide_anchor_default`, `merge_personal`, `artifact_paths`, `write_committed_artifact`, `render_report`); stdlib-only at import; wired to `sif` modules. |
| `tests/unit/scripts/test_four_arm_eval.py` | gate/boundary/proof/personal/merge tests | ✓ VERIFIED | 59 tests, all pass in 13.87s; no skips; the named Wave-0 tests and the WR-02 limitation regression test are present. |
| `bench/anchor-verdict.json` | authoritative evidence | ✓ VERIFIED | 2657 lines; `decision=keep-default`, `evidence_status=sufficient`, `defaults_changed=false`, `min_heldout_for_epsilon_win=101`, personal `status=ran` (N=114), `diagnostics.vec_anchor_gain_gap` present, instrument hash matches the script, recomputed content digest matches the recorded one. |
| `bench/four-arm-delta.csv` | per-query paired table, same source as JSON | ✓ VERIFIED | 57 lines (56 rows + header), 23 fixed columns; cell-for-cell equal to the artifact's `rows` (0 mismatches); byte-identical to a fresh committed run. |
| `27-VERDICT.md` | generated report from the same artifact | ✓ VERIFIED | First line is the GENERATED marker; Decision/Evidence status, four-arm, gate, gain-gap, tuning, default-proof, personal and limitation sections present; no absolute paths; not under `bench/`. (Its section is titled `Personal corpus track`, not the plan's literal `Personal track` — see anti-patterns.) |
| `docs/benchmarking.md` | Phase 27 evidence section, Evidence Table row, reproduction commands | ✓ VERIFIED | Section `Anchor Four-Arm Evidence Gate (Phase 27)`, artifact digest prefix, paper-numbers and LFM declarations, reproduction block. |
| `docs/search-algorithms.md` | keep-default status | ✓ VERIFIED | Past-tense rule-anchor paragraph and `keep-default` / `sufficient` Status pointing at `docs/benchmarking.md`. |
| `docs/changelog.md` | runbook + verdict entry | ✓ VERIFIED | `Four-arm anchor evidence runbook` entry present (`:23`). |
| `.planning/PROJECT.md` | Phase 27 verdict Key Decision + completion record | ✓ VERIFIED | Exactly one `Phase 27 verdict` row; the deliverable is recorded under the milestone's Validated section and Current Milestone Status. The plan's literal `- [x] 四臂评测产出配对 delta` checkbox was superseded by the later phase-transition migration to the Validated list (see anti-patterns). |
| `27-VALIDATION.md` | Manual-Only rows and sign-off | ✓ VERIFIED | `status: validated`, `nyquist_compliant: true`; the three Manual-Only rows record the option-A personal run, rerun digest and latency results; sign-off approved 2026-12-01. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `scripts/four_arm_eval.py` | `src/sif/search/benchmark.py` | `SearchEvaluator.evaluate_per_query` / `report` / `recall_at_k` | WIRED | `:312-322`, `:1174-1198`. |
| `scripts/four_arm_eval.py` | `src/sif/search/personal_bench.py` | `noise_gate`, `strictly_above_noise_floor`, `evaluate_known_items`, `require_matching_corpus`, `resolve_saved_targets` | WIRED | `gate()` `:380-389`; decision `:661,702`; personal replay `:1627+`. |
| `scripts/four_arm_eval.py` | `src/sif/search/hybrid.py` | `SearchPipeline` + `SearchOptions.anchor_terms` | WIRED | `:338-377`, `:1327-1385`; anchors only via options. |
| `scripts/four_arm_eval.py` | `scripts/harrier_eval.py` | `write_json`, stage/env helpers, `run_command`, `assert_within_scratch` | WIRED | `:2512`, `:892+`, `:1403+`. |
| `scripts/four_arm_eval.py` | `src/sif/cli/commands/eval.py` | `_load_embedder` + `_search_identity_check` for personal replay | WIRED | `_replay_saved_personal` imports the `eval` command module. |
| `scripts/four_arm_eval.py` | `src/sif/search/anchor.py` | optional LLM diagnostic arm via `AnchorResolver.resolve` | WIRED | `_llm_diagnostic_arm` `:1547+`. |
| `bench/anchor-verdict.json` | `scripts/four_arm_eval.py` | `reproducibility.instrument_sha256` | WIRED | Both `261fb0575682cc7bb3cc8d63e0dd616e0265608397d9a336059faf3b56e0da22`. |
| `bench/anchor-verdict.json` | `tests/fixtures/bench/heldout_defaults.json` | `default_proof` | WIRED | `matches=true`, abs diff 0.0, Hit@10 0.85. |
| `docs/benchmarking.md` | `bench/anchor-verdict.json` | content_sha256 prefix + instrument prefix | WIRED | Doc `bbb3f31b6328` / `261fb0575682` equals the artifact's values. |
| `.planning/PROJECT.md` | `docs/benchmarking.md` | Key Decisions row citing `anchor-verdict.json` | WIRED | Row at `:233`. |
| `27-VERDICT.md` | `bench/anchor-verdict.json` | same-source generation | WIRED | Report header says GENERATED; values match the artifact; `write_committed_artifact` renders it from the same object. |

The `verify.key-links` verb reports every declared link verified: 27-01 5/5, 27-02 4/4, 27-03 4/4, 27-04 2/2, 27-05 3/3, 27-06 3/3.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `bench/anchor-verdict.json` | arm metrics / gate deltas / personal block / gain gap | frozen fixture → per-query evaluations → `noise_gate` → artifact | Yes — the committed block and diagnostics are reproduced value-for-value by a fresh run; the personal block traces to the operator-approved saved run (N=114) | ✓ FLOWING |
| `bench/four-arm-delta.csv` | per-query rows | same `rows` list as the JSON | Yes — 0 cell mismatches vs JSON; byte-identical to fresh run | ✓ FLOWING |
| `27-VERDICT.md` | rendered tables | same artifact via `render_report` | Yes — GENERATED header and values match artifact | ✓ FLOWING |
| `docs/benchmarking.md` | documented numbers | artifact fields + `content_sha256` prefix | Yes — every figure spot-checked against the artifact (four-arm means, gate rows, gain gap, personal rows, limitation); digest prefix matches | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Instrument test suite | `python -m pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov` | 59 passed in 13.87s | ✓ PASS |
| Docs + MCP contract + bench snapshot | `python -m pytest tests/test_docs.py tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py tests/unit/search/test_bench_snapshot.py -q --no-cov` | 51 passed in 2.45s | ✓ PASS |
| Committed track reproduces twice | `four_arm_eval.py --track committed --out-dir <mktemp>` ×2 | exit 3/3; both `content_sha256 f613c5f2b514…`; CSV byte-identical; committed block + diagnostics equal the committed artifact | ✓ PASS |
| Same-source CSV vs JSON | cell comparison over 56 rows × 23 columns | 0 mismatches | ✓ PASS |
| Preflight is tuning-only and writes no artifact | `four_arm_eval.py --track committed --preflight-only --json --out-dir <tmp>` | exit 0; `passed=true`, n=36, mean_delta 0.1272458611111111, helped 6 / hurt 0, `heldout_read=false`; no artifact file written | ✓ PASS |
| Content digest integrity | recompute `content_digest(artifact)` | equals recorded `bbb3f31b6328…` | ✓ PASS |
| Zero product/contract change | three scoped `git diff --exit-code` runs + `git status --porcelain` | all exit 0 / empty | ✓ PASS |
| Default path anchor isolation | `python -m pytest tests/unit/search/test_anchor_injection.py -q --no-cov` | 14 passed | ✓ PASS |
| No absolute paths in evidence | regex scan for `/Users/` / `/home/` over JSON, CSV, report, docs | no matches | ✓ PASS |

### Probe Execution

Not applicable — the phase declares no `scripts/*/tests/probe-*.sh` and neither the plans nor the summaries reference a probe script. The evidence is the committed artifact plus the instrument's test suite and the fresh-run reproduction above.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/unit/scripts/test_four_arm_eval.py` | EVL-01…05 | 59 | 0 | No — expected values are hand-pinned from a read-only measured baseline; the same-source test intentionally compares the CSV against the JSON it is derived from, which is the contract under test | Value / Behavioral | PASS |
| `tests/test_docs.py` | EVL-01/05 (docs) | 23 | 0 | No | Value | PASS |
| `tests/unit/mcp/test_wire_transcripts.py`, `test_packaging.py` | contract freeze | 13 | 0 | No | Value / Behavioral | PASS |
| `tests/unit/search/test_bench_snapshot.py` | EVL-03 (default proof) | 15 | 0 | No | Value | PASS |

**Disabled tests on requirements:** 0.
**Circular patterns detected:** 0.
**Insufficient assertions:** 0.
**Expected-value provenance:** VALID — the measured baseline was captured with independent read-only probes before the tests were written, and the artifact is independently reproduced by the verifier's fresh runs.

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts (14/14, non-blocking): the decision-coverage gate reported `skipped: false, blocking: false, total: 14, honored: 14, not_honored: []`.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| EVL-01 | 27-01, 27-03, 27-04, 27-05, 27-06 | Four arms injectable on one fixture via `search_fn` | ✓ SATISFIED | Five arm closures; artifact arms in both splits; literal-mode equivalence; personal replay. |
| EVL-02 | 27-01, 27-03, 27-05, 27-06 | New Recall@10 + `vec+anchor` gain gap | ✓ SATISFIED | `build_rows`/`arm_summary` recall with grade>0 denominator; `diagnostics.vec_anchor_gain_gap` restored, documented and tested. |
| EVL-03 | 27-01, 27-02, 27-03, 27-04, 27-05, 27-06 | Paired delta, 10,000 bootstrap 95% CI, N/1/N floor, helped-hurt-unchanged | ✓ SATISFIED | All gate blocks via `noise_gate`; constants pinned; two fresh runs share one digest. |
| EVL-04 | 27-01, 27-02, 27-03, 27-04, 27-05, 27-06 | per-leg × per-language, p50/p95 latency, generator calls, cache hit rate | ✓ SATISFIED | Committed + personal group gates; latency block; honest zero costs; weak groups named. |
| EVL-05 | 27-01, 27-02, 27-03, 27-04, 27-05, 27-06 | Adopt only on tuning + held-out (0.01, CI excludes 0); else keep-default unchanged | ✓ SATISFIED | Nine-condition decision; verdict `keep-default` / `sufficient`; `defaults_changed=false`; zero product diff. |

No ORPHANED requirements: `REQUIREMENTS.md` maps only EVL-01…EVL-05 to Phase 27, all five are marked Complete, and every plan declares the IDs it owns.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `27-04-PLAN.md` artifact declaration vs `27-VERDICT.md` | — | The plan's `contains: "Personal track"` pattern does not match the report's actual section title `## Personal corpus track` (the `verify.artifacts` verb reports a "Missing pattern" issue for this one artifact) | ℹ️ Info | Literal-pattern mismatch, not a missing/stub artifact: the section exists with the full personal block (status ran, label, fingerprint, N=114, gates). Not a must-have failure. |
| `.planning/PROJECT.md` | `:233` and Active list | The plan's literal `- [x] 四臂评测产出配对 delta` checkbox and "only two edits" clause no longer hold: later phase-transition commits added the Current Milestone Status line and the Validated section, and replaced the Active item with "（无…）" | ℹ️ Info | The intent is satisfied — exactly one `Phase 27 verdict` Key Decision row and the Phase 27 deliverable recorded as validated/complete. The divergence comes from lifecycle commits outside 27-05's edit scope. |
| `27-REVIEW-DISPOSITION.md` | — | 15 open review findings (9 warning, 6 info; 0 critical) such as WR-04 off-POSIX redaction, WR-05 non-resumable stage table, WR-13 no direct test of the authoritative artifact | ℹ️ Info | Recorded advisory quality findings; none contradicts a phase must-have or the verdict. The two critical findings (CR-01, CR-02) and WR-01/02/03/09/IN-03 were fixed and the evidence was regenerated with the repaired instrument. |

No `TBD`/`FIXME`/`XXX` debt markers in phase-modified implementation/docs files; no placeholder or stub pattern flows to user-visible output. The instrument writes real values, and a fresh run reproduces the committed evidence.

### Human Verification Required

None outstanding. The one human check carried by the prior verification — operator confirmation that the committed personal block names the corpus and interpreter approved at the 27-04 `gate=blocking-human` checkpoint — was executed during `/gsd-verify-work` and recorded as `result: pass` in `27-UAT.md` Tests 1–2 (closed under the owner's standing instruction for this repo; reopenable by the owner). The UAT note records the corroborating evidence: reported label/fingerprint/N match the artifact, the recorded option-A answer names the `ScholarCopilot-Dev` root and the `SIF/.venv/bin/python` interpreter, the scratch DB recomputes the same fingerprint, and the saved run/embedder identity match. `27-UAT.md` is the single UAT sink and is `status: complete` with 36/36 pass and 0 issues, so no new human item is emitted.

### Gaps Summary

No gaps. All five EVL requirements and all four ROADMAP success criteria are satisfied in the current codebase. The committed-track evidence is authentic and reproducible: two fresh runs reproduced the committed block and diagnostics value-for-value and the CSV byte-for-byte, and the artifact's `instrument_sha256` equals the current script (the quick-task fix changed only the below-floor limitation wording and one documentation sentence, and the evidence was regenerated with the new instrument). The verdict remains `keep-default` with `evidence_status=sufficient`, `defaults_changed=false`, and every product/default/contract surface is zero-diff.

---

_Verified: 2026-12-02T01:33:35Z_
_Verifier: Claude (gsd-verifier)_
