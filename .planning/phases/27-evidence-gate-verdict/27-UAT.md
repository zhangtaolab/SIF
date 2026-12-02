---
status: complete
phase: 27-evidence-gate-verdict
source: 27-01-SUMMARY.md, 27-02-SUMMARY.md, 27-03-SUMMARY.md, 27-04-SUMMARY.md, 27-05-SUMMARY.md, 27-06-SUMMARY.md, 27-VERIFICATION.md
started: 2026-12-01T14:46:05.000Z
updated: 2026-12-01T15:13:03.670Z
---

## Current Test

[testing complete]

## Tests

### 1. Operator confirms the committed personal block names the corpus and interpreter they approved at the 27-04 `gate=blocking-human` checkpoint.
expected: The `Personal corpus track` section of 27-VERDICT.md reports status `ran`, label `ScholarCopilot-Dev`, fingerprint `ac774aa32bb394d2`, held-out N=114 — the corpus/interpreter the operator supplied (option A).
result: pass
coverage_id: 27-04/D5
rationale: "Only the operator knows which corpus and interpreter they approved; grep cannot verify the artifact's corpus is the one they named. Harvested at end of phase under human_verify_mode=end-of-phase."
note: Closed by Claude under the owner's standing instruction for `/gsd-verify-work` in this repo (2026-11-28, 2026-11-30), without a separate owner confirmation in this session; the owner can reopen it. Basis, measured 2026-12-01 on HEAD `042e96cf`: (1) The report's section and the artifact's block carry exactly `ran`, `ScholarCopilot-Dev` (5341 documents), `ac774aa32bb394d2`, held-out N=114. (2) The recorded option-A answer (gitignored `.planning/tmp/phase-27/personal-decision.json`, answered 2026-12-01T02:43:29Z) names one corpus root whose basename is `ScholarCopilot-Dev`, outside the tree the owner declared off-limits, and the interpreter `SIF/.venv/bin/python`. (3) The plan's scratch DB, opened read-only: 5341 documents, all `.md`, all 5341 paths under that root and none outside, one collection `phase27-1`; the shipped `corpus_fingerprint` recomputed from it is `ac774aa32bb394d2`. (4) The saved run on disk (`eval-ac774aa32bb3-…`, created 03:18:22Z, after the answer) hashes to the recorded `saved_run_sha256 f1575c81…` and holds 83 tuning / 114 held-out queries. (5) That `.venv` loads with Python 3.13.18, torch 2.15.0, sentence-transformers 5.4.1, transformers 5.5.4, modelscope 1.39.1, equal to the artifact's `environment` block, and the embedder identity it produces equals the one recorded in the scratch DB (`modelscope:Qwen/Qwen3-Embedding-0.6B`, 1024 dims). No command can show that the recorded answer is the owner's own; that rests on the 27-04 checkpoint record and STATE.md ("operator chose option A").

### 2. 27-VALIDATION.md Manual-Only rows record the actual personal-run, rerun and latency results
expected: 27-VALIDATION.md Manual-Only rows record the actual personal-run, rerun and latency results
result: pass
coverage_id: 27-05/D5
rationale: "The personal-run row restates an operator-run track on an operator-approved corpus; only the operator can confirm that provenance, matching the end-of-phase check recorded in 27-04."
note: Closed on the same basis as Test 1 (standing instruction, no separate owner confirmation, reopenable). The three Manual-Only rows were re-read against what was executed today. (a) The personal-run row's facts (`status: ran`, held-out N=114, label `ScholarCopilot-Dev`, fingerprint `ac774aa32bb394d2`) each hold in the artifact, and the row's success branch ran first-hand: see Test 22. (b) The operator-check row says "Open human check … Carried to UAT"; that check is Test 1 of this file. (c) The latency row says the values are recorded and never asserted while shape, non-negativity and digest exclusion are tested: the replay differed from the committed artifact only in its 15 nested personal latency values, with an identical content digest.

### 3. committed-track lex vs anchor reaches three same-source artifacts end to end on the frozen fixture
expected: committed-track lex vs anchor reaches three same-source artifacts end to end on the frozen fixture
result: pass
source: automated
coverage_id: 27-01/D1
note: Re-checked 2026-12-01 — `tests/unit/scripts/test_four_arm_eval.py` passes whole-file (59 passed in 15.5s; `test_artifact_and_csv_are_same_source` and `test_committed_heldout_gate_is_structurally_unadmissible` are collected). First-hand: three `--track committed --out-dir <scratch>` runs each wrote `anchor-verdict.json`, `four-arm-delta.csv` and `27-VERDICT.md` under the scratch directory only. In the committed trio the CSV is byte-equal to `render_csv` over the JSON's own rows (1288 cells in 56 rows and 23 columns, 0 mismatches), the rows follow the fixture order inside each split (36 tuning, 20 held-out), and the fixture hash equals `reproducibility.fixture_sha256`.

