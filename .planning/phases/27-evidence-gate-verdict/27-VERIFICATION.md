---
phase: 27-evidence-gate-verdict
verified: 2026-12-01T14:43:44Z
status: human_needed
score: 11/11 must-haves verified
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
  - "docs/benchmarking.md"
  - "docs/changelog.md"
  - "docs/search-algorithms.md"
  - "scripts/four_arm_eval.py"
  - "tests/unit/scripts/test_four_arm_eval.py"
covered_digest: "v4:sha256:5d554e6e7d9e9b18016ee773316f3488d276537153581f08bcdf44223c5dee33"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Operator confirms the committed personal block names the corpus and interpreter they approved at the 27-04 `gate=blocking-human` checkpoint."
    expected: "The `Personal corpus track` section of 27-VERDICT.md reports status `ran`, label `ScholarCopilot-Dev`, fingerprint `ac774aa32bb394d2`, held-out N=114 — the corpus/interpreter the operator supplied (option A)."
    why_human: "Only the operator knows which corpus root and which interpreter they approved; grep cannot decide whether the artifact's corpus label is the operator's own. 27-VALIDATION.md records this as an open human check carried to UAT."
---

# Phase 27: Evidence Gate & Verdict Verification Report

**Phase Goal:** 用四臂评测 + 配对 bootstrap + held-out 门禁产出 adopt/keep-default verdict；`keep-default` 是有效交付。
**Verified:** 2026-12-01T14:43:44Z
**Status:** human_needed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `lex` / `anchor` / `hybrid` / `hybrid+anchor` plus the `vec+anchor` diagnostic arm are evaluated by one evaluator on the same frozen fixture via `search_fn` injection; only `SearchOptions`/prefixes differ (EVL-01; ROADMAP SC1) | ✓ VERIFIED | `scripts/four_arm_eval.py:338-377` builds one hoisted `SearchPipeline` per arm and injects five `search_fn` closures; `evaluate_arm` uses `SearchEvaluator.evaluate_per_query` (`:312-322`); anchors enter only via `replace(options, anchor_terms=derive_rule_anchors(...))` (`:363-368`). Artifact records all five arms in both splits (`tracks.committed_fixture.arms`). |
| 2 | Every arm/split reports nDCG@10, Recall@10 and Hit@10; Recall@10's denominator counts only grades > 0 (EVL-02; SC1) | ✓ VERIFIED | `build_rows` computes `total_relevant = sum(1 for grade in item.grades.values() if grade > 0)` and `recall_at_k(...)` (`:1153-1164`); `arm_summary` uses the same denominator (`:1188-1196`). Artifact `arms.{tuning,heldout}` carry `mean_ndcg_at_10`, `mean_recall_at_10`, `mean_hit_at_10`; `test_recall_at_10_uses_positive_grade_denominator` passes. |
| 3 | `vec+anchor` gain gap (absolute, relative, paired gate) is reported per split, marked diagnostic, and anchors are inert on the vector leg (EVL-02; SC1 / ANC-02) | ✓ VERIFIED | `_gain_gap` (`:1245+`) emits both definitions and `enters_decision=false`; artifact `diagnostics.vec_anchor_gain_gap` present (tuning abs 0.142253864, held-out abs 0.184272207, relative 0.184753134 / 0.277397167, role diagnostic, inert_note present). |
| 4 | Paired delta, 10,000 seed-0 bootstrap 95% CI, N, `1/N` noise floor and helped/hurt/unchanged all come from the shipped `noise_gate` (EVL-03; SC2) | ✓ VERIFIED | `gate()` delegates to `sif.search.personal_bench.noise_gate` (`:380-389`); constants `BOOTSTRAP_RESAMPLES=10_000`, `BOOTSTRAP_SEED=0` (`:77-78`) mirror shipped values (`test_constants_match_shipped_product_values`). Artifact held-out main pair: n=20, mean_delta 0.04169955, CI [0.0, 0.12509865], floor 0.05, 1/0/19, winner false. |
| 5 | Per-leg × per-language, p50/p95 latency, generator calls and cache-hit rate are reported (EVL-04; SC2) | ✓ VERIFIED | Committed `per_leg` (category) and honest `per_language.status=insufficient` (fixture has no language field); personal `per_leg` (title/body), `per_language` (en), `per_leg_language` and `insufficient_groups`; `latency_block` p50/p95/cold-start per arm/split, excluded from digest; `cost_summary` reports `backend="rules"`, `generator_calls=0`, `cache_hits=0`, `cache_hit_rate=None`. |
| 6 | The verdict is `keep-default`; `adopt` requires the 0.01 tie rule, a CI excluding 0 and strict 1/N, plus tuning screen and two-track agreement; `defaults_changed=false` (EVL-05; SC3) | ✓ VERIFIED | `decide_anchor_default` (`:648-752`) requires adequacy, personal ran, N≥101, sufficient, tuning screen, CI excludes 0, `round(mean_delta,6) >= EPSILON`, `strictly_above_noise_floor`, and committed held-out positive. Artifact: decision `keep-default`, evidence_status `sufficient`, defaults_changed false, four named reasons. `test_adopt_requires_every_condition` and `test_two_track_direction_disagreement_never_adopts` pass. |
| 7 | Tuning only screens; held-out decides; the committed fixture track can never adopt (EVL-05) | ✓ VERIFIED | `tuning_adequacy` reads only the tuning split (`:427+`); `tuning_ranking_block` ranks deterministically with the strict 6-place tie rule; `test_committed_track_can_never_adopt` passes; committed ranking records `candidate_rank_among_all_arms` (2) and among promotable (1). |
| 8 | Three same-source artifacts exist (JSON authoritative, CSV/report derived), reproducible content_sha256, and the artifact's `instrument_sha256` equals the current script (EVL-01/03/14; plan truth 27-01) | ✓ VERIFIED | `write_committed_artifact` writes JSON via `harrier_eval.write_json`, CSV via `render_csv(rows)`, report via `render_report` from the same artifact (`:2493-2515`). Two fresh `--out-dir` runs produced identical `content_sha256 a98f9aa37d5f…` and byte-identical CSV; the committed artifact's `tracks.committed_fixture` block and CSV are byte-identical to the fresh run. Script SHA-256 `01553d1a42b4…` equals `reproducibility.instrument_sha256`. |
| 9 | The personal track ran (option A) at held-out N=114 and the insufficient path exists; absent evidence never becomes a verdict (EVL-01/05) | ✓ VERIFIED (artifact) | Artifact `tracks.personal_corpus.status=ran`, label `ScholarCopilot-Dev`, fingerprint `ac774aa32bb394d2`, queries tuning 83 / heldout 114; `insufficient_personal_block` and `--insufficient-reason` exist and `test_absent_personal_corpus_is_insufficient` passes. Provenance is the only human item (see below). |
| 10 | Docs state the paper numbers are not transferable and record the LFM Open License v1.0 constraint; every number traces to the artifact (SC4) | ✓ VERIFIED | `docs/benchmarking.md:365-505` has the `Anchor Four-Arm Evidence Gate (Phase 27)` section, the non-transferable paper-numbers sentence (`:491`), the LFM License §5 USD 10m + NOTICE sentence (`:493`), artifact `content_sha256` prefix `bf03bc917df6` / instrument `01553d1a42b4` (`:497`), Evidence Table row (`:565`) and reproduction commands (`:538`). Values match the artifact on spot-check. |
| 11 | No product/default change: `src/`, `pyproject.toml`, `uv.lock` zero-diff; bench fixtures zero-diff; 9 MCP frozen paths zero-diff; default hybrid reproduces the held-out snapshot (SC3 / EVL-05) | ✓ VERIFIED | `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock src` → 0; `git diff --exit-code 7e11372e..HEAD -- tests/fixtures/bench` → 0; the 9 frozen MCP paths zero-diff vs `v1.2.5` → 0; `default_proof.matches=true` (nDCG@10 0.8120158986791898, Hit@10 0.85, abs diff 0.0); MCP + packaging + docs tests 36 passed. |

