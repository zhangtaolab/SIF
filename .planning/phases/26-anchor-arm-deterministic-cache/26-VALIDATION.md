---
phase: "26"
slug: "anchor-arm-deterministic-cache"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-11-28"
---

# Phase 26 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
>
> **Validated 2026-11-30 — COMPLIANT.** All 11 requirements have automated verification. The audit found 7
> behaviors with no test that could fail; 14 tests were added for them. See "Audit Findings" below.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.3 + pytest-cov 7.1.0 (locked in `uv.lock`) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` (`addopts` carry `--cov=src/sif`; scoped runs need `--no-cov`) / `[tool.coverage.report]` (`fail_under = 90`) |
| **Quick run command** | `.venv/bin/python -m pytest tests/unit/search/test_anchor*.py tests/unit/mcp/test_backend_anchor.py tests/unit/cli/test_anchor_flag.py tests/unit/cli/test_anchor_cli.py tests/unit/config/test_settings_anchor.py tests/test_packaging_assets.py -q --no-cov` |
| **Full suite command** | `.venv/bin/python -m pytest` with `ruff check src tests`, `ruff format --check src tests`, `ty check src/sif`, `make docs-generate && git diff --exit-code docs/cli-reference.md docs/configuration.md` |
| **Estimated runtime** | ~2 s quick (98 passed); ~186 s full (3381 passed / 1 skipped at 94.18%, measured 2026-11-30) |

Local note: this machine's `.venv` has no `torch`, so the full suite is run as
`.venv/bin/python -m pytest --ignore=tests/unit/inference/test_reranker.py -q` (the fallback documented in
`26-04-SUMMARY.md`). The CI matrix is the authoritative full gate.

---

## Sampling Rate

- **After every task commit:** Run the quick run command
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 186 seconds

---

## Per-Task Verification Map

Task IDs follow the executed plans: `{phase}-{plan}-{task}`. All commands are run with `--no-cov`.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 26-01-01 | 01 | 1 | ANC-01, ANC-02 | T-26-01 | Default MATCH byte-identical; anchors sanitized whole and injected as OR alternatives only into the BM25 leg | unit (real FTS) | `pytest tests/unit/search/test_anchor_injection.py` | ✅ | ✅ green |
| 26-01-02 | 01 | 1 | ANC-03 | T-26-02 / T-26-03 | One shared `PREFIX_ROUTES`; MCP `anchor:` answers before `_ensure_embedder` and writes no `llm_cache` row | unit | `pytest tests/unit/mcp/test_backend_anchor.py tests/unit/search/test_hybrid.py` | ✅ | ✅ green |
| 26-01-03 | 01 | 1 | ANC-02, ANC-04 | T-26-01 | highlight and snippet use the original query; vector scores and the SC1 snapshot unchanged; `to_dict()` gains no anchor key | unit | `pytest tests/unit/search/test_anchor_rules.py tests/unit/search/test_anchor_injection.py tests/unit/search/test_bm25.py tests/unit/search/test_hybrid.py` | ✅ | ✅ green |
| 26-02-01 | 02 | 2 | GEN-02 (and the `SIF_ANCHOR_MAX_CALLS` budget) | T-26-07 | Cache row committed for other processes; the caller's open transaction is never committed; budget overrun raises `AnchorBudgetExceeded` | unit (real SQLite) | `pytest tests/unit/search/test_anchor_cache.py` | ✅ | ✅ green |
| 26-02-02 | 02 | 2 | GEN-01, GEN-03, GEN-04 | T-26-05 / T-26-06 / T-26-08 | `llama_cpp`/`jinja2` imported only at the call site; remote POST only after opt-in with a one-time disclosure; failures write no cache row | unit (injected fakes) | `pytest tests/unit/search/test_anchor_generator.py` | ✅ | ✅ green |
| 26-02-03 | 02 | 2 | CTR-04 | T-26-04 | Every Settings field is documented; `anchor_api_key` excluded from `repr` and `model_dump` | unit + gate | `pytest tests/unit/config/test_settings_anchor.py`; `make docs-generate && git diff --exit-code docs/configuration.md` | ✅ | ✅ green |
| 26-03-01 | 03 | 3 | ANC-01 | T-26-09 | ANCHOR route constructs no embedder; `--anchor` with rerank is rejected before any construction | unit + smoke (real CLI) | `pytest tests/unit/cli/test_anchor_flag.py tests/unit/cli/test_anchor_cli.py` | ✅ | ✅ green |
| 26-03-02 | 03 | 3 | GEN-03, CTR-04 | T-26-10 | `--explain` anchor line on stderr only; stdout JSON unchanged; DYM and history receive the original query | unit + gate | `pytest tests/unit/cli/test_anchor_flag.py tests/unit/cli/test_search.py`; `make docs-generate && git diff --exit-code docs/cli-reference.md` | ✅ | ✅ green |
| 26-04-01 | 04 | 4 | ANC-05 | T-26-11 | Guard default off with a byte-identical baseline; multi-word anchors judged as one phrase | unit (real FTS) | `pytest tests/unit/search/test_anchor_vocab_guard.py` | ✅ | ✅ green |
| 26-04-02 | 04 | 4 | ANC-05 (MCP) | T-26-13 | MCP guard filters in memory: no cache write, no embedder | unit | `pytest tests/unit/mcp/test_backend_anchor.py` | ✅ | ✅ green |
| 26-04-03 | 04 | 4 | CTR-03, CTR-04 | T-26-12 | No GGUF under `src/sif`, in `pyproject.toml`, or tracked; license notice and guard deviation stated in the user docs | static + gate + CI | `pytest tests/test_packaging_assets.py tests/test_docs.py`; full suite at ≥90% coverage; CI matrix | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/unit/search/test_anchor_rules.py` — deterministic query-only rule-anchor table (ANC-01, ANC-02, ANC-03)
- [x] `tests/unit/search/test_anchor_cache.py` — `llm_cache` namespace, key composition, cross-process hits (GEN-02, GEN-03)
- [x] `tests/unit/search/test_anchor_generator.py` — frozen prompt and parser, fake generators, fail-open, remote disclosure (GEN-01, GEN-03, GEN-04)
- [x] `tests/unit/cli/test_anchor_flag.py` — `--anchor` routing, zero-construction, `--explain` (ANC-01, GEN-03)
- [x] `tests/unit/search/test_anchor_injection.py` — OR-alternative FTS MATCH, highlight and snippet isolation (ANC-01, ANC-02)
- Added during execution: `tests/unit/mcp/test_backend_anchor.py` (ANC-03, ANC-05), `tests/unit/search/test_anchor_vocab_guard.py` (ANC-05), `tests/test_packaging_assets.py` (CTR-03), `tests/unit/config/test_settings_anchor.py` (CTR-04)
- Added by the 2026-11-30 validation: `tests/unit/cli/test_anchor_cli.py` (real-CLI smoke for `--anchor`)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Real GGUF `AnchorGenerator` end-to-end (LFM3-1.7B-Q4_K_M) | GEN-01, GEN-04 | Model is user-downloaded, opt-in, never in wheel/sdist; the locked 0.3.35 cannot load `lfm3` | With a compatible `llama-cpp-python` (0.3.37 or newer) in an isolated venv and a user-supplied GGUF path, run one greedy generation through the CLI and confirm at most 10 deduplicated terms via the `--explain` line; record in phase evidence, not CI. The call contract (`embedding=False`, explicit chat template, greedy parameters, deadline) is automated with injected `llama_cpp` fakes. |
| Real remote OpenAI-compatible endpoint egress disclosure | GEN-04 | Requires an external endpoint and explicit opt-in; the local-first default makes no network call | Configure a remote backend explicitly, confirm the one-time stderr notice names the base URL and that query text is sent only after opt-in; no CI network call. The disclosure and the no-socket default are automated with an injected transport. |
| Legal sufficiency of the LFM Open License v1.0 notice | CTR-03 | Whether a paraphrase of a license clause is adequate is a human judgment | Read the user docs and PROJECT.md Key Decisions; confirm the $10M revenue threshold and redistribution obligations are stated. The notice's presence in the user docs is pinned by `tests/test_packaging_assets.py`. |