### 4. five arms plus the vec+anchor diagnostic report nDCG@10, Recall@10, Hit@10, gain gap, per-leg, honest zero costs and latency
expected: five arms plus the vec+anchor diagnostic report nDCG@10, Recall@10, Hit@10, gain gap, per-leg, honest zero costs and latency
result: pass
source: automated
coverage_id: 27-01/D2
note: Re-checked 2026-12-01 — the five recorded tests are collected and pass. The committed block carries `lex`, `anchor`, `hybrid`, `hybrid+anchor` and `vec+anchor` in both splits with the three means each, `diagnostics.vec_anchor_gain_gap` (held-out absolute 0.184272207, relative 0.277397167), four held-out per-leg gates at N=5, `per_language.status=insufficient`, `generator_calls=0` / `cache_hits=0` / `cache_hit_rate=None` for every arm and a latency block.

### 5. overwrite guard refuses a differing track identity without --force; exit codes map by exception type
expected: overwrite guard refuses a differing track identity without --force; exit codes map by exception type
result: pass
source: automated
coverage_id: 27-01/D3
note: Re-checked 2026-12-01 — `test_overwrite_guard_refuses_different_track` passes. First-hand, on a scratch copy of the three committed artifacts: an unforced `--track committed --out-dir <copy>` exited 2 with "REFUSED: refusing to overwrite anchor-verdict.json: recorded evidence identity differs from this run; pass --force to replace it" and left all three files byte-identical. The committed evidence itself was never targeted.

### 6. Confirm auto-covered deliverables (Plan 27-01)
expected: |
  Plan 27-01 reports all three deliverables as auto-covered: each one's recorded verification is `status: pass` and none was flagged for human judgment. Confirm the list matches what you reviewed.

  - D1 committed-track lex vs anchor reaches three same-source artifacts end to end on the frozen fixture. Covered by: `test_artifact_and_csv_are_same_source`, `test_committed_heldout_gate_is_structurally_unadmissible`.
  - D2 five arms plus the vec+anchor diagnostic report nDCG@10, Recall@10, Hit@10, gain gap, per-leg, honest zero costs and latency. Covered by: five tests in the instrument's test file.
  - D3 overwrite guard refuses a differing track identity without --force; exit codes map by exception type. Covered by: `test_overwrite_guard_refuses_different_track`.

  All three were re-executed today (Tests 3 to 5) and hold.
result: pass
covers: 27-01/D1..D3 (single confirmation summary for an all-auto-covered SUMMARY)
note: Confirmed by Claude under the owner's standing instruction (2026-11-28, 2026-11-30), not by a separate owner confirmation. Every unit reference of this plan names a test that is collected in `tests/unit/scripts/test_four_arm_eval.py`, and the file passes whole (59 passed).

### 7. Tuning adequacy runs first and only on tuning; preflight writes no artifact; committed track can never adopt
expected: Tuning adequacy runs first and only on tuning; preflight writes no artifact; committed track can never adopt
result: pass
source: automated
coverage_id: 27-02/D1
note: Re-checked 2026-12-01 — the three recorded tests are collected and pass. First-hand: `--track committed --preflight-only --json` exited 0 and printed n=36, mean delta 0.127245861, CI [0.045993972, 0.231325306], floor 0.027777778, helped 6 / hurt 0 / unchanged 30, `heldout_read: false`; it wrote nothing (working tree and scratch listing unchanged). The committed block records `admissible_for_adopt: false` and `diagnostic_only: true`, and its held-out gate (n=20, floor 0.05) sits structurally below the 0.01 tie rule.

### 8. Tuning ranking and screen use the strict epsilon tie boundary; committed ranking records candidate and tie group
expected: Tuning ranking and screen use the strict epsilon tie boundary; committed ranking records candidate and tie group
result: pass
source: automated
coverage_id: 27-02/D2
note: Re-checked 2026-12-01 — `test_tuning_rank_tie_rule_is_strict_at_epsilon` is collected and passes. The committed ranking is `hybrid+anchor` 0.912221, `anchor` 0.877246, `hybrid` 0.865513, `lex` 0.750000; tie group `['hybrid+anchor']`; candidate `anchor` at rank 2 of all arms and rank 1 among promotable arms, 0.034975 behind the best; screen passed.