**Score:** 11/11 truths verified (0 present, behavior-unverified)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `scripts/four_arm_eval.py` | four-arm evidence runbook, gate semantics, personal track, same-source writers | ✓ VERIFIED | 107 KB; all key functions present (committed/personal tracks, `tuning_adequacy`, `decide_anchor_default`, `merge_personal`, `artifact_paths`, `render_report`); wired to `sif` modules. |
| `tests/unit/scripts/test_four_arm_eval.py` | gate/boundary/proof/personal/merge tests | ✓ VERIFIED | 59 tests, all pass; the named truths' tests present. |
| `bench/anchor-verdict.json` | authoritative evidence | ✓ VERIFIED | 89 KB; `decision=keep-default`, `evidence_status=sufficient`, `defaults_changed=false`, `min_heldout_for_epsilon_win=101`, personal `status=ran`, `diagnostics.vec_anchor_gain_gap` present; instrument hash matches script. |
| `bench/four-arm-delta.csv` | per-query paired deltas, same source | ✓ VERIFIED | 57 lines (56 data + header); byte-identical to a fresh committed run. |
| `27-VERDICT.md` | generated report from the same artifact | ✓ VERIFIED | First line `<!-- GENERATED by scripts/four_arm_eval.py … -->`; committed + personal sections; no report under `bench/`. |
| `docs/benchmarking.md` | Phase 27 evidence section | ✓ VERIFIED | `Anchor Four-Arm Evidence Gate (Phase 27)` with four-arm/gate/gain-gap/per-leg/personal/limitation/declarations. |
| `docs/search-algorithms.md` | keep-default Status | ✓ VERIFIED | Past-tense rule-anchor paragraph and `keep-default`/`sufficient` Status pointing at `docs/benchmarking.md`. |
| `docs/changelog.md` | runbook + verdict entry | ✓ VERIFIED | `Four-arm anchor evidence runbook` entry present. |
| `.planning/PROJECT.md` | one Phase 27 verdict Key Decision + Active checked | ✓ VERIFIED | `Phase 27 verdict` count == 1; `- [x] 四臂评测产出配对 delta…` present. |
| `27-VALIDATION.md` | Manual-Only rows updated | ✓ VERIFIED | Personal-run/rerun/latency rows record actual results; the operator check is recorded open. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `scripts/four_arm_eval.py` | `src/sif/search/benchmark.py` | `SearchEvaluator.evaluate_per_query` / `report` / `recall_at_k` | WIRED | `:314-322`, `:1145`, `:1176`. |
| `scripts/four_arm_eval.py` | `src/sif/search/personal_bench.py` | `noise_gate`, `strictly_above_noise_floor` | WIRED | `:385`, `:661`, `:702`; `noise_gate` is the sole gate arithmetic. |
| `scripts/four_arm_eval.py` | `src/sif/search/hybrid.py` | `SearchPipeline` + `SearchOptions.anchor_terms` | WIRED | `:342-368`; anchors only via options. |
| `scripts/four_arm_eval.py` | `scripts/harrier_eval.py` | `write_json` + stage/env helpers | WIRED | `:2513` (atomic sorted-key JSON), `:872`, `:910`. |
| `tests/unit/scripts/test_four_arm_eval.py` | `scripts/four_arm_eval.py` | `_load_module` spec-loading | WIRED | `:127-141`. |
| `bench/anchor-verdict.json` | `scripts/four_arm_eval.py` | `reproducibility.instrument_sha256` | WIRED | Both `01553d1a42b4de84ddd9d3bb9f7f7dc98776f0c4d8d1df680d9a4e3785f0e582`. |
| `bench/anchor-verdict.json` | `tests/fixtures/bench/heldout_defaults.json` | `default_proof` | WIRED | `default_proof.matches=true`, abs diff 0.0. |
| `docs/benchmarking.md` | `bench/anchor-verdict.json` | content_sha256 prefix | WIRED | Doc prefix `bf03bc917df6` equals artifact `content_sha256`. |
| `.planning/PROJECT.md` | `docs/benchmarking.md` | Key Decisions row citing `anchor-verdict.json` | WIRED | Row cites the artifact; stale limitation is a wording note (below). |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `bench/anchor-verdict.json` | arm metrics / gate deltas / personal block | frozen fixture → per-query evaluations → `noise_gate` → artifact | Yes — reproduced exactly by a fresh run | ✓ FLOWING |
| `bench/four-arm-delta.csv` | per-query rows | same `rows` list as the JSON | Yes — byte-identical to fresh run | ✓ FLOWING |
| `27-VERDICT.md` | rendered tables | same artifact via `render_report` | Yes — `GENERATED` header and values match artifact | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Instrument test suite | `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov` | 59 passed in 15.41s | ✓ PASS |
| MCP contracts + docs | `.venv/bin/python -m pytest tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py tests/test_docs.py -q --no-cov` | 36 passed in 0.97s | ✓ PASS |
| Committed track reproduces twice | `four_arm_eval.py --track committed --out-dir <tmp>` ×2 | exit 3 each; both `content_sha256 a98f9aa37d5f…`; instrument hash matches | ✓ PASS |
| Same-source CSV | `cmp` committed CSV vs fresh run | identical | ✓ PASS |
| Zero product change | `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock src` / `7e11372e..HEAD -- tests/fixtures/bench` / 9 MCP paths vs `v1.2.5` | all exit 0 | ✓ PASS |
| No absolute paths in artifacts | regex scan `/Users/` `/home/` over JSON/CSV/MD | no matches | ✓ PASS |

