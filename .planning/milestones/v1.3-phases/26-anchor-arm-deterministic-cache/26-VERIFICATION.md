---
phase: 26-anchor-arm-deterministic-cache
verified: 2026-12-05T03:31:22Z
status: passed
score: 8/8 must-haves verified (2 accepted by override, 0 partial)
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
  - tests/unit/mcp/test_packaging.py
  - tests/unit/mcp/test_wire_transcripts.py
  - tests/unit/search/test_anchor_cache.py
  - tests/unit/search/test_anchor_generator.py
  - tests/unit/search/test_anchor_injection.py
  - tests/unit/search/test_anchor_rules.py
  - tests/unit/search/test_anchor_vocab_guard.py
  - tests/unit/search/test_bm25.py
  - tests/unit/search/test_hybrid.py
  - uv.lock
covered_digest: "v4:sha256:8893bcbeb129b4684ad8f102d2724ddf87cc22769c25882bd1c2c232da25d380"
behavior_unverified: 0
overrides_applied: 2
overrides:
  - must_have: "11 个冻结路径自 v1.2.5 起无 diff（CTR-04 本地全量门禁的一部分）"
    reason: "The owner removed Python 3.10 support during the phase session (directed 2026-11-28T12:31:40Z; an execution plan disclosing the frozen-path effect was approved at 2026-11-28T13:04:34Z). Re-checked this run against tag v1.2.5: 9 of the 11 frozen paths are still zero-diff — src/sif/mcp/protocol.py, src/sif/mcp/tools.py, tests/unit/mcp/test_packaging.py, tests/unit/mcp/test_wire_transcripts.py, and the 5 wire goldens. pyproject.toml differs only in requires-python (>=3.10 to >=3.11) and the dropped Python 3.10 classifier. An independent package-name set diff of uv.lock shows the only names absent at HEAD vs v1.2.5 are exceptiongroup and backports-asyncio-runner (both <3.11-only backports); no package name was added. The MCP contract is byte-unchanged (7 tools, QueryInput without an anchor field, 13 contract tests green); no runtime dependency was added. Recorded in .planning/PROJECT.md Key Decisions and .planning/STATE.md; 8-cell CI run 46144675032 (e2033ecd) and post-change 6-cell runs 46149558169 (8babd7a1) / 46151455115 (40795889) are green."
    accepted_by: "Tao Zhang (owner)"
    accepted_at: "2026-11-28T13:04:34Z"
  - must_have: "关闭 flag 且无前缀时行为与 v1.2.5 逐字节一致；SearchResult.to_dict() 键集不变、CSV/MD/XML 输出不变（ROADMAP SC1 后半句；26-03 D-12）"
    reason: "True on every commit up to 4761d3c8^ (2026-12-03). It was invalidated by an intentional, separately approved product change after the phase: issue #9 (quick task 261203-d01, commits 4761d3c8 and c8f40ed7 on 2026-12-03) added a route field to SearchResult (models.py:326, written into to_dict() at :351) and filled scores[bm25_score] on single-leg routes (hybrid.py:_tag_route/_tag_single_leg). The machine-readable surfaces derive from to_dict(), so --json, CSV, MD and XML each gained one route dimension. The anchor contract itself is intact: anchors still enter no output key, --explain still writes only to stderr, and no score value changed for rows that do not carry the new field. The owner chose to record this as an override rather than rewrite the phase's SC1 wording, and a dated supersession note was added under Phase 26 in ROADMAP.md so later audits do not re-trip on the same literal."
    accepted_by: "Tao Zhang (owner)"
    accepted_at: "2026-12-05T04:03:40Z"
re_verification:
  previous_status: passed
  previous_score: 7/7
  gaps_closed: []
  gaps_remaining: []
  regressions:
    - "关闭 flag/无前缀时与 v1.2.5 逐字节一致在 4761d3c8^ 及之前成立；2026-12-03 的 issue #9（quick 261203-d01）给 --json 的每个结果加了 route 键并填充单腿 scores，因此 26-03 D-12 的 to_dict 键集不变不再成立（CSV/MD/XML 用固定列，仍与 v1.2.5 一致）— accepted by the owner as override 2 on 2026-12-05; the anchor contract is unaffected"
gaps: []

advisory:
  - finding: "ty check src/sif 在当前 .venv（Python 3.13.9）上仍报 14 条 diagnostics"
    category: other
    reason: "14 条全部位于 src/sif/embedding/embedder.py（4 条）与 src/sif/search/rerank.py（10 条），内容为 sentence-transformers / transformers 类型面（CrossEncoder.predict 重载、_tokenizer 赋值、AutoModelForCausalLM.device）。这两个文件自上一份报告后各有一段 4 行以内的非相关改动（一句 docstring 措辞、route=result.route 透传），与本批 diagnostics 的行无关；ty check 限定到 Phase 26 触及的 7 个源文件全部通过。属工具链基线漂移，不属于本阶段，也不是 ROADMAP SC 的条目。"
    evidence_status: "deterministic (scoped ty run green + diagnostics localized by file/line)"