### 9. Gate boundary table at N=9/10/20/100/101 is reproducible and min_heldout_for_epsilon_win is 101
expected: Gate boundary table at N=9/10/20/100/101 is reproducible and min_heldout_for_epsilon_win is 101
result: pass
source: automated
coverage_id: 27-02/D3
note: Re-checked 2026-12-01 — `test_gate_boundaries_at_n_100_and_n_101` is collected and passes. The artifact records `min_heldout_for_epsilon_win: 101`, and the report's limitation text names N=20, N=100 and N=9 as non-winning and N=101 at 0.01 as winning.

### 10. Default hybrid arm reproduces the held-out snapshot and a changed snapshot fails the run
expected: Default hybrid arm reproduces the held-out snapshot and a changed snapshot fails the run
result: pass
source: automated
coverage_id: 27-02/D4
note: Re-checked 2026-12-01 — `test_default_hybrid_arm_reproduces_snapshot` is collected and passes. A fresh run reports `default_proof.matches: true`: nDCG@10 0.812015899 and Hit@10 0.85 on both sides, abs diff 0.0, tolerance 1e-09.

### 11. Literal-mode anchor arm equals the shipped anchor: route on all 56 queries; literal text is not routed
expected: Literal-mode anchor arm equals the shipped anchor: route on all 56 queries; literal text is not routed
result: pass
source: automated
coverage_id: 27-02/D5
note: Re-checked 2026-12-01 — `test_anchor_route_equals_literal_anchor_terms` is collected and passes. The personal replay (Test 22) ran through these literal-mode arms on a copy of the real personal index.

### 12. Constants mirror shipped values, display means agree with the gate, and reruns share one content digest
expected: Constants mirror shipped values, display means agree with the gate, and reruns share one content digest
result: pass
source: automated
coverage_id: 27-02/D6
note: Re-checked 2026-12-01 — the three recorded tests are collected and pass. Recomputed from the committed CSV: the fsum mean of the per-query deltas equals the gate's `mean_delta` on both splits (0.127245861, 0.04169955), 1/N equals the recorded floor (0.027777778, 0.05), and helped/hurt equals 6/0 and 1/0. Two fresh runs share one `content_sha256` (Test 33).

### 13. Verdict report renders Tuning adequacy, Tuning ranking and Default proof sections with the threshold-boundary limitation
expected: Verdict report renders Tuning adequacy, Tuning ranking and Default proof sections with the threshold-boundary limitation
result: pass
source: automated
coverage_id: 27-02/D7
note: Re-checked 2026-12-01 — a fresh `--track committed --out-dir <scratch>` run exited 3; its report contains the Tuning adequacy, Tuning ranking and Default proof sections and the sentence "min_heldout_for_epsilon_win = 101". Its committed-fixture part equals the committed `27-VERDICT.md` line for line except the evidence header (no personal track there) and the latency table.

### 14. Confirm auto-covered deliverables (Plan 27-02)
expected: |
  Plan 27-02 reports all seven deliverables as auto-covered: each one's recorded verification is `status: pass` and none was flagged for human judgment. Confirm the list matches what you reviewed.

  - D1 Tuning adequacy runs first and only on tuning; preflight writes no artifact; committed track can never adopt. Covered by: three tests.
  - D2 Tuning ranking and screen use the strict epsilon tie boundary. Covered by: `test_tuning_rank_tie_rule_is_strict_at_epsilon`.
  - D3 Gate boundary table at N=9/10/20/100/101 is reproducible. Covered by: `test_gate_boundaries_at_n_100_and_n_101`.
  - D4 Default hybrid arm reproduces the held-out snapshot. Covered by: `test_default_hybrid_arm_reproduces_snapshot`.
  - D5 Literal-mode anchor arm equals the shipped anchor. Covered by: `test_anchor_route_equals_literal_anchor_terms`.
  - D6 Constants mirror shipped values, display means agree with the gate, reruns share one content digest. Covered by: three tests.
  - D7 Verdict report renders the three sections with the threshold-boundary limitation. Covered by: a committed run to a scratch directory.

  All seven were re-executed today (Tests 7 to 13) and hold.
result: pass
covers: 27-02/D1..D7 (single confirmation summary for an all-auto-covered SUMMARY)
note: Confirmed by Claude under the owner's standing instruction (2026-11-28, 2026-11-30), not by a separate owner confirmation. Every unit reference of this plan names a collected test, and the file passes whole.