### Probe Execution

Not applicable — the phase defines no `scripts/*/tests/probe-*.sh`; evidence is the committed artifact plus the instrument's test suite.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| EVL-01 | 27-01, 27-03, 27-04, 27-05, 27-06 | Four arms injectable on one fixture via `search_fn` | ✓ SATISFIED | Five arm closures; artifact arms; tests; personal literal replay. |
| EVL-02 | 27-01, 27-03, 27-05, 27-06 | New Recall@10 + `vec+anchor` gain gap | ✓ SATISFIED | `build_rows`/`arm_summary` recall; `diagnostics.vec_anchor_gain_gap`; docs table. |
| EVL-03 | 27-01, 27-02, 27-03, 27-04, 27-05, 27-06 | Paired delta, 10,000 bootstrap 95% CI, N/1/N floor, helped-hurt-unchanged | ✓ SATISFIED | All gate blocks via `noise_gate`; constants pinned. |
| EVL-04 | 27-01, 27-02, 27-03, 27-04, 27-05, 27-06 | per-leg × per-language, p50/p95 latency, generator calls, cache hit rate | ✓ SATISFIED | Committed + personal group gates; latency block; honest zero costs. |
| EVL-05 | 27-01, 27-02, 27-03, 27-04, 27-05, 27-06 | adopt only on tuning + held-out (0.01, CI excludes 0); else keep-default unchanged | ✓ SATISFIED | Nine-condition decision; verdict `keep-default`; defaults unchanged. |