---

# Phase 26: Anchor Arm + Deterministic Cache — Verification Report

**Phase Goal:** 交付默认关闭、可缓存、失败回退的 `anchor:` 检索臂与本地可选生成器，不新增 runtime 依赖、不动 MCP schema。
**Verified:** 2026-12-05T03:31:22Z
**Status:** gaps_found
**Re-verification:** 是 — 旧报告（2026-12-01T23:52:11Z，`passed`，7/7）的 covered 文件在 v1.3.0–1.3.4 与若干 quick task 中发生了变化。本次逐条重测，未复制旧结论；唯一与旧结论不同的是 SC1/D-12 的 逐字节一致 / 键集不变 断言（见 truth 2）。

## Goal Achievement

必须项 = ROADMAP 的 5 条 Success Criteria（契约，不可缩减）+ 计划层 must-have（4 份 PLAN 的 truths 合并去重后落入对应行）。为区分 锚点行为 与 输出 schema 未漂移 这两个不同断言，SC1 拆为两行（1 与 2）；其余计划层 truths 折叠进所属 SC 行。

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `sif search query --anchor` / `anchor:` 触发锚点增强 BM25：锚点只经 `SearchOptions.anchor_terms` 进入 BM25 的 FTS MATCH，snippet/highlight 用去前缀后的原始 query；`anchor:lex:foo` 按字面量处理；两处前缀映射共用一个 `PREFIX_ROUTES`（`anchor:` 只出现一次）；默认 `anchor_terms is None`、默认路径不导入 `sif.search.anchor`、不构造生成器/模型（SC1 主干；ANC-01/02/03/04） | ✓ VERIFIED | `src/sif/core/models.py:92`（`ANCHOR`）、`:400`（`anchor_terms: list[str] \| None = None`，无 `anchor_enabled`/`anchor_mode`）；`src/sif/search/hybrid.py:43-49`（单一 `PREFIX_ROUTES`，`anchor:` 仅在 `:48`）、`:419-430`（ANCHOR = 一条 `self.hybrid.bm25.search` 腿；`replace(options, anchor_terms=...)`；snippet 用 `parsed_query`）、`:603-618`（`_resolve_anchor`：显式 terms 优先，否则注入 resolver，否则纯函数规则锚点）、`:633-640`（只剥离一层前缀）；`src/sif/search/bm25.py:89`、`:259-281`（OR 备选形式；无锚点时与基线逐字节相同）、`:307-339`（highlight 用原始 `query`）；`src/sif/mcp/backend.py:34`、`:206-232`（MCP 复用同一 `PREFIX_ROUTES`，只读）、`:543-547`（prefix 路由早于 `_ensure_embedder`）；`src/sif/cli/commands/search.py:1122-1125`（`--anchor`）、`:1275-1302`（route-first；`--anchor`+rerank 在构造前 `UsageError`）、`:1313-1340`（ANCHOR 路由 `manager=None`，仅此处 import 并构造 `AnchorResolver`）。独立探针：import `sif.search.hybrid` 后 `sif.search.anchor` 未导入（False）；import `sif.search.anchor` 后 `llama_cpp`/`jinja2` 均未导入（False/False）；`_build_fts_query("machine learning")` 与传 `None`、传 `[]` 三者相等 → `"machine"* AND "learning"*`；传 `["deep learning"]` → `("machine"* AND "learning"*) OR "deep learning"*`；`SearchOptions().anchor_terms` → None。 |
| 2 | 关闭 flag 且无前缀时行为与 v1.2.5 逐字节一致；`--explain` 不污染 stdout，`SearchResult.to_dict()` 键集不变、CSV/MD/XML 输出不变（SC1 后半句；26-03 D-12） | ⚠️ PASSED (override) | `--explain` 的隔离仍成立（`search.py:1437-1442` 走 stderr，`test_explain_emits_anchor_line_on_stderr_and_keeps_json_pure` 通过），但 键集不变 / 逐字节一致 已不成立：`models.py:326` 新增 `route` 字段、`:351` 写入 to_dict()；`hybrid.py:68-96` 给每行打 `route` 并在单腿路由填充 `scores[bm25_score]`（`:417/429/441/454/524`）。探针：`sorted(SearchResult(...).to_dict())` 含 `route`。来源为 issue #9 修复（commit `4761d3c8` 2026-12-03、`c8f40ed7` 2026-12-03；STATE.md:503 记录 quick 261203-d01）。CSV/MD/XML 走各自的固定列格式化器（`format_results_csv/_md/_xml`），不含 `route`，仍与 v1.2.5 一致；只有 `--json` 的键集发生变化。 |
| 3 | 重复同一 query 零次生成器调用；45 配置 sweep 的 N 条查询只生成 N 次；冻结 prompt/greedy/≤10/去重（SC2；GEN-01/02） | ✓ VERIFIED | `anchor.py:256-258`（`PROMPT_VERSION="anchor.v1"`、`MAX_ANCHOR_TERMS=10`、`CACHE_RESPONSE_VERSION=1`）、`:262-272`（冻结模板）、`:403-431`（`parse_terms`：去编号/项目符号/引号，丢空行、>64 字符、>6 词、纯标点、纯标记 token，去重并截断 10）、`:368-381`（命名空间 `anchor::<backend>::<model_id>` + `sha256(PROMPT_VERSION\x00model_id\x00backend\x00normalized_query)`）、`:460-575`（本地 GGUF：`embedding=False`、显式 chat template、`temperature=0.0`/`top_k=1`/`repeat_penalty=1.0` 于 `:561-563`、`StoppingCriteriaList` deadline）、`:657-694`（缓存命中先于生成）、`:783-830`（成功才写缓存，`was_in_transaction` 入口观测）。规则表与 Phase 25 工件独立比对：phrases 15/15、tokens 72/72、cjk 9/9、compounds 2/2，键集相等。命名测试：`test_grid_sweep_generates_once_per_query`（真实 `iter_grid()`，45 配置）、`test_same_resolver_second_resolve_hits_cache`、`test_second_independent_connection_hits_the_committed_row`、`test_prompt_identity_is_frozen`、`test_expired_cache_row_regenerates`、`test_cache_is_scoped_to_model_id_and_backend`、`test_prompt_version_bump_invalidates_cached_rows`、`test_open_caller_transaction_is_never_committed`。 |
| 4 | 生成超时/失败 fail-open 回退原始 query 结果、无重试风暴、原因用户可见且可复现（SC3；GEN-03） | ✓ VERIFIED | `anchor.py:689-694`（`_failed` latch：同 query 不再重试，`terms=[]` + `fallback_reason`）、`:776-781`（`_warn_once` 每原因一次）、`:750-756`（超预算抛 `AnchorBudgetExceeded`，不静默回退）、`:758-775`（后端不可用 → 规则锚点回退并记录原因）、`:783-830`（失败不写缓存行）；`search.py:1437-1442`（`--explain` 的 `anchor: backend/calls/hits/fallback` 只走 stderr）。命名测试：`test_fail_open_matches_lex_and_warns_once`、`test_generation_failure_writes_no_row_and_latches`、`test_budget_exceeded_is_a_hard_failure`、`test_local_generator_deadline_raises_timeout`、`test_gen03_fallback_reason_is_visible`、`test_anchor_route_runs_without_loading_an_embedder`（断言 stderr 行 + 纯 JSON stdout）。 |
| 5 | 除非显式 opt-in 远程后端否则零外部请求；opt-in 时披露查询文本外发；词表守卫是独立 A/B（SC4；GEN-04、ANC-05） | ✓ VERIFIED | `anchor.py:274`（`{rules,gguf,openai}`）、`:639-656`（默认 `rules`，未知值回落 rules）、`:696-730`（openai 仅在显式配置时构造；`llama_cpp`/`jinja2` 只在 `:502-507` 的 `_load` 内 lazy import）、`:435-441`（每 base_url 一次外发告警）、`:739-748`（`_apply_vocab_guard`，默认关）、`:352-365`（`filter_known_terms`）；`bm25.py:283-299`（porter/CJK 的 MATCH 探针）；`settings.py:215-275`（11 个 `anchor_*` 字段，`anchor_vocab_guard` 默认 False，`anchor_gpu_layers` 默认 0）；`mcp/backend.py:219-232`（守卫在内存过滤，不写缓存、不加载 embedder）；`docs/search-algorithms.md:354-359`（默认关 + 偏离记录）。探针：默认 `anchor_backend=="rules"`、`anchor_vocab_guard is False`、`anchor_gpu_layers==0`；import anchor 后 `llama_cpp`/`jinja2` 未导入。命名测试：`test_default_and_remote_fake_paths_open_no_socket`、`test_openai_egress_is_disclosed_once_per_base_url`、`test_guard_defaults_off_and_keeps_rule_baseline`、`test_guard_on_filters_rule_anchors_to_known_terms`、`test_guard_on_filters_cached_terms_without_changing_cache`。 |
| 6 | 全量 pytest ≥90% coverage、`docs-generate` 零 diff、CI 全绿；GGUF 不打进 wheel/sdist、LFM 许可 $10M 阈值与再分发义务进用户文档与 Key Decisions（SC5；CTR-03、CTR-04） | ✓ VERIFIED | **Coverage：** `.venv/bin/python -m pytest -q` → `3534 passed, 1 skipped`，`Total coverage: 95.11%`，90% gate reached。**Docs：** 以内存方式调用生成器比对（不写盘）：`generate_cli_reference()` 与 `docs/cli-reference.md` 逐字节相等；`generate_config_ref.generate_markdown()` 与 `docs/configuration.md` 逐字节相等；`docs/configuration.md` 有 11 条 `SIF_ANCHOR_*` 行，`--anchor` 在 `docs/cli-reference.md:501`；`docs.yml:42` 有 `git diff --exit-code` docs gate，Docs Validation run `47295782344` success。**CI：** Test Matrix run `47295782489`（commit `3faf075d`）success 7/7（lint + py3.11/3.12/3.13 × ubuntu/macos）；`3faf075d..HEAD` 无 `src/` 改动（仅 docs/planning），历史 8-cell run `46144675032` 亦绿。**打包/许可：** `git ls-files -- "*.gguf"` 为空、`pyproject.toml` 无 gguf 条目、`tests/test_packaging_assets.py` 5 条静态守卫全通过（含 `test_user_docs_state_the_lfm_license_terms`、`test_user_docs_document_the_vocabulary_guard_default_and_deviation`）；`docs/search-algorithms.md:360-368` 明示 `LFM Open License v1.0` Section 5 的 USD 10M 阈值与 license/NOTICE 再分发义务；`.planning/PROJECT.md:138,229` 记录 `Validated in Phase 26 (CTR-03)`。 |
| 7 | 计划层 CTR-04 门槛：11 个冻结路径自 v1.2.5 起无 diff | ⚠️ PASSED (override) | `git diff --stat v1.2.5..HEAD -- <9 个 MCP 路径>` 为空（protocol.py、tools.py、test_packaging.py、test_wire_transcripts.py + 5 个 goldens）。仅 `pyproject.toml` 与 `uv.lock` 不同：前者只有 requires-python `>=3.10`→`>=3.11` 与去掉的 3.10 classifier；独立包名集 diff 显示 HEAD 相对 v1.2.5 仅缺 `exceptiongroup`、`backports-asyncio-runner`（均 <3.11 backport），新增 0 个。MCP 契约字节不变：7 个注册工具、`QueryInput` 无 anchor 字段、13 条契约测试通过。这是 owner 批准的 Python 3.10 移除（见 overrides）。 |
| 8 | 计划层本地质量门禁：`ruff check src tests`、`ruff format --check src tests`、`ty check src/sif`、全量 pytest ≥90%、`docs-generate` 零 diff、MCP 契约 13 passed、冻结路径零 diff（26-04 truth） | ✓ VERIFIED | `ruff check src tests` → `All checks passed!`；`ruff format --check src tests` → `253 files already formatted`；`ty check` 限定 7 个 Phase 26 源文件 → `All checks passed!`；全量 pytest 95.11%（行 6）；docs 重生成逐字节零 diff（行 6）；`pytest tests/unit/mcp/test_packaging.py tests/unit/mcp/test_wire_transcripts.py` → `13 passed`；冻结路径见行 7（override）。全局 `ty check src/sif` 仍报 14 条 diagnostics（`embedder.py` 4 条 / `rerank.py` 10 条，与本阶段改动行无关）→ 记入 advisory。 |