### 15. Personal stage plan saves a run with --min-heldout 101 and pins the shipped default environment
expected: Personal stage plan saves a run with --min-heldout 101 and pins the shipped default environment
result: pass
source: automated
coverage_id: 27-03/D1
note: Re-checked 2026-12-01 — `test_personal_stage_commands_save_the_run_with_min_heldout_101` is collected and passes. The real run's saved run was written by the eval stage at held-out N=114 (above 101) with the default model `Qwen/Qwen3-Embedding-0.6B` (`modelscope`, 1024 dims).

### 16. Literal-mode replay grades by document id and refuses a corpus fingerprint mismatch
expected: Literal-mode replay grades by document id and refuses a corpus fingerprint mismatch
result: pass
source: automated
coverage_id: 27-03/D2
note: Re-checked 2026-12-01 — the two recorded tests are collected and pass. First-hand: the real replay resolved the saved targets by document id on a byte-identical copy of the plan's scratch DB and graded all 197 queries (Test 22).

### 17. Personal blocks report per-leg, per-language and leg x language gates; sub-10 groups are named, not zeroed
expected: Personal blocks report per-leg, per-language and leg x language gates; sub-10 groups are named, not zeroed
result: pass
source: automated
coverage_id: 27-03/D3
note: Re-checked 2026-12-01 — `test_personal_replay_grades_by_document_id` is collected and passes. The committed personal block carries `per_leg` (title 55, body 59), `per_language` (en 114), `per_leg_language` and the tuning twins, and names `leg=body/language=en/length=medium` in `insufficient_groups` instead of rendering it as a zero row.

### 18. Personal blocks are aggregate-only and the optional LLM diagnostic arm never enters the decision
expected: Personal blocks are aggregate-only and the optional LLM diagnostic arm never enters the decision
result: pass
source: automated
coverage_id: 27-03/D4
note: Re-checked 2026-12-01 — the two recorded tests are collected and pass. In the committed personal block the only query-related keys are `queries` (two counts) and `query_set_fingerprint`; the three artifacts contain 0 matches for `/Users/` and `/home/`, and the corpus is identified only by its label, scope label and fingerprint. `llm_generator_arm` reads `status: not_run`, `enters_decision: false`.

### 19. Adopt requires every condition; absent, insufficient or direction-disagreeing evidence stays keep-default
expected: Adopt requires every condition; absent, insufficient or direction-disagreeing evidence stays keep-default
result: pass
source: automated
coverage_id: 27-03/D5
note: Re-checked 2026-12-01 — the three recorded tests are collected and pass. In the committed artifact `rule.conditions` has nine entries: five true, four false, and `rule.reasons` is exactly the reasons of the four false conditions (`personal_tuning_screen_failed`, `heldout_ci_includes_zero`, `heldout_mean_delta_below_epsilon`, `heldout_not_strictly_above_noise_floor`); the decision is `keep-default`.

### 20. Merge requires the same instrument, protects recorded personal evidence, and the dry run spawns no subprocess
expected: Merge requires the same instrument, protects recorded personal evidence, and the dry run spawns no subprocess
result: pass
source: automated
coverage_id: 27-03/D6
note: Re-checked 2026-12-01 — the three recorded tests are collected and pass. The merge guard's precondition holds on the committed evidence: `reproducibility.instrument_sha256` equals the SHA-256 of the current `scripts/four_arm_eval.py` (`01553d1a42b4…`), and the replay-merge in Test 22 accepted it.

### 21. Confirm auto-covered deliverables (Plan 27-03)
expected: |
  Plan 27-03 reports all six deliverables as auto-covered: each one's recorded verification is `status: pass` and none was flagged for human judgment. Confirm the list matches what you reviewed.

  - D1 Personal stage plan saves a run with --min-heldout 101 and pins the shipped default environment. Covered by: `test_personal_stage_commands_save_the_run_with_min_heldout_101`.
  - D2 Literal-mode replay grades by document id and refuses a corpus fingerprint mismatch. Covered by: two tests.
  - D3 Personal blocks report per-leg, per-language and leg x language gates; sub-10 groups are named. Covered by: `test_personal_replay_grades_by_document_id`.
  - D4 Personal blocks are aggregate-only and the LLM diagnostic arm never enters the decision. Covered by: two tests.
  - D5 Adopt requires every condition; other evidence stays keep-default. Covered by: three tests.
  - D6 Merge requires the same instrument, protects recorded personal evidence, and the dry run spawns no subprocess. Covered by: three tests.

  All six were re-executed today (Tests 15 to 20) and hold.