No ORPHANED requirements: `REQUIREMENTS.md` maps only EVL-01…EVL-05 to Phase 27, and every plan declares the IDs it owns.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `bench/anchor-verdict.json`, `27-VERDICT.md` (Limitation) | — | Stale wording: says reachable "until the personal corpus track supplies held-out N ≥ 101", but it already ran at N=114 (code-review WR-02, open) | ℹ️ Info | Cosmetically stale; the verdict and personal evidence are correct and unambiguous. Not a must-have failure. |
| (review record) | — | 8 warning + 6 info findings remain `open` in `27-REVIEW-DISPOSITION.md` (e.g. WR-04 redact_paths off-POSIX, WR-05 non-resumable stage table) | ℹ️ Info | Instrument robustness edge cases; none contradicts a phase must-have or the keep-default verdict. Both criticals (CR-01, CR-02) and WR-01/03/09 were fixed and the evidence regenerated with the repaired instrument. |

No `TBD`/`FIXME`/`XXX` debt markers in phase-modified files; no stub/placeholder pattern flows to user-visible output.

### Human Verification Required

#### 1. Operator confirms the personal-corpus provenance

**Test:** Read the `Personal corpus track` section of `27-VERDICT.md` and confirm the block names the corpus and interpreter you approved at the 27-04 checkpoint.
**Expected:** `status=ran`, label `ScholarCopilot-Dev`, fingerprint `ac774aa32bb394d2`, held-out N=114 — i.e. the corpus/interpreter you supplied under option A.
**Why human:** Only the operator knows which roots and interpreter were approved; the artifact deliberately carries only a label and fingerprint, and grep cannot map that label to the operator's approval. `27-VALIDATION.md` records this as an open human check carried to UAT.

### Gaps Summary

No gaps. All five EVL requirements and all four ROADMAP success criteria are satisfied in the codebase. The committed-track evidence is authentic and reproducible: a fresh two-run reproduction matched the committed artifact's `tracks.committed_fixture` block and CSV byte-for-byte, and the recorded `instrument_sha256` equals the current script. The verdict is `keep-default` with `evidence_status=sufficient`, `defaults_changed=false`, and every product/default surface is zero-diff.

### Deferred Items

None — no failed must-have is scheduled to a later milestone phase.

---

_Verified: 2026-12-01T14:43:44Z_
_Verifier: Claude (gsd-verifier)_