**Score:** 8/8 truths verified（2 条 override 计入通过，0 条 partial）

### Deferred Items

无。后续唯一的 Phase 27 是证据门（EVL-01..05），其目标与 Success Criteria 不覆盖 恢复 v1.2.5 字节级输出 / 撤销 issue #9 的 route 键，因此该缺口不能延期。

### Advisory (New Scope, Unevidenced)

| # | Finding | Category | Why Advisory |
|---|---------|----------|--------------|
| 1 | `ty check src/sif` 在当前 .venv 报 14 条 diagnostics（`embedder.py` 4 / `rerank.py` 10） | other | 上份报告已记录、与本阶段改动行无关、限定范围 ty 全绿 —— 属工具链基线漂移，不确定性已由确定性证据消解，不升为 blocker |

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `src/sif/search/anchor.py` | 规则锚点表/规范化/派生、冻结 prompt 与解析、AnchorResolution、本地/远程生成器、AnchorResolver（llm_cache、fail-open、预算）、词表守卫 | ✓ VERIFIED | 834 行；`derive_rule_anchors`:213、`AnchorResolution`:185、`PROMPT_VERSION`:256、`parse_terms`:403、`LocalGGUFGenerator`:460、`OpenAICompatibleGenerator`:577、`AnchorResolver`:629、`filter_known_terms`:352；无 TBD/FIXME/TODO |
| `src/sif/core/models.py` | `SearchType.ANCHOR` 与 `SearchOptions.anchor_terms` | ✓ VERIFIED | `:92`、`:400`；默认 None；无 anchor 专用开关字段 |
| `src/sif/search/hybrid.py` | 共享 `PREFIX_ROUTES`、ANCHOR 单腿路由、运行级 resolution 元数据 | ✓ VERIFIED | `:43-49`、`:419-430`、`:322`（`last_anchor_resolution`）、`:633-640` |
| `src/sif/search/bm25.py` | FTS OR 注入 + 词表探针 + highlight 用原始 query | ✓ VERIFIED | `:259-281`、`:283-299`、`:307-339` |
| `src/sif/mcp/backend.py` | 只读 ANCHOR 直连 BM25（含可选守卫过滤） | ✓ VERIFIED | `:206-232`、`:543-547`（早于 `_ensure_embedder`） |
| `src/sif/cli/commands/search.py` | `--anchor`、route-first 零模型、resolver 注入、stderr explain、原始 query 的 DYM/历史 | ✓ VERIFIED | `:1122`、`:1275-1302`、`:1313-1340`、`:1428-1442` |
| `src/sif/config/settings.py` | `SIF_ANCHOR_*` 配置面与校验 | ✓ VERIFIED | 11 个字段 `:215-275` + 校验器 `:435-465` |
| `scripts/generate_config_ref.py` | `Anchor Settings` 段 | ✓ VERIFIED | `:203-217`（11 个字段全部登记） |
| `docs/configuration.md` | 重生成的配置参考 | ✓ VERIFIED | 11 条 `SIF_ANCHOR_*` 行；与生成器输出逐字节相等 |
| `docs/cli-reference.md` | 重生成的 CLI 参考含 `--anchor` | ✓ VERIFIED | `:501`；逐字节相等 |
| `tests/test_packaging_assets.py` | 无 GGUF 资产/打包条目 + 用户文档许可与守卫陈述守卫 | ✓ VERIFIED | 5 条静态守卫全绿 |
| `docs/search-algorithms.md` | Anchor Expansion 文档（含 OR 形式、默认关、成本/缓存/隐私、守卫偏离、LFM 许可） | ✓ VERIFIED | `:283-372` |
| `.planning/PROJECT.md` | Key Decisions 的 LFM 许可状态 | ✓ VERIFIED | `:138,229` 记录 `Validated in Phase 26 (CTR-03)` |

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `src/sif/search/hybrid.py` | `src/sif/search/anchor.py` | ANCHOR 分支函数内 import + `derive_rule_anchors` | ✓ WIRED | `hybrid.py:612`；探针确认默认路径从未 import 该模块 |
| `src/sif/search/hybrid.py` | `src/sif/search/bm25.py` | `replace(options, anchor_terms=...)` → BM25 单腿 | ✓ WIRED | `hybrid.py:426-427` |
| `src/sif/mcp/backend.py` | `src/sif/search/hybrid.py` | import 共享 `PREFIX_ROUTES` | ✓ WIRED | `backend.py:34`，用于 `:140`、`:543` |
| `src/sif/search/anchor.py` | `src/sif/database/repositories.py` | `LLMCacheRepository.get/set` 读写 `llm_cache` | ✓ WIRED | `anchor.py:732-737`、`:813-830`；跨连接命中测试通过 |
| `src/sif/search/anchor.py` | `src/sif/config/settings.py` | resolver 读取 11 个 anchor 设置 | ✓ WIRED | `anchor.py:639-730`（`_setting_*`），默认值一致 |
| `src/sif/search/anchor.py` | `src/sif/search/benchmark.py` | `iter_grid()` sweep 的调用计数 | ✓ WIRED | `test_anchor_cache.py::test_grid_sweep_generates_once_per_query` 通过 |
| `src/sif/search/anchor.py` | `src/sif/search/bm25.py` | `filter_known_terms` → `term_in_index` | ✓ WIRED | `anchor.py:362-365`（lazy import） |
| `src/sif/mcp/backend.py` | `src/sif/search/anchor.py` | ANCHOR 守卫过滤（只读） | ✓ WIRED | `backend.py:224-232` |
| `src/sif/cli/commands/search.py` | `src/sif/search/hybrid.py` | `PREFIX_ROUTES` 判定路由 | ✓ WIRED | `search.py:45`、`:1279-1288` |
| `src/sif/cli/commands/search.py` | `src/sif/search/anchor.py` | 仅 anchor 路由构造 `AnchorResolver` | ✓ WIRED | `search.py:1333-1340`（函数内 import） |
| `docs/cli-reference.md` | `src/sif/cli/commands/search.py` | `generate_cli_ref.py` 从 Click flag 生成 | ✓ WIRED | 内存重生成逐字节相等 |
| `scripts/generate_config_ref.py` | `docs/configuration.md` | 重生成配置参考 | ✓ WIRED | 内存重生成逐字节相等 |
| `.planning/PROJECT.md` | `docs/search-algorithms.md` | 同一 LFM 许可约束两处一致陈述 | ✓ WIRED | `PROJECT.md:138,229` / `search-algorithms.md:360-368` |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `src/sif/search/bm25.py` | `fts_query` / `options.anchor_terms` | 真实 `SearchOptions`（CLI/MCP/pipeline）→ `derive_rule_anchors`（纯函数）或 `AnchorResolver.resolve`（`llm_cache`/生成器） | ✓ FLOWING | `bm25.py:87-89`、`:259-281`；对 `documents_fts` 的真实 MATCH；端到端/CLI 测试返回行 |
| `src/sif/search/anchor.py` | `AnchorResolution.terms` | 规则表 / 生成器 / `llm_cache` 行 | ✓ FLOWING | `anchor.py:657-694`、`:783-830`；第二 `sqlite3.Connection` 读到已提交行的测试通过 |
| `src/sif/mcp/backend.py` | `anchor_terms` | `derive_rule_anchors(parsed_query)`（+可选内存守卫） | ✓ FLOWING | `backend.py:224-232`；无静态兜底 |
| `src/sif/cli/commands/search.py` | `pipeline_query` / `anchor_resolution` | 用户 query + `pipeline.last_anchor_resolution` | ✓ FLOWING | `search.py:1279`、`:1423-1424` |
| `docs/configuration.md` / `docs/cli-reference.md` | 生成的表格 | `Settings` 字段 / Click flag | ✓ FLOWING | 内存重生成逐字节相等 |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| 全量套件 + coverage | `.venv/bin/python -m pytest -q` | `3534 passed, 1 skipped, 30 warnings in 250.40s`；`Total coverage: 95.11%`；90% gate reached | ✓ PASS |
| 锚点/BM25/混合/MCP/CLI/配置/打包定向套件（15 个文件） | `.venv/bin/python -m pytest -q --no-cov <15 files>` | `479 passed in 3.64s` | ✓ PASS |
| 行为依赖项的命名测试（19 个名字，含参数化） | `.venv/bin/python -m pytest -q --no-cov <7 files> -k "<19 names>"` | `20 passed, 138 deselected in 0.80s` | ✓ PASS |
| 默认路径不导入 anchor / 生成器可选依赖 | `python -c "import sif.search.hybrid; print('sif.search.anchor' in sys.modules)"` + import anchor 后查 `llama_cpp/jinja2` | `False` / `False, False` | ✓ PASS |
| 无锚点时 FTS 表达式与基线一致 | `_build_fts_query(q)` vs `(q, None)` vs `(q, [])` vs `(q, ["deep learning"])` | 前三个均 `"machine"* AND "learning"*`；锚点版 `("machine"* AND "learning"*) OR "deep learning"*` | ✓ PASS |
| 规则表与 Phase 25 工件一致 | 比对 `anchor-table.json` 与模块常量 | phrases 15/15、tokens 72/72、cjk 9/9、compounds 2/2，键集相等 | ✓ PASS |
| 默认配置 | `Settings()` | `anchor_backend="rules"`、`anchor_vocab_guard=False`、`anchor_gpu_layers=0`、11 个 anchor 字段 | ✓ PASS |
| MCP 契约 | `pytest tests/unit/mcp/test_packaging.py tests/unit/mcp/test_wire_transcripts.py` | `13 passed in 0.41s`；7 个注册工具；`QueryInput` 无 anchor 字段 | ✓ PASS |
| Docs 重生成 | 内存调用 `generate_cli_reference()` / `generate_markdown()` 与磁盘文件比对 | 两个文件均逐字节相等（等价于 `make docs-generate` 零 diff，且未写盘） | ✓ PASS |
| Ruff / format | `.venv/bin/ruff check src tests`；`.venv/bin/ruff format --check src tests` | `All checks passed!`；`253 files already formatted` | ✓ PASS |
| Ty（阶段范围） | `.venv/bin/ty check <7 个 phase 源文件>` | `All checks passed!` | ✓ PASS |
| Ty（全局） | `.venv/bin/ty check src/sif` | 14 条 diagnostics，全部落在 `embedder.py`(4)/`rerank.py`(10) 的非本阶段改动行 | ℹ️ SEE ADVISORY |
| 冻结契约路径 | `git diff --stat v1.2.5..HEAD -- <9 MCP paths>`；`git diff v1.2.5..HEAD -- pyproject.toml`；lock 包名集 diff | 9 条路径为空；pyproject 仅 requires-python + 3.10 classifier；lock 新增 0、移除 2 个 <3.11 backport | ✓ PASS（2 条构建路径走 override） |
| 无 GGUF 入库/打包 | `git ls-files -- "*.gguf"`；`grep gguf pyproject.toml`；5 条静态守卫 | 空；无匹配；守卫全绿 | ✓ PASS |
| JSON 输出键集 | `sorted(SearchResult(...).to_dict())` | 含 `route`（16 个键） | ✗ FAIL（truth 2 的键集断言） |
| CI | `gh run view 47295782489`；`gh run list --commit 1aca8ad4` | `47295782489` success 7/7（`3faf075d`）；HEAD 无专属 run，但 `3faf075d..HEAD` 无 `src/` 改动 | ✓ PASS |