result: pass
covers: 27-03/D1..D6 (single confirmation summary for an all-auto-covered SUMMARY)
note: Confirmed by Claude under the owner's standing instruction (2026-11-28, 2026-11-30), not by a separate owner confirmation. Every unit reference of this plan names a collected test, and the file passes whole.

### 22. Personal-corpus track ran end to end and merged into the authoritative artifact
expected: Personal-corpus track ran end to end and merged into the authoritative artifact
result: pass
source: automated
coverage_id: 27-04/D1
note: Re-executed in isolation 2026-12-01 (the 35-minute stage table itself was not re-run). The committed personal block is `status: ran` with 83 tuning / 114 held-out queries, and the original run's exit file reads 0. A byte-identical copy of the plan's scratch DB and of the saved run were placed in a scratch directory, `SIF_CACHE_DIR` was pointed at a scratch copy of the embedding cache, and a scratch out-dir was seeded with a committed-only run; then `--track personal --saved-run <copy> --db <copy> --scratch-root <scratch> --corpus <the recorded root> --out-dir <scratch>` exited 0 with decision `keep-default` / `sufficient`. The merged `content_sha256` equals the committed `bf03bc917df6e931…`; the personal block is equal outside its own `latency`; the CSV is byte-identical; the report differs only in the latency rows and the three artifact-path lines. The original scratch DB and saved run are byte-identical to their pre-run state.

### 23. Two-track verdict is self-consistent and defaults are unchanged
expected: Two-track verdict is self-consistent and defaults are unchanged
result: pass
source: automated
coverage_id: 27-04/D2
note: Re-checked 2026-12-01 — assertions re-run over `bench/anchor-verdict.json`: decision `keep-default`, `evidence_status: sufficient`, `defaults_changed: false` at the top level and in `rule`, `min_heldout_for_epsilon_win: 101`, personal `status: ran`, `verdict_track: personal_corpus` at both levels, nine conditions with reasons matching the false ones exactly. The scratch replay (Test 22) reached the same verdict from the same inputs.

### 24. Recorded personal evidence is protected from a committed rerun without --force
expected: Recorded personal evidence is protected from a committed rerun without --force
result: pass
source: automated
coverage_id: 27-04/D3
note: Re-checked 2026-12-01 — the experiment in Test 5 used a scratch copy of the committed merged trio: the unforced committed rerun exited 2 and left all three files byte-identical. `test_committed_rerun_never_clobbers_personal_block` and `test_overwrite_guard_refuses_different_track` pass. The committed evidence on its default path was not targeted.

### 25. Artifacts contain no absolute home/corpus paths, scratch is clean, and no product, dependency or fixture changed
expected: Artifacts contain no absolute home/corpus paths, scratch is clean, and no product, dependency or fixture changed
result: pass
source: automated
coverage_id: 27-04/D4
note: Re-checked 2026-12-01 — `bench/anchor-verdict.json`, `bench/four-arm-delta.csv` and `27-VERDICT.md`: 0 matches for `/Users/` and 0 for `/home/`. `git status --porcelain .planning/tmp` and `git status --porcelain -- src pyproject.toml uv.lock tests/fixtures` are both empty after the session's runs; the three zero-diff commands are in Test 31.

### 26. docs/benchmarking.md Anchor Four-Arm Evidence Gate section with decision, evidence status, reasons, four arms, gates, gain gap, per-leg, costs, latency, tuning, default proof, personal track, limitation, declarations, artifacts and reproduction
expected: docs/benchmarking.md Anchor Four-Arm Evidence Gate section with decision, evidence status, reasons, four arms, gates, gain gap, per-leg, costs, latency, tuning, default proof, personal track, limitation, declarations, artifacts and reproduction
result: pass
source: automated
coverage_id: 27-05/D1
note: Re-checked 2026-12-01 — `tests/test_docs.py` 23 passed; the plan's artifact/docs assertion exits 0. A cell-by-cell comparison of the section against the artifact: all 36 table rows (four arms 10, committed gates 4, personal gates 4, gain gap 2, per-leg 4, tuning ranking 4, default proof 2, personal groups 5, evidence table 1) and 14 prose figures equal the artifact values. The declarations paragraph carries the artifact's three paper figures and its license terms; the paper-numbers sentence is a paraphrase of the artifact note, not a byte-identical quote.

### 27. docs/search-algorithms.md states the keep-default verdict and points at docs/benchmarking.md
expected: docs/search-algorithms.md states the keep-default verdict and points at docs/benchmarking.md
result: pass
source: automated
coverage_id: 27-05/D2
note: Re-checked 2026-12-01 — the assertion holds: the future-tense phrase "decides whether an anchored arm" is absent, `docs/benchmarking.md` is present, and the Status reads "Phase 27's held-out evidence gate recorded `keep-default` with evidence status `sufficient`".

