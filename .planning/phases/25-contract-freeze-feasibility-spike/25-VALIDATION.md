---
phase: "25"
slug: "contract-freeze-feasibility-spike"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: false
wave_0_complete: true
created: "2026-11-28"
---

# Phase 25 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Honest framing (from 25-RESEARCH.md `## Validation Architecture`): this phase adds
> **no pytest guards and no `src/sif` code**, so most verification is artifact / command-output based.
>
> **Validated 2026-11-30 — PARTIAL.** Two of six tasks have durable automated verification; the other four are
> manual-only by design (human-supplied GGUF, gitignored scratch scripts, living `STATE.md`). The phase's conclusions
> were re-run on 2026-11-30 and still hold. See "Audit Findings" below.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.3 + pytest-cov 7.1.0 (locked in `uv.lock`; unchanged since v1.2.5) |
| **Config file** | `pyproject.toml` → `[tool.pytest.ini_options]` (`addopts` include `--cov=src/sif`; `[tool.coverage.report]` `fail_under=90`) |
| **Quick run command** | `.venv/bin/python -m pytest tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py -q --no-cov` |
| **Full suite command** | `.venv/bin/python -m pytest -q` (not required for this phase: it changes no file under `src/`, `tests/`, `pyproject.toml`, or `uv.lock`) |
| **Estimated runtime** | ~1 s (measured 2026-11-30: 13 passed for the two contract files with `--no-cov`) |

---

## Sampling Rate

- **After every task commit:** `shasum -a 256` over any touched freeze file (expect no change); run the quick pytest command when a CTR task is in scope.
- **After every plan wave:** recompute the full 11-file SHA-256 manifest and diff against the start manifest; quick pytest command green.
- **Before `/gsd-verify-work`:** start manifest == end manifest; both pytest files green; `git status --porcelain` shows only `M .planning/STATE.md` (session record) + the 3 D-16-whitelisted untracked planning docs; `src/`, `tests/`, `pyproject.toml`, `uv.lock` zero diff.
- **Max feedback latency:** ~60 seconds

---

## Per-Task Verification Map

Task IDs follow the executed plans: `{phase}-{plan}-{task}`.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 25-01-01 | 01 | 1 | SPK-01 | T-25-01 / T-25-02 | `--model-path` validated as an existing absolute `.gguf` larger than 100 MB; no copy inside the repository | manual / artifact | `test -s .planning/tmp/phase-25/model-path.txt` (gitignored scratch; plan-time only) | N/A — scratch | ⚠️ manual |
| 25-01-02 | 01 | 1 | SPK-01 (+ phase-start freeze, D-10/D-12) | T-25-01 / T-25-02 / T-25-SC | Native load runs in a subprocess of a throwaway venv; `pyproject.toml`, `uv.lock`, `src/`, `tests/` untouched | manual / artifact | python asserts over scratch `compat_result.json` and the 11-line start manifest | N/A — scratch | ⚠️ manual |
| 25-01-03 | 01 | 1 | SPK-02 | T-25-03 / T-25-05 | Tuning-only split; no gold/title reads; `SIF_DB_PATH` confined to `.planning/tmp/phase-25/` | artifact (script is gitignored scratch, D-13) | `.venv/bin/python .planning/tmp/phase-25/spike_delta.py --fixture … --anchor-table … --out …` (two runs, identical) | N/A — scratch | ✅ re-run 2026-11-30 |
| 25-02-01 | 02 | 2 | CTR-01 / CTR-02 | T-25-06 / T-25-09 | 5 goldens + 7 tools + `QueryInput` + 13 runtime dependencies unchanged | unit (existing) | `.venv/bin/python -m pytest tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py -q --no-cov` | ✅ existing | ✅ green (13 passed, 2026-11-30) |
| 25-02-02 | 02 | 2 | CTR-01 / CTR-02 (+ SPK-02 evidence trio, D-14) | T-25-06 / T-25-10 | `bench/spike-verdict.json` is the single source for the CSV and the report; no absolute path in committed evidence | artifact (committed files) | python asserts over `bench/spike-verdict.json` + `bench/spike-delta.csv`; `gsd-tools check api-coverage-verify-pre 25-contract-freeze-feasibility-spike` | ✅ committed | ✅ re-run 2026-11-30 |
| 25-02-03 | 02 | 2 | SPK-03 | T-25-08 | Verdict crosses into state only through `gsd-tools state record-session`; no half-finished code | artifact (git history) | `test ! -e 25-SPIKE-VERDICT.md`; `git show d86eaa2:.planning/STATE.md \| grep 'directional signal recorded'` | ✅ committed | ✅ recorded at `d86eaa2` |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ manual-only (no durable automated test; see Manual-Only Verifications)*

---

## Wave 0 Requirements