### Probe Execution

阶段未声明 `scripts/*/tests/probe-*.sh`，仓库中亦无此类探针；本阶段验证为 pytest + 门禁型，不适用。

### Requirements Coverage

4 份 PLAN 的 `requirements` 并集 = ANC-01..05、GEN-01..04、CTR-03、CTR-04（11 个），与 REQUIREMENTS.md 的 Phase 26 traceability（第 95-105 行）完全一致；未被任何计划声明的 Phase 26 需求 = 0，孤儿需求 = 0。

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| ANC-01 | 26-01, 26-03 | `anchor:`/`--anchor` 触发锚点 BM25；未使用时零构造/零模型/零成本 | ✓ SATISFIED | `models.py:92`；route-first 零模型 CLI（`search.py:1313-1340`）；import 隔离探针；`test_anchor_route_loads_no_embedder[gguf/openai]`、`test_anchor_route_runs_without_loading_an_embedder`、`test_anchor_flag_widens_recall_over_the_bm25_baseline` |
| ANC-02 | 26-01 | 锚点只进 BM25 腿；snippet/highlight 用原始 query | ✓ SATISFIED | `bm25.py:259-281`、`:307-339`；`test_highlights_use_the_original_query`、`test_snippets_use_the_original_query_terms`。与需求字面 prepend 的偏离（OR 备选形式）为 Phase 25 实测决定（D-01/D-08），记录于 `docs/search-algorithms.md:295-299` |
| ANC-03 | 26-01 | `SearchType.ANCHOR`、`anchor_terms`、两处前缀映射同步，settings 不绕过 `SearchOptions` | ✓ SATISFIED | 单一 `PREFIX_ROUTES`（`anchor:` 仅 `hybrid.py:48`），backend 导入同一常量；无 `anchor_enabled`/`anchor_mode`；`test_prefix_routes_shared_table_has_anchor` |
| ANC-04 | 26-01 | `hybrid+anchor` 仅诊断臂、默认关、不替换默认 RRF 的 BM25 腿 | ✓ SATISFIED | `SearchOptions().anchor_terms is None`；`test_default_options_match_prechange_snapshot`、`test_anchor_terms_reach_the_bm25_leg_in_hybrid_mode`、`test_anchor_terms_leave_vector_scores_unchanged` |
| ANC-05 | 26-04 | 词表守卫独立 A/B、丢弃 OOV 锚点；默认行为/偏离/影响有记录 | ✓ SATISFIED | `anchor_vocab_guard` 默认 False；`_apply_vocab_guard`、`filter_known_terms`/`term_in_index`；`docs/search-algorithms.md:354-359`；守卫命名测试 + MCP 守卫开/关测试 |
| GEN-01 | 26-02 | 冻结带版本 prompt、greedy/temp 0、每行一术语、≤10、去重 | ✓ SATISFIED | `PROMPT_VERSION`、`PROMPT_TEMPLATE`、`parse_terms`、本地生成器 greedy 参数与 deadline；`test_prompt_identity_is_frozen`、`test_prompt_text_is_frozen_with_its_version`、`test_parse_terms_caps_at_ten`、`test_parse_terms_deduplicates_case_insensitively` |
| GEN-02 | 26-02 | 同 query+model+prompt version 命中缓存不再生成；sweep N 查询 = N 次 | ✓ SATISFIED | 命名空间 + sha256 键；`test_grid_sweep_generates_once_per_query`（真实 `iter_grid()`）、`test_second_independent_connection_hits_the_committed_row`、`test_cache_is_scoped_to_model_id_and_backend`、`test_cache_key_uses_the_normalized_query` |
| GEN-03 | 26-02, 26-03 | 失败/超时 fail-open、无重试风暴、原因可见 | ✓ SATISFIED | `_failed` latch、`_warn_once`、成功才写缓存、`AnchorBudgetExceeded`；`--explain` 的 `fallback=`；`test_fail_open_matches_lex_and_warns_once`、`test_gen03_fallback_reason_is_visible` |
| GEN-04 | 26-02 | 默认本地 GGUF；远程 OpenAI-compatible 仅 opt-in 并披露外发 | ✓ SATISFIED | 默认 `anchor_backend="rules"`（D-05 的零模型默认，GGUF 为 opt-in 本地路径）；`openai` 需显式配置 + `_warn_egress_once`；`test_default_and_remote_fake_paths_open_no_socket`、`test_openai_egress_is_disclosed_once_per_base_url` |
| CTR-03 | 26-04 | GGUF 不打进 wheel/sdist；许可 $10M 与再分发义务进文档与 Key Decisions | ✓ SATISFIED | `git ls-files -- "*.gguf"` 空、5 条静态守卫、`pyproject.toml` 无 gguf；`docs/search-algorithms.md:360-368`；`PROJECT.md:138,229` |
| CTR-04 | 26-02, 26-03, 26-04 | 新 Settings/CLI 走 `make docs-generate` + docs CI diff gate；≥90% coverage；CI 全绿 | ✓ SATISFIED | 重生成逐字节零 diff；95.11% coverage；11 个 anchor 设置全部进 `SECTIONS`；`--anchor` 在 CLI 参考；`47295782489` 7/7 + 历史 8-cell `46144675032`。冻结路径子句走 override（truth 7） |

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts.（16/16 honored，`not_honored: []`）

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| — | — | None | — | 本阶段源文件（anchor.py / bm25.py / hybrid.py / models.py / search.py / settings.py / backend.py / generate_config_ref.py）的 `TBD`/`FIXME`/`XXX` 与 `TODO`/`HACK`/`PLACEHOLDER` 扫描：0 匹配；锚点测试文件中无 `pytest.mark.skip`/`xfail`/`pytest.skip`。`anchor.py` 的 4 处 `return None` 均为合法语义（缓存未命中 / 损坏行不可信）。0 critical / 0 warning / 0 info。 |

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `test_anchor_injection.py` | ANC-01/02 | 是 | 0 | 否（真实 FTS） | value/behavior | ✓ |
| `test_anchor_rules.py` | ANC-02/03 | 是 | 0 | 否（纯函数） | value | ✓ |
| `test_anchor_cache.py` | GEN-01/02/03 | 是 | 0 | 否（真实 SQLite、真实 `iter_grid()`、第二连接） | call-count/value | ✓ |
| `test_anchor_generator.py` | GEN-01/03/04 | 是 | 0 | 否（假 transport、socket monkeypatch） | behavior | ✓ |
| `test_anchor_vocab_guard.py` | ANC-05 | 是 | 0 | 否（真实 `SchemaManager` DB） | value/behavior | ✓ |
| `test_anchor_flag.py` | ANC-01、GEN-03 | 是 | 0 | 否（patch `from_settings`） | behavior | ✓ |
| `test_anchor_cli.py` | ANC-01/03 | 是 | 0 | 否（真实 `CliRunner` + 临时 DB） | behavioral（recall superset、flag/prefix 等价、stderr 行 + 纯 JSON） | ✓ |
| `test_settings_anchor.py` | CTR-04 | 是 | 0 | 否 | value | ✓ |
| `test_backend_anchor.py` | ANC-05、CTR-04 | 是 | 0 | 否 | value/behavior | ✓ |
| `test_hybrid.py` | ANC-04 | 是 | 0（仅 env-guarded sqlite-vec） | 否（真实构建函数） | value/behavior | ✓ |
| `test_packaging_assets.py` | CTR-03 | 是 | 0（仅 env-guarded `git`） | 否（静态文件检查） | existence/value | ✓ |