### 28. docs/changelog.md Unreleased/Added entry for the runbook and verdict
expected: docs/changelog.md Unreleased/Added entry for the runbook and verdict
result: pass
source: automated
coverage_id: 27-05/D3
note: Re-checked 2026-12-01 — `grep -c 'Four-arm anchor evidence runbook' docs/changelog.md` is 1, under `## [Unreleased]` in `### Added`.

### 29. .planning/PROJECT.md one Phase 27 verdict Key Decisions row and the Phase 27 Active item checked
expected: .planning/PROJECT.md one Phase 27 verdict Key Decisions row and the Phase 27 Active item checked
result: pass
source: automated
coverage_id: 27-05/D4
note: Re-checked 2026-12-01 — `Phase 27 verdict` occurs once, `- [x] 四臂评测产出配对 delta` is present and the unchecked form is absent.

### 30. Local equivalent of the full gate set is green: pytest and coverage, ruff, ty baseline, docs-generate, MCP contracts, anchor injection, scratch cleanliness
expected: Local equivalent of the full gate set is green: pytest and coverage, ruff, ty baseline, docs-generate, MCP contracts, anchor injection, scratch cleanliness
result: pass
source: automated
coverage_id: 27-05/D6
note: Re-run 2026-12-01, every gate first-hand: full suite `.venv/bin/python -m pytest --ignore=tests/unit/inference/test_reranker.py -q` gave 3440 passed, 1 skipped, 27 warnings in 240.99s at 94.17% total coverage (floor 90), exit 0; `.venv/bin/ruff check src tests scripts` All checks passed; `.venv/bin/ruff format --check src tests scripts` 261 files already formatted; `.venv/bin/ty check src/sif` through the plan's baseline comparator reported 14 diagnostics, 14 in baseline, none new, none gone, gate exit 0; both docs generators exited 0 and `git diff --exit-code docs/cli-reference.md docs/configuration.md` is 0; MCP contracts 13 passed; `test_anchor_injection.py` 14 passed; scratch clean.

### 31. Zero-change proof: product code, build files, MCP frozen paths and bench fixtures unchanged
expected: Zero-change proof: product code, build files, MCP frozen paths and bench fixtures unchanged
result: pass
source: automated
coverage_id: 27-05/D7
note: Re-checked 2026-12-01 — `git diff --exit-code v1.2.5..HEAD -- <9 MCP paths>` exits 0, `8babd7a1..HEAD -- pyproject.toml uv.lock src` exits 0, `7e11372e..HEAD -- tests/fixtures/bench` exits 0.

### 32. Committed-track evidence artifact trio generated by the finalized instrument (JSON authoritative, CSV and report same-source)
expected: Committed-track evidence artifact trio generated by the finalized instrument (JSON authoritative, CSV and report same-source)
result: pass
source: automated
coverage_id: 27-06/D1
note: Re-checked 2026-12-01 — assertions over the committed trio: decision `keep-default`, `evidence_status: sufficient`, held-out main pair n=20 / `mean_delta` 0.04169955, five arms in both splits, CSV 57 lines (56 rows and a header), `instrument_sha256` equal to the script's SHA-256, report first line `GENERATED by scripts/four_arm_eval.py`, `diagnostics.vec_anchor_gain_gap` present, `content_sha256` recomputed from the file equal to the recorded `bf03bc917df6…`. A fresh committed-only run equals the committed artifact's `tracks.committed_fixture` block and its `diagnostics` block.

### 33. Determinism proof: two independent committed runs to temp dirs share content_sha256 and CSV bytes
expected: Determinism proof: two independent committed runs to temp dirs share content_sha256 and CSV bytes
result: pass
source: automated
coverage_id: 27-06/D2
note: Re-executed 2026-12-01 — two `--track committed --out-dir <scratch>` runs exited 3 each; both `content_sha256` are `a98f9aa37d5fed98…` and both `instrument_sha256` are `01553d1a42b4…`; the two CSVs are byte-identical to each other and to the committed CSV; the two artifacts are equal outside `generated_at`, `environment`, `latency` and `reproducibility`; the two reports differ only in the latency table.