**None — existing infrastructure covers all phase requirements.** This phase deliberately adds no test files, no fixtures, and no `src/sif` code. The only "framework" needs are `shasum`, `git`, the existing pytest pair, and `gsd_run state record-session`, all present.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| GGUF availability + actual generation text | SPK-01 | D-01 forbids download; the file is human-supplied. The probe scripts and both throwaway venvs are gitignored scratch (D-03, D-13), so no repository test can run them | `.venv/bin/python .planning/tmp/phase-25/spike_compat.py --rerun-only --model-path "$(cat .planning/tmp/phase-25/model-path.txt)"`; expect `probe-rerun.json` to report `generation_non_empty: true` and a chat template. Recorded evidence (re-read 2026-11-30, not re-generated): locked 0.3.35 `load-error` (`ValueError`; native `unknown model architecture: 'lfm3'`), isolated 0.3.37 `loaded` with non-empty greedy text. The GGUF and the 0.3.37 venv were still present on this machine on 2026-11-30. |
| Isolated-venv 0.3.37 upgrade + embed/rerank impact | SPK-01 | Needs the cross-version Qwen3-Embedding GGUF and both throwaway venvs (D-03) | Run the embed probes in both venvs; expect a 1024-dimension `.embed()` vector under `embedding=True` (verdict `compatibility.embed_rerank`). Re-read 2026-11-30: `embed_dimension` 1024 for both 0.3.35 and 0.3.37. |
| Delta table reproduction | SPK-02 | `spike_delta.py` and the raw results are gitignored scratch (D-13); the phase adds no `tests/` file (D-16) | Follow `## Reproduction runbook` in `25-CONTRACT-FREEZE.md`. Expect two identical runs whose 36 rows equal `bench/spike-verdict.json` and `bench/spike-delta.csv` (mean +0.130203, helped 6 / hurt 0 / unchanged 30, `directional-signal`). **Re-confirmed by the orchestrator on 2026-11-30 on the post-Phase-26 code:** two fresh runs were identical and row-for-row equal to the committed evidence. |
| Stop/go verdict through the state seam | SPK-03 | `STATE.md` is living state that later sessions rewrite; the durable record is git history | `test ! -e 25-SPIKE-VERDICT.md` (correct for the directional branch) and `git show d86eaa2:.planning/STATE.md \| grep 'directional signal recorded'`. The no-signal archival branch was not exercised because the verdict was directional; its mechanism is specified in 25-02 Task 3. |
| Byte-identity of the frozen contract files | CTR-01 / CTR-02 | The START/END SHA-256 manifests are point-in-time evidence, and two of the 11 files changed after the phase by an owner decision | The 9 MCP/golden/test paths must still match the START manifest (true on 2026-11-30). `pyproject.toml` and `uv.lock` differ from v1.2.5 only by the Python 3.10 removal approved on 2026-11-28 (see the override in `26-VERIFICATION.md`). The semantic facts were re-checked on 2026-11-30 against the recorded `contract_facts`: 7 tools in pinned order, `QueryInput` fields with no `anchor` field, 5 goldens, 13 runtime dependencies, `llama-cpp-python>=0.3.35` in the `all` extra, `0.3.35` lock resolution — all identical. |

---

## Audit Findings (2026-11-30)

Result of `/gsd-validate-phase 25` (State A — audit of the existing strategy). The phase's conclusions stand; four record-level observations came out of re-running the plans' own verify commands:

1. **Gaps left manual-only (owner's choice).** SPK-01, SPK-02 and SPK-03 have no test in the suite. They cannot get one without committing the throwaway scripts or coupling the product test suite to `.planning/` evidence paths, which `/gsd-complete-milestone` relocates at archive time. The verdict is therefore `validated` + `nyquist_compliant: false` (PARTIAL).
2. **The freeze gate's directory-wide pathspec no longer passes.** Plan 25-02 Task 1 runs `git diff --exit-code v1.2.5..HEAD -- pyproject.toml uv.lock src/sif/mcp/ tests/unit/mcp/`. At HEAD this is non-empty for two reasons that are not contract changes: `pyproject.toml` and `uv.lock` differ by the owner-approved Python 3.10 removal, and Phase 26 added the new test file `tests/unit/mcp/test_backend_anchor.py` under `tests/unit/mcp/`. The 11-file contract itself is intact as described in the last Manual-Only row.
3. **The stop/go assertion reads living state.** Plan 25-02 Task 3 asserts `'directional signal recorded' in STATE.md`. That held on 2026-11-28 and no longer holds because later sessions rewrote `STATE.md`. The record survives in commit `d86eaa2`; use the git-history form above.
4. **One verify command reads the wrong key.** Plan 25-02 Task 1's last automated command asserts `d['manifests_match']`, but the generated `contract-facts.json` stores that flag under `manifests.manifests_match`, so the command raises `KeyError` as written. The fact is true and independently confirmed: START and END manifests are byte-identical (11 lines) and `contract_freeze.match` is `true` in the committed verdict.
5. **Test infrastructure table corrected.** The seeded table named pytest 9.2.0 and pytest-cov 7.17.5; `uv.lock` pins 9.0.3 and 7.1.0 at both v1.2.5 and HEAD.

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies (plan 25-01 Task 1 additionally carries a `<human-check>` for the user-supplied model path)
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references (none — no Wave 0)
- [x] No watch-mode flags
- [x] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter — **not met**: SPK-01, SPK-02 and SPK-03 are manual-only

**Approval:** validated 2026-11-30 — PARTIAL (2 tasks with durable automated verification, 4 manual-only)

## Validation Audit 2026-11-30

| Metric | Count |
|---|---|
| Gaps found | 3 |
| Resolved | 0 |
| Escalated | 3 |
| Tasks | 6 |
| Covered | 2 |
| Manual-only tasks | 4 |
