---
phase: 26-anchor-arm-deterministic-cache
verified: 2026-12-01T23:52:11Z
status: passed
score: 7/7 must-haves verified (1 accepted by override)
covered_files:
  - .github/workflows/test-matrix.yml
  - .planning/PROJECT.md
  - .planning/REQUIREMENTS.md
  - .planning/ROADMAP.md
  - .planning/phases/26-anchor-arm-deterministic-cache/26-01-PLAN.md
  - .planning/phases/26-anchor-arm-deterministic-cache/26-01-SUMMARY.md
  - .planning/phases/26-anchor-arm-deterministic-cache/26-02-PLAN.md
  - .planning/phases/26-anchor-arm-deterministic-cache/26-02-SUMMARY.md
  - .planning/phases/26-anchor-arm-deterministic-cache/26-03-PLAN.md
  - .planning/phases/26-anchor-arm-deterministic-cache/26-03-SUMMARY.md
  - .planning/phases/26-anchor-arm-deterministic-cache/26-04-PLAN.md
  - .planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md
  - docs/changelog.md
  - docs/cli-reference.md
  - docs/configuration.md
  - docs/search-algorithms.md
  - pyproject.toml
  - scripts/generate_config_ref.py
  - src/sif/cli/commands/search.py
  - src/sif/config/settings.py
  - src/sif/core/models.py
  - src/sif/mcp/backend.py
  - src/sif/search/anchor.py
  - src/sif/search/bm25.py
  - src/sif/search/hybrid.py
  - tests/test_packaging_assets.py
  - tests/unit/cli/test_anchor_cli.py
  - tests/unit/cli/test_anchor_flag.py
  - tests/unit/cli/test_search.py
  - tests/unit/config/test_settings_anchor.py
  - tests/unit/mcp/test_backend_anchor.py
  - tests/unit/search/test_anchor_cache.py
  - tests/unit/search/test_anchor_generator.py
  - tests/unit/search/test_anchor_injection.py
  - tests/unit/search/test_anchor_rules.py
  - tests/unit/search/test_anchor_vocab_guard.py
  - tests/unit/search/test_bm25.py
  - tests/unit/search/test_hybrid.py
  - uv.lock
covered_digest: "v4:sha256:2328f79d9bb6d038ae3707dae5e93a597e431afaed128d2a041240da0f4835f9"
behavior_unverified: 0
overrides_applied: 1
overrides:
  - must_have: "11 个冻结路径自 v1.2.5 起无 diff（CTR-04 本地全量门禁的一部分）"
    reason: "The owner removed Python 3.10 support during the phase session (directed 2026-11-28T12:31:40Z; an execution plan disclosing the frozen-path effect was approved at 2026-11-28T13:04:34Z). Re-checked this run against tag v1.2.5 (6c25e88d): 9 of the 11 frozen paths are still zero-diff — src/sif/mcp/protocol.py, src/sif/mcp/tools.py, tests/unit/mcp/test_packaging.py, tests/unit/mcp/test_wire_transcripts.py, and the 5 wire goldens. pyproject.toml differs only in requires-python '>=3.10'→'>=3.11' and the dropped 'Programming Language :: Python :: 3.10' classifier. An independent package-name set diff of uv.lock shows the only names absent at HEAD vs v1.2.5 are exceptiongroup and backports-asyncio-runner (both <3.11-only backports); no package name was added. The MCP contract is byte-unchanged (7 tools, QueryInput without an anchor field, 13 contract tests green); no runtime dependency was added. Recorded in .planning/PROJECT.md Key Decisions and .planning/STATE.md; 8-cell CI run 46144675032 (e2033ecd) and post-change 6-cell runs 46149558169 (8babd7a1) / 46151455115 (40795889) are green."
    accepted_by: "Tao Zhang (owner)"
    accepted_at: "2026-11-28T13:04:34Z"
re_verification:
  previous_status: passed
  previous_score: 6/6
  gaps_closed: []
  gaps_remaining: []
  regressions: []
advisory:
  - finding: "`ty check src/sif` reports 14 diagnostics on the current tree"
    category: other
    reason: "All 14 are in src/sif/embedding/embedder.py and src/sif/search/rerank.py, which are byte-identical to v1.2.5 (zero diff). The post-phase .venv rebuild (Python 3.13.18, sentence-transformers 5.4.1) changed the library type surface; ty was green at the phase's own 2026-11-30 verification. `ty check` scoped to every Phase-26-touched file passes. Not attributable to Phase 26 and not part of ROADMAP SC5."
    evidence_status: "deterministic (zero-diff proof + scoped ty run)"
