---
phase: "27"
slug: "evidence-gate-verdict"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-30"
---

# Phase 27 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.3 + pytest-cov 7.1.0 |
| **Config file** | `pyproject.toml` → `[tool.pytest.ini_options]` (`addopts = --cov=src/sif ...`), `[tool.coverage.report] fail_under = 90` |
| **Quick run command** | `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py tests/unit/search/test_bench_snapshot.py -q --no-cov` |
| **Full suite command** | `.venv/bin/python -m pytest -q` (the `.venv` lacks `torch`, so use the pytest fallback rather than `make test`) |
| **Estimated runtime** | ~60 seconds (quick) |

---

## Sampling Rate

- **After every task commit:** Run `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py tests/unit/search/test_bench_snapshot.py -q --no-cov`
- **After every plan wave:** Run `.venv/bin/python -m pytest -q`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

Task IDs and plan/wave columns are provisional: they follow the researcher's recommended decomposition (`27-01` Wave 1 → `27-02` Wave 2 and `27-03` Wave 3 → `27-04` Wave 4) and are reconciled against the written PLAN.md files by `/gsd-validate-phase 27`. Threat refs are assigned when each PLAN.md gets its `<threat_model>` block.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 27-01-01 | 01 | 1 | EVL-01 | TBD in PLAN.md | Frozen fixture is read, never written | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_committed_four_arms_evaluate_on_frozen_fixture -q --no-cov` | ❌ W0 | ⬜ pending |
| 27-01-01 | 01 | 1 | EVL-01 | TBD in PLAN.md | `anchor:` route is not reinterpreted on personal query text | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_anchor_route_equals_literal_anchor_terms -q --no-cov` | ❌ W0 | ⬜ pending |
| 27-01-02 | 01 | 1 | EVL-02 | — | N/A | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_recall_at_10_uses_positive_grade_denominator -q --no-cov` | ❌ W0 (metric itself covered in `test_benchmark_metrics.py`) | ⬜ pending |
| 27-01-02 | 01 | 1 | EVL-02 | — | N/A | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_diagnostic_arm_gain_gap -q --no-cov` | ❌ W0 | ⬜ pending |
| 27-01-03 | 01 | 1 | EVL-03 | — | N/A | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_committed_heldout_gate_is_structurally_unadmissible -q --no-cov` | ❌ W0 (gate itself covered in `test_personal_bench.py`) | ⬜ pending |
| — (existing) | — | — | EVL-03 | — | N/A | unit | `pytest tests/unit/search/test_personal_bench.py -q --no-cov` | ✅ existing | ✅ green |
| 27-01-04 | 01 | 1 | EVL-04 | TBD in PLAN.md | No fabricated per-language rows or cost numbers | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_per_language_is_insufficient_and_costs_are_zero -q --no-cov` | ❌ W0 | ⬜ pending |
| 27-01-04 | 01 | 1 | EVL-04 | — | N/A | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_latency_fields_are_present_and_non_negative -q --no-cov` | ❌ W0 | ⬜ pending |
| 27-01-05 | 01 | 1 | EVL-05 | — | N/A | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_tuning_rank_tie_rule_is_strict_at_epsilon -q --no-cov` | ❌ W0 | ⬜ pending |
| 27-01-05 | 01 | 1 | EVL-05 | — | N/A | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_default_hybrid_arm_reproduces_snapshot -q --no-cov` | ❌ W0 (related `test_bench_snapshot.py` exists) | ⬜ pending |
| 27-01-05 | 01 | 1 | EVL-05 | TBD in PLAN.md | Personal paths / query text are not leaked into artifacts | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_artifact_and_csv_are_same_source -q --no-cov` | ❌ W0 | ⬜ pending |
| 27-01-05 | 01 | 1 | EVL-05 | TBD in PLAN.md | Artifact overwrite is guarded by track identity | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_overwrite_guard_refuses_different_track -q --no-cov` | ❌ W0 | ⬜ pending |
| 27-01-05 | 01 | 1 | EVL-05 | TBD in PLAN.md | Missing evidence is never turned into a verdict | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_absent_personal_corpus_is_insufficient -q --no-cov` | ❌ W0 | ⬜ pending |
| — (existing) | 04 | 4 | CTR (inherited) | TBD in PLAN.md | MCP 7 tools / 5 wire goldens / 13 runtime deps unchanged | unit | `pytest tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py -q --no-cov` | ✅ existing (`13 passed`) | ✅ green |
| — (existing) | 04 | 4 | CTR (inherited) | TBD in PLAN.md | Default path imports no anchor module; default MATCH byte-identical | unit | `pytest tests/unit/search/test_anchor_injection.py -q --no-cov` | ✅ existing | ✅ green |
| — (existing) | 04 | 4 | ROADMAP SC4 (docs) | — | N/A | unit / CLI | `pytest tests/test_docs.py -q --no-cov` ; `make docs-generate && git diff --exit-code docs/cli-reference.md docs/configuration.md` | ✅ existing | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/unit/scripts/test_four_arm_eval.py` — the 12 tests listed above for EVL-01..05
- [ ] `tests/unit/scripts/__init__.py` — already exists; reuse the spec-loading pattern from `test_chunk_sweep.py` (`_load_module`)
- [ ] No new shared fixture: `tests.support.bench.build_bench_db` + `ConceptEmbedder` are the substrate and the fixture is the frozen pack
- [ ] Framework install: none — pytest and sqlite-vec are present

*The Wave 0 tests land with plan `27-01` (Wave 1), which creates the instrument they exercise.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Personal-corpus run (`sif eval --personal --min-heldout 101`, then the four arms in literal mode) | EVL-01, EVL-03, EVL-04, EVL-05 | Needs a user-approved corpus and a real embedder; both are absent in this environment (the Phase 24 corpus path no longer exists, the model cache is empty before the run). Absence is the `insufficient-evidence` path, not a test failure. | Run by plan `27-04`: the operator chose option A (approved corpus + operator-supplied interpreter) and the personal stage table ran end to end, exit 0. The artifact records `tracks.personal_corpus.status: ran` with held-out N=114 (clears the 101 floor), corpus label `ScholarCopilot-Dev`, fingerprint `ac774aa32bb394d2`; the merged verdict is `keep-default` / `evidence_status: sufficient`. |
| Deterministic rerun of the committed-track artifacts | EVL-01, EVL-03, EVL-05 | Byte-identical JSON/CSV on a rerun is asserted by SHA-256 in the task verify, not by a pytest test. | Recorded by plan `27-06`: two independent committed-track runs to separate output directories produced the same `reproducibility.content_sha256` (`ef267c09e6a9…`) and a byte-identical `four-arm-delta.csv`; latency and timestamps are excluded from the content digest. |
| p50/p95 latency values | EVL-04 | Latency is not deterministic, so it is recorded as a local observation and never asserted in CI. | Inspected in the artifact: the `latency` block is present for the committed and personal tracks, `latency.reproducible` is `false`, `latency.observation` reads `local, hardware-dependent; recorded, never asserted`, and every p50/p95/cold-start value is non-negative. |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 60s (quick run: 45 passed in 10.60 s)
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