*Every requirement has automated verification; these rows are real-environment and legal checks that supplement it.*

---

## Audit Findings (2026-11-30)

Result of `/gsd-validate-phase 26` (State A — audit of the existing strategy). The seeded map used research-level task
IDs and `⬜ pending` statuses; it is rebuilt above from the executed plans. Seven behaviors were correct in the
implementation but had no test that could fail. Each was filled with a test, and each new test was shown to fail
under an in-process mutation of the implementation it guards (repository files untouched):

| # | Task | Requirement | Behavior that was unpinned | Test added |
|---|------|-------------|----------------------------|------------|
| G1 | 26-01-01 | ANC-01 | The anchor arm observably widens recall. The existing parity test only asserted a subset, which also passes when anchors do nothing | `test_anchor_injection.py::test_anchor_prefix_retrieves_documents_the_plain_query_misses` |
| G2 | 26-01-02, 26-03-01 | ANC-03 | Settings never bypass `SearchOptions`: a non-anchor route leaves an armed or configured resolver untouched | `test_anchor_injection.py::test_non_anchor_routes_never_consult_the_resolver`; `test_anchor_flag.py::test_configured_generator_is_not_consulted_off_the_anchor_route` |
| G3 | 26-03-01 | ANC-01 | `--anchor` through the real CLI on a real index (only a mocked pipeline was tested) | new `test_anchor_cli.py` (3 tests) |
| G4 | 26-02-01 | GEN-01, GEN-02 | The cache key is scoped to model id, backend, prompt version and the normalized query | `test_anchor_cache.py` (3 tests) |
| G5 | 26-02-02 | GEN-01 | The frozen prompt text is bound to its version; only the version string was pinned | `test_anchor_generator.py::test_prompt_text_is_frozen_with_its_version` |
| G6 | 26-04-01 | ANC-05 | The guard judges a multi-word anchor as one phrase | `test_anchor_vocab_guard.py::test_guard_judges_a_multi_word_anchor_as_one_phrase` |
| G7 | 26-04-03 | CTR-03, ANC-05 | The license notice and the guard's documented default and deviation stay in the user docs | `test_packaging_assets.py` (2 tests) |