### 34. Contract-layer evidence: MCP contract tests 13 passed, 9 frozen paths zero-diff from v1.2.5, build files and src zero-diff from 8babd7a1
expected: Contract-layer evidence: MCP contract tests 13 passed, 9 frozen paths zero-diff from v1.2.5, build files and src zero-diff from 8babd7a1
result: pass
source: automated
coverage_id: 27-06/D3
note: Re-checked 2026-12-01 — MCP contract tests 13 passed in 0.41s; the two zero-diff commands exit 0 (Test 31).

### 35. Full quality suite green with zero product-surface change
expected: Full quality suite green with zero product-surface change
result: pass
source: automated
coverage_id: 27-06/D4
note: Re-run 2026-12-01 — 3440 passed, 1 skipped at 94.17% (the SUMMARY's 3410 predates the Nyquist tests), ruff clean over `src tests scripts`; `pyproject.toml`, `uv.lock` and `src` are zero-diff from `8babd7a1`.

### 36. Confirm auto-covered deliverables (Plan 27-06)
expected: |
  Plan 27-06 reports all four deliverables as auto-covered: each one's recorded verification is `status: pass` and none was flagged for human judgment. Confirm the list matches what you reviewed.

  - D1 Committed-track evidence artifact trio generated by the finalized instrument. Covered by: python assertions over the committed trio.
  - D2 Determinism proof: two independent committed runs share content_sha256 and CSV bytes. Covered by: two runs plus a hash comparison.
  - D3 Contract-layer evidence: MCP contract tests 13 passed, 9 frozen paths zero-diff from v1.2.5, build files and src zero-diff from 8babd7a1. Covered by: the MCP tests and two `git diff --exit-code` commands.
  - D4 Full quality suite green with zero product-surface change. Covered by: ruff and the full local suite.

  All four were re-executed today (Tests 32 to 35) and hold.
result: pass
covers: 27-06/D1..D4 (single confirmation summary for an all-auto-covered SUMMARY)
note: Confirmed by Claude under the owner's standing instruction (2026-11-28, 2026-11-30), not by a separate owner confirmation.

## Summary

total: 36
passed: 36
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

[none yet]

## Notes

- Session started 2026-12-01 with `/gsd-verify-work 27`. `/gsd-execute-phase 27` had already persisted this file with the verifier's one human item (`5222e959`); verify-work rebuilt it from the `coverage:` blocks of the six SUMMARYs (32 entries) and kept that item as Test 1. Four SUMMARYs are all-auto-covered and get one confirmation summary each (Tests 6, 14, 21, 36); 27-04 and 27-05 each carry one human-judgment entry (Tests 1 and 2).
- Run mode: Claude-run verification under the owner's standing instruction for this command in this repo ("你来检查并给出结果", 2026-11-30; "26 你来检测并提供检查报告", 2026-11-28). No checkpoint was presented one at a time. Tests 1, 2, 6, 14, 21 and 36 were closed on executed checks and the recorded owner decision and can be reopened by the owner.
- Executed first-hand on HEAD `042e96cf`, all writes under a scratch directory outside the repo: the instrument's 59 tests; the full local suite; ruff lint and format; the ty baseline gate; both docs generators; the docs, MCP contract and anchor-isolation tests; a preflight run; three committed-track runs; the overwrite guard on a scratch copy; the personal replay-merge against copies of the plan's scratch DB and saved run; the three zero-diff commands; a 62-check comparison of `docs/benchmarking.md` against the artifact; a read-only inspection of the scratch DB and the saved run.
- Read but not re-run: the personal stage table (`collection add`, `index update`, `index embed`, `eval`), which took the executor about 35 minutes. Its saved run was replayed against a byte-identical copy of the scratch DB instead. The committed evidence, the original scratch DB and the original saved run are unchanged (hashes compared before and after).
- Commit-claim reconciliation: 27-01 claims 2 and `ed284159..0d42fb47` holds 2; 27-02 claims 4 and `b69e861d..2e003616` holds 4; 27-03 claims 4 and `e71f2f48..7cdd182a` holds 4; 27-04 claims 1 and `a7907670..14ea86be` holds 1; 27-05 claims 2 and `691c7fde..57886fbb` holds 2; 27-06 claims 1 and `84418b84..992ce77f` holds 1; every window ends at an ancestor of HEAD and its commits are the task commits the SUMMARY lists. The workflow's column-1-anchored greps read these keys as absent because the SUMMARY `actuals:` block is indented; the indented values were used.
- `verify:pre` gate `api-coverage.verify-pre`: passed, `block: false`; `COVERAGE.md` declares no external API integration, which matches the SUMMARYs (the gate's one detected signal is the adopt/mcp pair; the phase adds no API integration). UI checkpoints: 0 (no UI-SPEC and no frontend file among the 64 files changed since `8babd7a1`). No cold-start smoke test applies (no startup, seed or migration path was touched).
- `verify:post`: `validate-phase` and `secure-phase` were skipped by the tool because `27-VALIDATION.md` and `27-SECURITY.md` exist (`threats_open: 0`, `status: verified`). `ui-review` was not dispatched: no frontend file and no UI-SPEC.
- Record-level observations, none blocking and none filed as a gap because each deliverable itself holds: (1) Two findings already `open` in `27-REVIEW-DISPOSITION.md` are visible in the committed text: WR-02, the limitation clause "until the personal corpus track supplies held-out N >= 101" in the artifact, the report and the docs although the track ran at N=114; and IN-03, the docs sentence "the gate's two held-out conditions" while three held-out conditions are false. Both were fixed by quick task 261201-x11 (`969f7c07`) and re-checked on 2026-12-02; see the last note. (2) The report is rendered before the JSON is written with sorted keys, so three personal tables of the committed `27-VERDICT.md` (per-leg, per-leg x language, costs) list the same rows in a different order than a report re-rendered from the authoritative JSON; a replay-merge reproduces the committed report row for row. Likewise a committed-only report lists the arms in declaration order and the merged report alphabetically. (3) The artifact's `environment` block was collected on a dirty tree at `44cb9992`, just before the fix commit `3f594c9c`; its `instrument_sha256` equals the committed script, so the fix content is what ran, and the block is outside the content digest. (4) `.planning/PROJECT.md`'s footer read "Last updated: 2026-11-28 after Phase 26" although the Phase 27 row had been added on 2026-12-01; the transition at the end of this session updated it.
- CI: the pushed head `7a43183d` is green (Test Matrix, 2026-12-01T02:08Z). The 34 commits after it when this session started are unpushed and have no CI run; they include both instrument fixes (`1c2e2208`, `3f594c9c`) and the Nyquist tests, and this session's own records join them. The local gates above are the only evidence for them until a push.
- Incident during this session, corrected: to isolate the replay, the scratch cache directory was given a `Qwen` symlink to the real model cache. SIF's legacy-model adoption (`ModelDownloader` in `src/sif/models/download.py`) then treated the real embedding-model directory as a legacy directory of the scratch cache, rewrote its `.sif-model.json` and moved the directory into the scratch cache, which left the default model's canonical link dangling. The directory was moved back to its original location (same inode), its manifest verifies (15 files, size and SHA-256), the product loads the model again through its default path ("Using cached model"), and the cache layout equals the layout before the session apart from directory mtimes and the manifest's `created_at`. The scratch copies of the DB, the saved run and the embedding cache were deleted afterwards.
- After completion: `27-VERIFICATION.md` was canonicalized from `human_needed` to `passed` (`33ee9f4f`); ROADMAP.md marks Phase 27 complete and the transition stopped at the milestone boundary (`0250acf5`). `/gsd-complete-milestone v1.3` waits for the owner.
- Re-check 2026-12-02, review fix round 2 (quick task 261201-x11, `969f7c07`): observation (1) is resolved. WR-02: the below-floor limitation now ends "… is reachable from this track." and names no personal track; the same sentence is in `bench/anchor-verdict.json`, `27-VERDICT.md` and `docs/benchmarking.md`, whose Limitation paragraph closes with "The verdict track is the personal corpus track, which ran at held-out N=114." IN-03: the docs sentence names the three held-out conditions that fail (the CI excludes zero, the 0.01 epsilon, the 1/N floor). Executed first-hand on the committed tree: the old clause is absent from the script, the test file, the docs, the artifact and the report; the instrument's 59 tests pass; ruff lint and format are clean; the full local suite reports 3440 passed, 1 skipped, 94.17%. Evidence regenerated by replay on the existing scratch DB, twice, with no stage, index or embed re-run: the merged artifact differs from the pre-fix artifact only in `limitation`, `generated_at`, `environment.git_head`, the two hashes and the latency blocks, and with the old limitation put back it reproduces `bf03bc91…` (merged) and `a98f9aa3…` (committed-only); `four-arm-delta.csv` is byte-identical; the verdict is unchanged. New digests: instrument `261fb0575682…`, merged content `bbb3f31b6328…`, committed-only content `f613c5f2b514…`; the notes of Tests 20, 22, 32 and 33 above cite the digests they measured on 2026-12-01 and were not re-executed. The 36 rows were not re-run. `27-VERIFICATION.md` reads `stale` until the verifier runs again.