**需求上的禁用测试：** 0。**循环模式：** 0。**断言不足：** 0。行为依赖项（缓存提交语义、fail-open latch、零模型路由）均有断言确切值/行为的命名测试。

### Human Verification Required

N/A — 基础设施/库阶段，无用户可见交互面；全部验收标准可编程验证，外部产物（CI 矩阵）由 GitHub Actions 证据确认。无 `⚠️ PRESENT_BEHAVIOR_UNVERIFIED` 项（`behavior_unverified: 0`）。

### Gaps Summary

**相位目标已达成**：`anchor:` 检索臂默认关闭、可缓存、失败回退，带本地可选生成器；MCP schema 未动（7 工具、`QueryInput` 无 anchor 字段、5 份 goldens 与 13 条契约测试）、runtime 依赖未增（lock 新增 0 个包名）。8/8 条 truth 通过（其中 2 条经 owner override 接受：Python 3.10 移除、issue #9 输出 schema 演进）。

**The one former gap is closed by an owner override (override 2).** SC1's 与 v1.2.5 逐字节一致 clause and 26-03 D-12's to_dict() key-set clause were true on every commit up to 4761d3c8^; they were invalidated on 2026-12-03 by the intentional, separately approved issue #9 fix (quick 261203-d01, commits 4761d3c8 / c8f40ed7), which added a route field and filled scores on single-leg routes. The anchor contract is intact: anchors enter no output key, --explain stays on stderr, and no existing score value changed. The owner accepted the deviation rather than rewriting the phase's criterion, and added a dated supersession note under Phase 26 in ROADMAP.md so later audits do not re-trip on the same literal.

**Advisory（非阻塞）**：全局 `ty check src/sif` 14 条 diagnostics 位于 `embedder.py`/`rerank.py` 的库类型面，与 Phase 26 改动行无关；阶段范围 ty 全绿。

---

_Verified: 2026-12-05T03:31:22Z_
_Verifier: Claude (gsd-verifier)_