---

# Phase 26: Anchor Arm + Deterministic Cache — Verification Report

**Phase Goal:** 交付默认关闭、可缓存、失败回退的 `anchor:` 检索臂与本地可选生成器，不新增 runtime 依赖、不动 MCP schema。
**Verified:** 2026-12-01T23:52:11Z
**Status:** passed
**Re-verification:** Yes — regeneration. The preceding report (`2026-11-30T11:24:28Z`, `status: passed`, 6/6) predates the Phase 27 execution and its records. `git diff --stat b91aad09..HEAD -- src scripts docs pyproject.toml uv.lock .github tests/...` shows **no product source change**: only `docs/search-algorithms.md` (+8/−4, Phase 27's verdict wording), `docs/changelog.md` (+1), and the new `scripts/four_arm_eval.py`. The Phase 26 test corpus is unchanged since `c1bfdba2`. This run nevertheless re-derived every truth from current-HEAD source, named tests, and independent probes; it did not rely on the prior report.

## Goal Achievement

### Observable Truths

Must-haves are the 5 ROADMAP success criteria (the contract, non-negotiable) plus two plan-level truths: the CTR-04 frozen-path clause and the CTR-04 local quality gate. The plan-level truths that merely restate a roadmap SC are folded into that SC's row (roadmap wording kept).

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `sif search query --anchor` / `anchor:` triggers anchor-enhanced BM25; anchors enter only the BM25 leg; snippets/highlights use the original query; off-flag behavior byte-identical to v1.2.5 with zero construction / zero model load (ROADMAP SC 1; ANC-01/02/03/04) | ✓ VERIFIED | `src/sif/core/models.py:92` (`ANCHOR`), `:386-393` (`anchor_terms: list[str] | None = None`; no `anchor_enabled`/`anchor_mode`); `src/sif/search/hybrid.py:43-49` (one module-level `PREFIX_ROUTES`, `anchor:` appears once), `:384-394` (ANCHOR is one `self.hybrid.bm25.search` leg; `replace(options, anchor_terms=...)`; snippets from `parsed_query`), `:559-575`, `:584-596`; `src/sif/search/bm25.py:259-281` (OR-alternative form; no anchors → byte-identical base), `:307-339` (highlight uses original `query`); `src/sif/mcp/backend.py:34`, `:206-235`; `src/sif/cli/commands/search.py:1122` (`--anchor`), `:1189`, `:1267-1322` (route-first; ANCHOR sets `manager=None`/no `from_settings`; `--anchor`+rerank rejected before construction), `:1317-1319` (`AnchorResolver` only on the anchor route), `:1395`, `:1403-1422`. Independent probe: importing `sif.search.hybrid` leaves `sif.search.anchor` unimported (False); `_build_fts_query(q) == _build_fts_query(q, None) == _build_fts_query(q, [])` → `"machine"* AND "learning"*`; anchored → `("machine"* AND "learning"*) OR "deep learning"*`; `SearchResult.to_dict()` has no anchor key. Named tests passed (16/16 explicit behavioral run): `test_anchor_route_loads_no_embedder[gguf/openai]`, `test_configured_generator_is_not_consulted_off_the_anchor_route[gguf/openai]`, `test_anchor_flag_widens_recall_over_the_bm25_baseline`, `test_anchor_route_runs_without_loading_an_embedder`, plus the rest of the 454-test targeted suite including `test_highlights_use_the_original_query`, `test_snippets_use_the_original_query_terms`, `test_prefix_routes_shared_table_has_anchor`, `test_anchor_terms_reach_the_bm25_leg_in_hybrid_mode`, `test_anchor_terms_leave_vector_scores_unchanged`. |
| 2 | Repeating one query makes zero generator calls; a 45-config sweep over N queries makes N calls (frozen prompt / greedy / ≤10 terms / dedupe) (ROADMAP SC 2; GEN-01/02) | ✓ VERIFIED | `src/sif/search/anchor.py:256-258` (`PROMPT_VERSION="anchor.v1"`, `MAX_ANCHOR_TERMS=10`, `CACHE_RESPONSE_VERSION=1`), `:266-272` (frozen template), `:400-422` (`parse_terms`: strips numbering/bullets/quotes, drops empty/>64 chars/>6 words/pure-punct, dedupes, caps at 10), `:365-378` (namespace + sha256 key over prompt version/model/backend/normalized query), `:644-681`/`:718-820` (resolve → cache miss → one generate → `.set` on success only; commit only own write), `:522-561` (local generator `temperature=0.0/top_k=1/repeat_penalty=1.0` + deadline). Rule table parity with the Phase 25 artifact confirmed independently: phrases 15/15, tokens 72/72, cjk 9/9, compounds 2/2. Named behavioral tests passed: `test_grid_sweep_generates_once_per_query` (real `iter_grid()`, 45 configs), `test_same_resolver_second_resolve_hits_cache`, `test_second_independent_connection_hits_the_committed_row`, `test_prompt_identity_is_frozen`, `test_prompt_text_is_frozen_with_its_version`, `test_expired_cache_row_regenerates`, `test_cache_is_scoped_to_model_id_and_backend`, `test_prompt_version_bump_invalidates_cached_rows`, `test_cache_key_uses_the_normalized_query`. |
| 3 | Generator timeout/failure fail-opens to original-query results, no retry storm, user sees the reason; fail-open fallback is reproducible (ROADMAP SC 3; GEN-03) | ✓ VERIFIED | `anchor.py:783-797` (`_failed` latch → `terms=[]` + `fallback_reason`, no retry), `:762-767` (`_warn_once` per reason), `:798-820` (no cache write on failure; `.set` only after success), `:736-742` (`AnchorBudgetExceeded` raised, not swallowed), `:522-561` (deadline → `AnchorGenerationFailed("timeout")`); `search.py:1413-1422` (`--explain` stderr `anchor: backend/calls/hits/fallback`; stdout unchanged). Named tests passed: `test_fail_open_matches_lex_and_warns_once`, `test_generation_failure_writes_no_row_and_latches`, `test_budget_exceeded_is_a_hard_failure`, `test_local_generator_deadline_raises_timeout`, `test_gen03_fallback_reason_is_visible`, `test_anchor_route_runs_without_loading_an_embedder` (exact stderr line + pure JSON stdout). |
| 4 | No external request unless explicitly opt-in remote backend; remote opt-in discloses query-text egress; vocab guard is an independent A/B (ROADMAP SC 4; GEN-04, ANC-05) | ✓ VERIFIED | `anchor.py:274` (`_ANCHOR_BACKENDS={rules,gguf,openai}`), `:636-637` (default `rules`), `:430-435` (`_warn_egress_once` per base_url), `:702-715` (openai only when explicitly configured), `:564-613` (stdlib `urllib` POST), `:491-518` (lazy `llama_cpp`/`jinja2` at the generator call site), `:725-734` (`_apply_vocab_guard`), `:349-362` (`filter_known_terms`); `bm25.py:283-299` (`term_in_index` porter/CJK probe); `backend.py:224-233` (guard filters in memory, no cache/embedder); `settings.py:266-270` (`anchor_vocab_guard: bool = Field(default=False)`); `docs/search-algorithms.md:340-347`. Independent probe: default `anchor_backend == "rules"`, `anchor_vocab_guard is False`; importing `sif.search.anchor` leaves `llama_cpp`/`jinja2` unimported (both False). Named tests passed: `test_default_and_remote_fake_paths_open_no_socket`, `test_openai_egress_is_disclosed_once_per_base_url`, `test_guard_defaults_off_and_keeps_rule_baseline`, `test_guard_on_filters_rule_anchors_to_known_terms`, `test_guard_on_filters_cached_terms_without_changing_cache`, `test_guard_judges_a_multi_word_anchor_as_one_phrase`, `test_vocab_guard_off_keeps_oov_rule_anchors`, `test_vocab_guard_on_drops_oov_rule_anchors_read_only`. |
| 5 | Full pytest ≥90% coverage, `make docs-generate` zero diff, 8-cell CI green; LFM3 GGUF not packaged, `LFM Open License v1.0` $10M threshold + redistribution obligations in user docs & Key Decisions (ROADMAP SC 5; CTR-03/CTR-04) | ✓ VERIFIED | **Coverage:** `.venv/bin/python -m pytest -q` (current tree, full suite) → `3485 passed, 1 skipped, 27 warnings in 245.68s`, `Required test coverage of 90.0% reached. Total coverage: 95.16%`. **Docs:** `make docs-generate` exit 0; `git diff --exit-code -- docs/cli-reference.md docs/configuration.md` exit 0 (zero diff); 10 `SIF_ANCHOR_*` rows in `docs/configuration.md`; `--anchor` at `docs/cli-reference.md:500` and in `sif search query --help`. **CI:** `gh run view` → `46144675032` success 9/9 (8-cell + lint, head `e2033ecd`), `46149558169` success 7/7 (6-cell + lint, head `8babd7a1`), `46151455115` success 7/7 (head `40795889`). **Packaging/license:** `git ls-files -- '*.gguf'` empty; `pyproject.toml` has no `gguf` entry; all 5 static guards in `tests/test_packaging_assets.py` pass (incl. `test_user_docs_state_the_lfm_license_terms`, `test_user_docs_document_the_vocabulary_guard_default_and_deviation`); `docs/search-algorithms.md:349-355` states the `LFM Open License v1.0` Section 5 USD 10M threshold + license/NOTICE redistribution; `.planning/PROJECT.md:138,145,229` records `Validated in Phase 26 (CTR-03)`; `docs/changelog.md:22` records the anchor arm. |
| 6 | Plan-level CTR-04 gate: 11 frozen paths zero-diff from v1.2.5 | ⚠️ PASSED (override) | `git diff --stat v1.2.5..HEAD -- <9 MCP paths>` is empty (exit 0): `src/sif/mcp/protocol.py`, `src/sif/mcp/tools.py`, `tests/unit/mcp/test_packaging.py`, `tests/unit/mcp/test_wire_transcripts.py`, and the 5 `tests/unit/mcp/goldens/*.json`. Only `pyproject.toml` and `uv.lock` differ. `pyproject.toml` diff is exactly `requires-python ">=3.10"→">=3.11"` and the dropped `3.10` classifier. Independent lock package-name set diff: the only names absent at HEAD are `exceptiongroup` and `backports-asyncio-runner` (both <3.11-only backports); zero names added. MCP contract byte-unchanged: 7 registered tools, `QueryInput` has no anchor field, 13 contract tests pass. This is the owner-approved Python 3.10 removal, not a contract change (override above). |
| 7 | Plan-level local quality gate: `ruff check src tests`, `ruff format --check src tests`, `ty check src/sif`, full pytest ≥90%, `make docs-generate` zero diff, MCP contract 13 passed, frozen paths zero-diff (26-04 truth) | ✓ VERIFIED | `ruff check src tests` → `All checks passed!`; `ruff format --check src tests` → `251 files already formatted`; full pytest 95.16% (row 5); `make docs-generate` zero diff; MCP contract 13 passed. `ty check src/sif` currently reports 14 diagnostics — **all 14 are in `src/sif/embedding/embedder.py` and `src/sif/search/rerank.py`, both byte-identical to v1.2.5** (post-phase venv/library drift, not Phase 26 code); `ty check` scoped to all 7 Phase-26-touched source files → `All checks passed!`. See the Advisory and Anti-Patterns note. |

**Score:** 7/7 must-haves verified (1 accepted by override). `behavior_unverified: 0` — every behavior-dependent truth (cache call counts, fail-open latch, timeout, budget, no-socket, zero-model routing) is exercised by a named passing test.

### Advisory (New Scope, Unevidenced)

| # | Finding | Category | Why Advisory |
|---|---------|----------|--------------|
| 1 | `ty check src/sif` reports 14 diagnostics on the current tree | other | Deterministic, but **not attributable to Phase 26**: all diagnostics are in files with zero diff from v1.2.5, and every Phase-26-touched file is ty-clean in a scoped run. It is post-phase venv/library drift (memory: `.venv` rebuilt 2026-12-01). Phase 27's plans already treat ty as a "pre-existing baseline" gate. Not part of ROADMAP SC5. |

### Required Artifacts

`gsd-tools query verify.artifacts` returned `all_passed: true` for 26-01 (4/4), 26-02 (4/4), 26-03 (2/2), 26-04 (5/5), exit 0. Independent reads confirmed each is substantive and wired (no orphan/stub).

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/sif/search/anchor.py` | rule table + `derive_rule_anchors` + `AnchorResolution` + generator/resolver/cache/guard | ✓ VERIFIED | 821 lines; top-level stdlib + `LLMCacheRepository` + logging; `derive_rule_anchors` pure; `AnchorResolver` real; `filter_known_terms` wired to resolver + MCP. Table parity with Phase 25 artifact exact. |
| `src/sif/core/models.py` | `SearchType.ANCHOR`, `SearchOptions.anchor_terms` (default None) | ✓ VERIFIED | `:92`, `:386-393`; no `anchor_enabled`/`anchor_mode`. |
| `src/sif/search/hybrid.py` | shared `PREFIX_ROUTES`, ANCHOR single-leg route + resolution metadata | ✓ VERIFIED | `:43-49`, `:384-394`, `:559-575`, `:584-596`. |
| `src/sif/mcp/backend.py` | read-only ANCHOR branch importing shared `PREFIX_ROUTES` | ✓ VERIFIED | `:34`, `:206-235`, `:238-257`. |
| `src/sif/search/bm25.py` | `_build_fts_query` OR injection + `term_in_index` probe | ✓ VERIFIED | `:259-281`, `:283-299`. |
| `src/sif/config/settings.py` | 10 `SIF_ANCHOR_*` fields + validators | ✓ VERIFIED | `:215-270`, `:427-453`; `anchor_vocab_guard` default `False`; `anchor_api_key` `repr=False, exclude=True`. |
| `scripts/generate_config_ref.py` | `Anchor Settings` section | ✓ VERIFIED | Regeneration zero-diff; 10 rows. |
| `docs/configuration.md` | regenerated config reference | ✓ VERIFIED | 10 `SIF_ANCHOR_*` entries; zero diff after regeneration. |
| `src/sif/cli/commands/search.py` | `--anchor` flag, route-first zero-model, stderr explain, original-query DYM/history | ✓ VERIFIED | `:1122`, `:1189`, `:1267-1322`, `:1395`, `:1403-1422`. |
| `docs/cli-reference.md` | regenerated CLI reference with `--anchor` | ✓ VERIFIED | `:500`; zero diff after regeneration. |
| `tests/test_packaging_assets.py` | no-GGUF static guards + doc/license guards | ✓ VERIFIED | 5 guards pass. |
| `docs/search-algorithms.md` | Anchor Expansion docs + LFM license | ✓ VERIFIED | `:281-360`; `:349-355` license threshold/redistribution. |
| `.planning/PROJECT.md` | LFM Key Decision status | ✓ VERIFIED | `:138`, `:229` `Validated in Phase 26 (CTR-03)`. |
| 10 anchor test files | substantive, wired, active | ✓ VERIFIED | 454 targeted tests pass; no disabled requirement-linked case (no `pytest.skip`/`xfail` in the anchor test files). |

### Key Link Verification

`gsd-tools query verify.key-links` returned `all_verified: true` for 26-01 (4/4), 26-02 (4/4), 26-03 (3/3), 26-04 (3/3). Independent source reads confirmed real imports/calls.

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `src/sif/search/hybrid.py` | `src/sif/search/anchor.py` | ANCHOR branch function-local `derive_rule_anchors` + `AnchorResolution` | ✓ WIRED | `hybrid.py:569`; probe confirms default path never imports the module. |
| `src/sif/search/hybrid.py` | `src/sif/search/bm25.py` | `replace(options, anchor_terms=...)` → BM25 single leg | ✓ WIRED | `hybrid.py:390-392`. |
| `src/sif/mcp/backend.py` | `src/sif/search/hybrid.py` | import shared `PREFIX_ROUTES` | ✓ WIRED | `backend.py:34`, used `:140`, `:543`. |
| `src/sif/search/anchor.py` | `src/sif/database/repositories.py` | `LLMCacheRepository.get/set` on `llm_cache` | ✓ WIRED | `anchor.py:37`, `:720`, `:800`; cross-connection hit test passes. |
| `src/sif/search/anchor.py` | `src/sif/config/settings.py` | resolver reads the 10 anchor settings | ✓ WIRED | `anchor.py:636-742` via `_setting_*`; defaults match. |
| `src/sif/search/anchor.py` | `src/sif/search/benchmark.py` | `iter_grid()` sweep call-count | ✓ WIRED | `test_anchor_cache.py` → `benchmark.py`; named test passes. |
| `scripts/generate_config_ref.py` | `docs/configuration.md` | regeneration | ✓ WIRED | re-ran; zero diff. |
| `src/sif/cli/commands/search.py` | `src/sif/search/hybrid.py` | `PREFIX_ROUTES` + `AnchorResolver` injection | ✓ WIRED | `search.py:45`, `:1275`, `:1390`. |
| `src/sif/cli/commands/search.py` | `src/sif/search/anchor.py` | `AnchorResolver` constructed only on the anchor route | ✓ WIRED | `search.py:1317-1319` (function-local). |
| `docs/cli-reference.md` | `src/sif/cli/commands/search.py` | generated from the Click flag | ✓ WIRED | `--anchor` in both; zero diff. |
| `src/sif/search/anchor.py` | `src/sif/search/bm25.py` | `filter_known_terms` → `term_in_index` | ✓ WIRED | `anchor.py:349-362`. |
| `src/sif/mcp/backend.py` | `src/sif/search/anchor.py` | ANCHOR guard filter (read-only) | ✓ WIRED | `backend.py:229-233`. |
| `.planning/PROJECT.md` | `docs/search-algorithms.md` | same LFM license constraint | ✓ WIRED | `PROJECT.md:138,229` / `search-algorithms.md:349-355`. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `src/sif/search/bm25.py` | `fts_query` / `options.anchor_terms` | real `SearchOptions` from CLI/MCP/pipeline → `derive_rule_anchors` (pure) or `AnchorResolver.resolve` (DB `llm_cache` / generator) | ✓ FLOWING | `:89`, `:259-281`; real FTS MATCH against `documents_fts` (end-to-end and CLI tests return rows). |
| `src/sif/search/anchor.py` | `AnchorResolution.terms` | rules table / generator / `llm_cache` row | ✓ FLOWING | `:644-681`, `:769-820`; cross-process row verified by a second `sqlite3.Connection`. |
| `src/sif/mcp/backend.py` | `anchor_terms` | `derive_rule_anchors(parsed_query)` (+ optional in-memory guard) | ✓ FLOWING | `:224-234`; no static fallback. |
| `src/sif/cli/commands/search.py` | `pipeline_query`, `anchor_resolution` | user query + `pipeline.last_anchor_resolution` | ✓ FLOWING | `:1271`, `:1403-1404`. |
| `docs/configuration.md` / `docs/cli-reference.md` | generated tables | `Settings` fields / Click flags via scripts | ✓ FLOWING | regenerated with zero diff. |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full local suite + coverage | `.venv/bin/python -m pytest -q` | `3485 passed, 1 skipped in 245.68s`; `Total coverage: 95.16%`; coverage gate reached | ✓ PASS |
| Targeted anchor/BM25/MCP/CLI/config/packaging suite | `.venv/bin/python -m pytest -q --no-cov <12 files>` | `454 passed in 3.70s` | ✓ PASS |
| Named behavior-dependent tests | `.venv/bin/python -m pytest -q --no-cov <5 files> -k "<15 names>"` | `16 passed, 41 deselected in 0.71s` | ✓ PASS |
| All 5 roadmap-SC behaviors | source reads + probes in truth rows 1-4 | import isolation False; FTS shapes byte-identical; defaults `rules`/guard `False`; table parity 15/72/9/2 | ✓ PASS |
| MCP contract | `pytest tests/unit/mcp/test_packaging.py tests/unit/mcp/test_wire_transcripts.py` | `13 passed in 0.43s`; 7 tools; `QueryInput` no anchor field | ✓ PASS |
| Docs regeneration | `make docs-generate && git diff --exit-code -- docs/cli-reference.md docs/configuration.md` | exit 0, zero diff | ✓ PASS |
| Ruff / format | `.venv/bin/ruff check src tests`; `.venv/bin/ruff format --check src tests` | `All checks passed!`; `251 files already formatted` | ✓ PASS |
| Ty (phase-26 scope) | `.venv/bin/ty check <7 phase-touched source files>` | `All checks passed!` | ✓ PASS |
| Ty (global) | `.venv/bin/ty check src/sif` | 14 diagnostics, all in v1.2.5-identical `embedder.py`/`rerank.py` | ℹ️ SEE ADVISORY |
| Frozen contract paths | `git diff --stat v1.2.5..HEAD -- <9 MCP paths>`; `git diff v1.2.5..HEAD -- pyproject.toml`; lock name-set diff | 9 paths empty; pyproject only requires-python + 3.10 classifier; only 2 <3.11 backports absent, none added | ✓ PASS (override for 2 build paths) |
| No GGUF tracked / packaged | `git ls-files -- '*.gguf'`; `grep gguf pyproject.toml`; 5 static guards | empty; no match; guards pass | ✓ PASS |
| CI runs | `gh run view 46144675032/46149558169/46151455115` | all `conclusion: success`; 9/9, 7/7, 7/7 jobs green | ✓ PASS |

### Probe Execution

No `scripts/*/tests/probe-*.sh` probes are declared in the phase's PLAN/SUMMARY or present in the repo. Not applicable — verification is pytest/gate-based.

### Requirements Coverage

All 11 phase-26 IDs from the four PLAN frontmatters are accounted for and cross-referenced against `.planning/REQUIREMENTS.md` (all `[x]` and `Complete`). PLAN `requirements` fields: 26-01 `[ANC-01..04]`, 26-02 `[GEN-01..04, CTR-04]`, 26-03 `[ANC-01, GEN-03, CTR-04]`, 26-04 `[ANC-05, CTR-03, CTR-04]`. The REQUIREMENTS.md traceability table maps exactly these 11 IDs to Phase 26; no extra Phase-26 row is unclaimed. Orphaned: none (EVL-01..05 are Phase 27; CTR-01/02 are Phase 25).

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| ANC-01 | 26-01, 26-03 | `anchor:`/`--anchor` triggers anchor BM25; unused = zero construction/load/cost | ✓ SATISFIED | `SearchType.ANCHOR`, route-first zero-model CLI (`search.py:1267-1322`), lazy import probe, named route tests + real-CLI recall/zero-embedder tests. |
| ANC-02 | 26-01 | anchors only in the BM25 leg; snippet/highlight use original query | ✓ SATISFIED | `_build_fts_query` OR injection (`bm25.py:259-281`), `:307-339`; named highlight/snippet tests. The documented deviation from the literal "prepend" requirement text is Phase 25's measured OR-alternative form (D-01/D-08), recorded in `docs/search-algorithms.md:295-297`. |
| ANC-03 | 26-01 | `SearchType.ANCHOR`, `anchor_terms`, shared prefix map; settings don't bypass `SearchOptions` | ✓ SATISFIED | single `PREFIX_ROUTES` (`anchor:` once); no `anchor_enabled`/`anchor_mode`; shared-table and one-prefix tests. |
| ANC-04 | 26-01 | `hybrid+anchor` diagnostic arm only, default off, doesn't replace default RRF BM25 | ✓ SATISFIED | `SearchOptions().anchor_terms is None`; `test_default_options_match_prechange_snapshot`, `test_anchor_terms_reach_the_bm25_leg_in_hybrid_mode`, `test_anchor_terms_leave_vector_scores_unchanged`. |
| ANC-05 | 26-04 | vocab guard independent A/B, drops OOV terms; default/deviation/impact documented | ✓ SATISFIED | `anchor_vocab_guard` default False; `_apply_vocab_guard`, `filter_known_terms`/`term_in_index`; `docs/search-algorithms.md:340-347`; guard tests + MCP guard off/on tests. |
| GEN-01 | 26-02 | frozen versioned prompt, greedy/temp 0, one term/line, ≤10, dedupe | ✓ SATISFIED | `PROMPT_VERSION`, `PROMPT_TEMPLATE`, `parse_terms`, `LocalGGUFGenerator` greedy params + template + deadline; frozen-prompt/parser tests. |
| GEN-02 | 26-02 | same query+model+prompt hits cache, no re-generate; sweep N queries = N calls not 45N | ✓ SATISFIED | `LLMCacheRepository` reuse + sha256 key + namespace; `test_grid_sweep_generates_once_per_query` (real `iter_grid()`), cross-connection hit test, cache-scoping/key tests. |
| GEN-03 | 26-02, 26-03 | fail-open on failure/timeout, no retry storm, visible reason | ✓ SATISFIED | `_failed` latch, `_warn_once`, `terms=[]` fallback, no cache write on failure, `AnchorBudgetExceeded` raise; `--explain fallback=`; named tests + `test_gen03_fallback_reason_is_visible`. |
| GEN-04 | 26-02 | default local GGUF; remote OpenAI-compatible opt-in only, discloses query egress | ✓ SATISFIED | default `anchor_backend="rules"` (zero-model default per D-05; GGUF is the opt-in local path); `openai` requires explicit config + `_warn_egress_once`; no-socket and egress tests. |
| CTR-03 | 26-04 | LFM3 GGUF not in wheel/sdist; license $10M + redistribution in docs & Key Decisions | ✓ SATISFIED | `git ls-files -- '*.gguf'` empty, 5 static guards pass, no `.gguf` in `pyproject.toml`; `docs/search-algorithms.md:349-355`; `PROJECT.md:138,229`. |
| CTR-04 | 26-02, 26-03, 26-04 | new Settings/CLI via `make docs-generate` + docs CI diff gate; ≥90% coverage; 8-cell CI green | ✓ SATISFIED | zero-diff regeneration; 95.16% coverage; all 10 settings documented; `--anchor` in CLI ref; 8-cell run `46144675032` green and post-change 6-cell runs `46149558169`/`46151455115` green. The frozen-path sub-clause is the overridden item (row 6). |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| — | — | None | — | Debt-marker scan (`TBD`/`FIXME`/`XXX`) and `TODO`/`HACK`/`PLACEHOLDER` across the Phase 26 source files: zero matches. No `pytest.skip`/`xfail` in the anchor test files. `return []`/`return {}` occurrences are legitimate empty-result fallbacks. `26-REVIEW.md` INFO-1 (multi-word rule anchors dropped when the guard is on) is dispositioned as intentional default-off A/B semantics in `26-REVIEW-DISPOSITION.md` and pinned by `test_guard_judges_a_multi_word_anchor_as_one_phrase`. 0 critical / 0 warning / 1 info. **Environment note:** the 14 global `ty` diagnostics are in `src/sif/embedding/embedder.py` and `src/sif/search/rerank.py`, both zero-diff from v1.2.5 — post-phase toolchain drift, not a Phase 26 anti-pattern. |

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `test_anchor_injection.py` | ANC-01/02 | yes | 0 | no (real FTS) | value/behavior | ✓ |
| `test_anchor_rules.py` | ANC-02/03 | yes | 0 | no (pure function) | value | ✓ |
| `test_anchor_cache.py` | GEN-01/02/03 | yes | 0 | no (real SQLite, real `iter_grid()`, 2nd connection) | call-count/value | ✓ |
| `test_anchor_generator.py` | GEN-01/03/04 | yes | 0 | no (fake transport, socket monkeypatch) | behavior | ✓ |
| `test_anchor_vocab_guard.py` | ANC-05 | yes | 0 | no (real `SchemaManager` DB) | value/behavior | ✓ |
| `test_anchor_flag.py` | ANC-01, GEN-03 | yes | 0 | no (patched `from_settings`) | behavior | ✓ |
| `test_anchor_cli.py` | ANC-01/03, D-03/D-12 | yes | 0 | no (real `CliRunner` + temp DB) | behavioral (recall superset, flag/prefix parity, stderr line + pure JSON) | ✓ |
| `test_settings_anchor.py` | CTR-04 | yes | 0 | no | value | ✓ |
| `test_backend_anchor.py` | ANC-05, CTR-04 | yes | 0 | no | value/behavior | ✓ |
| `test_hybrid.py` | ANC-04 | yes | env-guarded only (sqlite-vec) | no (real build function) | value/behavior | ✓ |
| `test_packaging_assets.py` | CTR-03 | yes | env-guarded only (`git` absent) | no (static file inspection) | existence/value | ✓ |

**Disabled tests on requirements:** 0. **Circular patterns:** 0. **Insufficient assertions:** 0. Every behavior-dependent truth is exercised by a named test that asserts values/behavior (call counts, exact stderr line, recall superset), not mere existence.

### Human Verification Required

**N/A — infrastructure/library phase with no user-facing elements.** No UI, no real-time UX, no external-service UX; all acceptance criteria are programmatically verifiable, and the externally produced artifact (the CI matrix) is confirmed by GitHub Actions evidence (runs `46144675032`, `46149558169`, `46151455115`). No `⚠️ PRESENT_BEHAVIOR_UNVERIFIED` truths (`behavior_unverified: 0`).

### Gaps Summary

No blocking gaps. Every roadmap success criterion is present, substantive, and wired; all 11 requirement IDs are satisfied with source/test/CI evidence.

The frozen-path clause is the single overridden item: nine of the eleven paths are zero-diff from v1.2.5, and `pyproject.toml`/`uv.lock` differ only because the owner removed Python 3.10 support in the phase session. The MCP contract (7 tools, `QueryInput`, 5 goldens, protocol/tools) is byte-identical; the lockfile package set removed only two <3.11-only backports and added nothing.

One plan-level gate needs an explicit recovery: `ty check src/sif` is not globally clean on the current machine's rebuilt `.venv` (14 diagnostics), but every diagnostic is in a file byte-identical to v1.2.5 and every Phase-26-touched file passes a scoped ty run. This is a post-phase toolchain baseline, not a phase-26 regression, so it does not block the goal; it is recorded in `advisory:` for visibility. Phase 27's plans already use the pre-existing ty baseline.

**Status: `passed`** — no FAILED truth, missing/stub artifact, unwired link, blocker anti-pattern, or human-verification item. Score 7/7 (1 accepted by override).

---

_Verified: 2026-12-01T23:52:11Z_
_Verifier: Claude (gsd-verifier)_