Evidence: 13 test functions (14 test items) added; 98 tests in the 10 Phase 26 test files pass; full local fallback
suite `3381 passed, 1 skipped` at 94.18% coverage; `ruff check` and `ruff format --check` clean. Mutation check:
with one implementation behavior broken at a time (in process, no repository file edited), every new test failed.
Under the same mutation all pre-existing tests in the file stayed green for G2 (pipeline route), G4, G5, G6 and G7,
and for G1 the two pre-existing end-to-end parity tests stayed green, so the gaps were real rather than redundant
coverage.

Two record notes came out of the same audit:

1. **`26-REVIEW.md` INFO-1 overstates the guard's behavior.** Its mechanism is right (a multi-word anchor is probed
   as one quoted phrase), but "always dropped" and "absent from any corpus" are not: on the 150-document bench corpus
   the guard keeps `machine learning`, `neural networks`, `deep learning` and `深度学习`. A phrase anchor is dropped
   only when the phrase itself is absent, even if every token is present. G6 pins the real semantics for the Phase 27
   A/B; the correction is recorded in `26-REVIEW-DISPOSITION.md`.
2. **GEN-02's `bench --sweep` clause is verified at the resolver contract.** `test_grid_sweep_generates_once_per_query`
   drives the real `iter_grid()` enumeration (45 configurations) through `AnchorResolver`. The `bench --sweep`
   command does not evaluate the anchor arm in this phase; that wiring and its end-to-end call count belong to
   Phase 27 (EVL-01 to EVL-04).

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 186s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-11-30 — COMPLIANT

## Validation Audit 2026-11-30

| Metric | Count |
|---|---|
| Gaps found | 7 |
| Resolved | 7 |
| Escalated | 0 |
| Tasks | 11 |
| Tests added | 14 |

## Validation Audit 2026-12-01

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
| Tasks | 11 |
| Tests added | 0 |
