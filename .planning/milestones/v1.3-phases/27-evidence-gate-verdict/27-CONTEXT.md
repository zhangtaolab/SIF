# Phase 27: Evidence Gate & Verdict - Context

**Gathered:** 2026-11-30
**Status:** Ready for planning

<domain>
## Phase Boundary

用四臂评测 + 配对 bootstrap + held-out 门禁产出 `adopt` / `keep-default` verdict；`keep-default` 是有效交付。在同一 fixture 上通过 `search_fn` 注入评测 `lex` / `anchor` / `hybrid` / `hybrid+anchor` 四臂（外加 `vec:`+anchor 诊断臂），报告含 nDCG@10 与新增 `Recall@10`、`vec:`+anchor gain gap、paired delta、10,000 次 bootstrap 95% CI、N / `1/N` noise floor、helped-hurt-unchanged、per-leg × per-language、p50/p95 延迟、生成器调用数与缓存命中率。文档明确论文数值（+0.11–0.19 nDCG 等）不可迁移到个人 Markdown 笔记、必须本机实测，并记录 `LFM Open License v1.0` 约束。

In scope: EVL-01..05（ROADMAP Phase 27 五条 success criteria）。四臂（+诊断臂）评测脚本/仪器、`Recall@10` 报告列、配对 bootstrap 与噪声地板门禁、双轨 held-out 证据、`adopt`/`keep-default` verdict 与 evidence artifact、默认路径与 v1.2.5 逐字节一致的证明、`docs/benchmarking.md` 证据与 limitation、Key Decisions / 用户文档里的 LFM 许可约束。

Out of scope: 改默认检索行为（`adopt` 只产出证据与建议、默认值不变）、把 `hybrid+anchor` 或规则锚点基线升默认（ANC-F1/F3，v1.4+）、任何 MCP 请求字段 / 7 工具 / 5 份 wire goldens / `QueryInput` 变更、新增 runtime 依赖、改默认 embedder / RRF 权重 / BM25 索引粒度、改造 `expand:` 的 embedding PRF、自动查询路由 / LLM judge router、把 LFM3 GGUF 打进 wheel/sdist 或自动下载、Web UI / REST / `sif serve`、chat-with-notes / ask。本阶段无 SPEC.md；范围以 `.planning/ROADMAP.md` §Phase 27 与 `.planning/REQUIREMENTS.md` 为准。

</domain>

<decisions>
## Implementation Decisions

### Locked upstream — do not re-litigate

- v1.3 只做 LLM Anchor；Web UI 推迟 v1.4，`Web UI` 与 `chat-with-notes / ask` 的 Out of Scope 条款不反转（PROJECT.md / REQUIREMENTS.md / Phase 25/26）。
- LFM3-1.7B-GGUF Q4_K_M 是用户自行下载的可选实验臂，不打进 wheel/sdist、不默认启用、不自动下载；**默认仍是零模型确定性锚点基线**（PROJECT.md Key Decisions）。
- MCP 7 工具、5 份 wire goldens、`QueryInput` 不变；不新增 MCP `anchor` 请求字段；零新增 runtime 依赖；`test_packaging.py` 冻结的 13 项核心依赖不变（Phase 25 逐字节证明，Phase 26 保持）。
- Phase 25 判定 `directional-signal`（36 条 tuning-only 查询 +0.130203、helped 6/hurt 0、噪声下限 1/36），Phases 26/27 解锁；0.01 tie rule / 10,000 bootstrap / held-out / `1/N` 噪声地板是**本阶段的正式门禁**，现在才消费，Phase 25/26 未提前使用。
- Phase 23 记录 `min_heldout_for_epsilon_win=101`、Phase 24 用 `--min-heldout 101` 在 610 文档语料上取到 held-out N=194；Phase 24 WR-06 的 `strictly_above_noise_floor` 严格 1/N 否决是当前已发布的 verdict 规则。
- `anchor:` 前缀 / `--anchor` 默认走**零模型规则锚点**（`rules` 后端，不触碰 `llm_cache`、不加载模型）；`ANCHOR` 是纯 BM25 腿；`hybrid+anchor` 仅诊断臂、默认关闭、不替换默认 RRF 的 BM25 腿；`SearchOptions.anchor_terms` 是唯一注入点、settings 不绕过 `SearchOptions`（Phase 26 D-01..D-16）。
- 论文数值（+0.11–0.19 nDCG、1.5 s/query、158 查询）来自代码搜索基准，不可迁移到个人 Markdown 笔记、必须本机实测；`LFM Open License v1.0` §5（$10M 营收阈值）与再分发义务已在 Phase 26 写入用户文档 / Key Decisions（ROADMAP SC4，本阶段不重问、须在报告里保留声明）。
- `keep-default` 时默认检索行为与 `v1.2.5 (6c25e88d9913)` 完全一致、默认值不变仍被接受为交付（ROADMAP SC3）。

### A. Held-out 语料与 N（EVL-01 / EVL-04 / EVL-05）

- **D-01:** held-out 证据走**双轨**：(1) 已提交的 `tests/fixtures/bench/queries.json`（56 条 graded fixture：tuning 36 / heldout 20、150 文档 corpus）作可复现的四臂 `search_fn` 注入对比，与 Phase 25 spike 同构、CI 可重跑；(2) `sif eval --personal --min-heldout 101` 在**用户批准语料**上加宽到 held-out N≥101，作为 0.01 门禁真正 admissible 的 verdict 轨（Phase 24 先例）。两轨都跑同样四臂（+诊断臂）。理由：committed fixture 的 1/20 = 0.05 噪声地板使 0.01 胜出**结构上不可能**（`min_heldout_for_epsilon_win=101`），只用它会把 verdict 锁死为 insufficient、假设不可证伪；只用个人语料则 CI 无法重跑。 — **Reversibility:** costly — 双轨口径决定 verdict artifact 结构与 `docs/benchmarking.md` 的 limitation 措辞；删除任一轨会让「adopt 可达」或「可复现」之一失效，需重跑全部证据。
- **D-02:** per-leg × per-language **分轨取、缺失记不足**：committed 轨用现有 `category`（keyword / synonym / multilingual / rival）作 per-leg 分组；per-language 只在 personal-eval 轨用 Phase 23/24 的语言感知检测与 `--require-language`；**不给冻结 fixture 加 `language` 字段**（避免改动 goldens / 基线 / Phase 25 配对口径）；缺席组合记 `insufficient`、绝不伪造（Phase 23 absent-evidence 惯例）。理由：fixture 无 `language` 字段，multilingual 类别不等于 per-language。 — **Reversibility:** reversible — 报告分组口径局部；但给 fixture 加字段会触碰冻结基线，已明确否决。
- **D-03:** 四臂正式跑之前先做 **tuning adequacy 前置检查**：在 tuning split 重跑 `lex` → `anchor` 配对 delta，确认 `search_fn` 注入与 Phase 25 的 +0.130203 口径一致再花四臂预算；纯本地零模型、不读 heldout、不判胜负（Phase 23 adequacy preflight 先例）。**事实前提修正（研究实测，2026-11-30，已向用户报告）：** Phase 25 的 +0.130203 用的是「每个锚点一次 BM25 探针 + RRF 融合」；Phase 26 已发布的 `anchor:` 走「OR 扩展 FTS MATCH」，同一 36 条 tuning 查询上实测 **+0.127246、helped 6 / hurt 0**。因此前置检查断言「mean delta > 0 且 helped > hurt」，并把两个数字连同机制差异一并记录，不断言与 +0.130203 相等。 — **Reversibility:** reversible — 前置脚本局部。

### B. 四臂与锚点后端口径（EVL-01 / EVL-02 / EVL-04）

- **D-04:** 主 verdict 评测用**零模型规则锚点基线**（`rules` 后端，与 Phase 25 +0.130203 信号同源、可复现、CI 可重跑、与 PROJECT.md 默认基线一致）；**LLM 生成器只作可选诊断臂**，单独标注、**不进 adopt 判定**。理由：opt-in 本地 GGUF 需用户自备 LFM3 GGUF（主 pin 0.3.35 无法加载 `lfm3`）、不可在 CI 复现、与默认基线不对齐；远程 OpenAI-compatible 还会外发 query 文本。 — **Reversibility:** costly — 若把 LLM 臂纳入 adopt 判定，需失效全部缓存并重跑证据，且与「默认零模型基线」Key Decision 冲突。
- **D-05:** EVL-04 成本可见**如实记零＋诊断臂单列**：规则锚点轨明确记 `generator_calls=0`、`cache_hits=0`、`backend="rules"`（与 Phase 26 D-11「规则锚点不缓存」/ D-12 一致），**不伪造命中率、不把「零调用」写成 100% 命中**；LLM 诊断臂单独报调用数 / 命中率 / `fallback_reason` / `anchor_backend`。 — **Reversibility:** reversible — 报告字段局部。
- **D-06:** ROADMAP SC1 的 `vec:` + anchor **作第五诊断臂 + gain gap**：四臂之外加一个 `vec:`+anchor 诊断臂（向量腿 + 锚点增强 BM25 腿的 hybrid 变体），报告它相对 `hybrid+anchor` 的 gain gap；**只作诊断、不进 adopt 门禁、不新增 CLI 面**（靠 `search_fn` / `SearchOptions` 注入）。理由：SC1 点名要「报告 gain gap」，直接实测比从四臂推算诚实。 — **Reversibility:** reversible — 诊断臂 additive。
- **D-07:** `search_fn` 注入**复用现有类型**：`search_fn: (query, SearchOptions) -> list[SearchResult]`；四臂（+诊断臂）由同一 evaluator 对同一 query 集构造不同 `SearchOptions` / 前缀（`lex` 纯 BM25 / `anchor:` 纯 BM25 锚点 / `hybrid` / `hybrid+anchor`），复用 `SearchEvaluator` + `ndcg_at_k` + 新 `recall_at_k`，**不改 `SearchOptions` 形状、不动 MCP 契约、不新建评测专用抽象层**。 — **Reversibility:** costly — `SearchOptions` 是 CLI/MCP/pipeline 共享 dataclass，形状改动会波及已冻结的契约面。

### C. Verdict 门禁细节（EVL-03 / EVL-05）

- **D-08:** adopt 门禁**主配对 = `anchor` vs `lex`**（与 Phase 25 spike 的 lex→anchor +0.130203 同构、与「anchor 增强 BM25」论文主张一致）；`hybrid+anchor` vs `hybrid` 作次级配对、`vec:`+anchor 只诊断。理由：ANC-04 锁定 `hybrid+anchor` 只是诊断臂、默认关闭，升它等价于改默认 RRF 的 BM25 腿（与范围边界冲突）。 — **Reversibility:** costly — 主配对定义 verdict 中 paired delta 的语义与 `warrants_default_change` 调用输入。
- **D-09:** 胜出需**同时满足三条**：(1) held-out mean delta ≥ 0.01（`round(delta, 6)` 的 tie rule，复用 `warrants_default_change`）；(2) 10,000 次 seeded percentile bootstrap 的 95% CI 排除 0（复用 `paired_bootstrap`）；(3) `|mean delta|` **严格 > 1/N**（复用 Phase 24 WR-06 `strictly_above_noise_floor`）。EVL-03 报告 N / `1/N` / helped-hurt-unchanged，artifact 记 `min_heldout_for_epsilon_win=101`。理由：与 Phase 23/24 现行 verdict 规则一致，避免「0.01 名义胜出却被自身噪声地板否决」被误判为赢。 — **Reversibility:** costly — 门禁是已发布 verdict 契约；改动会让 v1.2 的 keep 决策与本阶段结论口径分叉。
- **D-10:** SC3 的「tuning 排名」= **tuning split 上四臂按 mean nDCG@10 排名**（复用 `rank_sweep` 的确定性排序 / 严格 tie 边界精神），候选臂必须排第一且与基线差 ≥ epsilon 才进 held-out；结合 D-03 的 tuning adequacy。**tuning 只筛选、held-out 才定胜负**；不跑全 45 配置 `SWEEP_GRID`（与锚点四臂不同层）。**读法确认（用户，2026-12-01）：**「候选臂」指可提升的候选——v1.3 内只有 `anchor`（D-08 主配对）；`hybrid+anchor` 与 `vec:`+anchor 是不进门禁的诊断臂（ANC-04 / D-06），不参与「排第一」的判定。候选须在可提升候选中排第一且领先 `lex` 至少 epsilon；四臂完整排名照常报告，artifact 同时记录「全部臂中名次」与「可提升候选中名次」。 — **Reversibility:** reversible — 排名口径局部。
- **D-11:** 主指标 **paired nDCG@10**（与 Phase 25 / `warrants_default_change` / 所有既有门禁一致）；**新增 `Recall@10` 作附加诊断列**，`recall_at_k` 的 `total_relevant` 口径由 planner 核对（Phase 25 D-07 先例）；附带 `Hit@10`、p50/p95 延迟。不做 nDCG/Recall 双主（会与只认 nDCG 的既有门禁冲突、需新门禁代码）。 — **Reversibility:** reversible — 报告列 additive。

### D. adopt 的交付语义（EVL-05 / ROADMAP SC3）

- **D-12:** 即使 held-out 证据胜出，本阶段交付的 `adopt` = **「证据支持升默认」的明确结论 + 写入 `docs/benchmarking.md` 与 PROJECT.md Key Decisions 的建议，但 v1.3 不改任何默认**（默认检索行为与 v1.2.5 逐字节一致、默认值不变）；真正的默认切换作为 ANC-F1 / ANC-F3 **留给 v1.4 单列契约变更阶段**。理由：REQUIREMENTS.md `v1.4+` / Out of Scope「`hybrid+anchor` 默认化 — v1.3 的定位是可证伪的诊断臂，不是默认行为变更」与 PROJECT.md 范围边界「不改默认检索行为」明确把默认化推迟；与 SC3「keep-default 时默认值不变」对称，并守住 v1.3 契约冻结。 — **Reversibility:** one-way — 反转需在 v1.4 重开范围决策、更新 5 份 wire goldens / `QueryInput`，并使 v1.2.5 冻结证明失效。
- **D-13:** `keep-default` 时「默认与 v1.2.5 逐字节一致」用**评测脚本 + 契约测试双证**：评测自身记录不加 `anchor:` / `--anchor` 的默认臂与基线 B0 逐字节一致；并复用 Phase 25 冻结证明（11 文件 SHA-256 `v1.2.5` START=END、MCP 契约 `13 passed`、7 工具 / 5 goldens / `QueryInput` / 13 deps 不变）作契约层证据。默认值不变由「零代码改动」+ 测试共同锁定，不只在文档里声明。**事实前提修正（研究实测，2026-11-30，已向用户报告）：** `bench/b0.json` 的 `retrieval` 是 `bm25`（BM25-only 的保存运行），不是 hybrid 默认臂，不能作默认臂的对照。默认 `hybrid` 臂改为与 `tests/fixtures/bench/heldout_defaults.json` 对照（实测 held-out nDCG@10 = `0.8120158986791898`，差值 `0.0`）；契约层证据用 11 文件 SHA-256 清单加两个 MCP 测试文件，不用整个 `tests/unit/mcp/` 目录作 pathspec（它现在会匹配 Phase 26 的 `test_backend_anchor.py`）。 — **Reversibility:** reversible — 证据脚本局部。
- **D-14:** verdict 证据 artifact 沿用 25/23/24 惯例：`27-VERDICT.md` + `bench/anchor-verdict.json`（**唯一权威**）+ `bench/four-arm-delta.csv` **同源生成**；`docs/benchmarking.md` 记证据与 limitation。JSON 记 verdict / 双轨 / 四臂+诊断臂 / bootstrap CI / N / `1/N` / helped-hurt-unchanged / per-leg × per-language / p50-p95 / 调用数命中率 / 论文数值不可迁移声明 / `LFM Open License v1.0` 约束。 — **Reversibility:** reversible — artifact 排版局部。

### Claude's Discretion

用户 14 题全部选择推荐项，未另行指定细节。以下执行细节留给 researcher / planner 在锁定决策范围内决定：

- 双轨 verdict 冲突时以哪轨为准的精确措辞（建议：personal-eval N≥101 轨为门禁主轨，committed fixture 轨为可复现对照；若两轨结论不同，记 `insufficient` / 分歧并列出，不挑有利的一轨）。
- `insufficient-evidence`（N 不足、per-language 缺席、LLM 诊断臂不可用）时 verdict JSON 的 `decision` 字面值与 reasons 列表形状；`adopt` / `keep-default` 之外的第三态是否单独命名。
- p50/p95 采样口径（复用 `measure_query_times` / `percentile` 的 cold-start 与每臂计时样本数）、paired bootstrap 的 seed 数值与 `SUPPRESS_BELOW` 分组抑制阈值。
- `Recall@10` 的 `total_relevant` 口径核对结论、gain gap 的精确定义（相对差 / 绝对差）、per-leg 分组键（`category` vs `leg`）在 CSV 里的列名。
- `search_fn` 注入的最小接口实现位置（建议复用 `scripts/` 下一次性 runbook 或 phase-dir `bench/`，不进 `src/sif` 产品路径）、tuning adequacy 脚本的命名与 scratch 落点（`.planning/tmp/phase-27/`）。
- `hybrid+anchor` 次级配对、`vec:`+anchor 诊断臂具体靠 `SearchOptions.anchor_terms` + 前缀如何组合；诊断臂不进门禁的代码层隔离方式。
- 契约测试双证的确切命令（`shasum` 清单路径、两个现有 MCP 测试、B0 基线 artifact 引用）、`git diff` 冻结路径复核的形式。
- `27-VERDICT.md` / `bench/anchor-verdict.json` / `bench/four-arm-delta.csv` 的字段顺序与同源生成方式；`docs/benchmarking.md` 与 Key Decisions 的落点措辞；LFM 许可声明复用的 Phase 26 文案。
- 新增 pytest 回归测试 / 90% coverage 门禁的补测方式（若评测仪器落进 `src/sif`）、`make docs-generate` / docs CI diff gate 是否因新增报告文档触发。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Scope and requirements

- `.planning/ROADMAP.md` §Phase 27 — goal、EVL-01..05、五条 success criteria（四臂 search_fn 注入、Recall@10 / vec:+anchor gain gap、paired delta / 10,000 bootstrap / N / 1/N / helped-hurt-unchanged / per-leg × per-language / p50-p95 / 调用数命中率、adopt vs keep-default 与 0.01 tie rule + CI 排除 0、论文数值不可迁移 + LFM 许可）
- `.planning/REQUIREMENTS.md` — v1.3 Requirements（EVL-01..05 为唯一 Pending 组）、Out of Scope（`hybrid+anchor` 默认化 / 论文数值 / 远程默认等）、`v1.4+` ANC-F1/F3、Traceability（EVL→Phase 27）
- `.planning/PROJECT.md` — Current Milestone v1.3、Target features「证据门禁」、Key Decisions（LFM3 定位 / 零模型确定性基线 / 止损 / 契约 / v1.3 范围与模型定位 / Phase 23 keep-qwen3 / Phase 24 min_heldout_for_epsilon_win=101）、Constraints、Out of Scope「不改默认检索行为」
- `.planning/STATE.md` — current position（Phase 27 ready to plan）、Phase 25/26 累积决策、2026-11-30 Nyquist 验证与 `26-REVIEW.md` INFO-1 更正（词表守卫按短语判定、多词锚点保留语义 —— Phase 27 守卫 A/B 按更正后语义读）
- `.planning/config.json` — `workflow.auto_advance`, `workflow.discuss_mode`, `workflow.text_mode`, `mode: yolo`, `workflow.research`, `workflow.plan_check`

### Research basis

- `.planning/v1.3-ui-anchor-milestone-research.md` — v1.3 范围研究；5-phase / UI 结构已被 3-phase roadmap 取代，但代码勘察、评测纪律、cache / PRF 边界、成本预算仍适用
- `/Users/forrest/Downloads/SIF-LLM-Anchor-Implementation-Guide.md` — LLM Anchor 论文/实现指南；模型推荐 Qwen3.5-4B 已被 PROJECT.md 的 LFM3 决策取代，评测纪律与「论文数值不可迁移」边界仍适用（workspace-external）
- `.planning/research/UI-FRONTEND.md` — v1.3 研究基础之一；Web UI 部分已推迟 v1.4，不作为本阶段范围

### Prior phase decisions and artifact conventions（Phase 27 直接复用）

- `.planning/phases/25-contract-freeze-feasibility-spike/25-CONTEXT.md` — D-01..D-16：spike 纪律、query-only 规则锚点、契约冻结基线、tuning/heldout 分拆、`1/N` 噪声下限、chat template 遗留提示
- `.planning/phases/25-contract-freeze-feasibility-spike/bench/spike-verdict.json` — `directional-signal` 权威证据（+0.130203、helped 6 / hurt 0 / unchanged 30、36 tuning-only 查询）
- `.planning/phases/25-contract-freeze-feasibility-spike/bench/spike-delta.csv` — 36 行配对 delta 表排版
- `.planning/phases/25-contract-freeze-feasibility-spike/bench/anchor-table.json` — 规则锚点映射表（Phase 26 `src/sif/search/anchor.py` 逐字移植来源）
- `.planning/phases/25-contract-freeze-feasibility-spike/25-CONTRACT-FREEZE.md` — 11 文件 SHA-256 `v1.2.5` START=END 冻结证明（D-13 契约层证据复用）
- `.planning/phases/26-anchor-arm-deterministic-cache/26-CONTEXT.md` — D-01..D-16：`ANCHOR` 纯 BM25 腿、`SearchOptions.anchor_terms` 唯一注入点、`llm_cache` 命名空间、fail-open、`SIF_ANCHOR_*`、成本元数据、词表守卫 A/B、LFM 许可；其 `<deferred>` 明确把四臂正式评测 / Recall@10 / bootstrap / held-out / adopt-keep-default verdict 留给 Phase 27
- `.planning/milestones/v1.2-phases/18-quality-instrument-personal-bench-rapidfuzz-dym/18-CONTEXT.md` — 0.01 tie rule / 10,000 bootstrap / tuning-heldout / saved-run 纪律
- `.planning/milestones/v1.2-phases/23-harrier-gated-evaluation/23-CONTEXT.md` — 隔离双臂、identity、adequacy preflight、verdict artifact、keep-default、`min_heldout_for_epsilon_win=101`、absent-evidence 记不足
- `.planning/milestones/v1.2-phases/24-tuning-models-ux-install-docs/24-CONTEXT.md` — held-out gate、`--min-heldout 101` 加宽、WR-06 严格 1/N 否决、scratch / artifact 惯例、`make docs-generate`
- `.planning/milestones/v1.2-phases/23-harrier-gated-evaluation/bench/harrier-verdict.json` 与 `24-tuning-models-ux-install-docs/bench/*.json` — verdict JSON / phase-dir `bench/*.json` 惯例
- `docs/benchmarking.md` — held-out 证据、verdict 与 limitation 记录风格（本阶段写入落点）

### Code anchors（当前 `src/sif/` 实测，2026-11-30）

- `src/sif/search/benchmark.py:53` `recall_at_k` / `:86` `ndcg_at_k` / `:99` `hit_at_k` / `:104` `percentile` / `:115` `measure_query_times` / `:381` `rank_sweep` / `:414` `warrants_default_change` / `:430` `SearchEvaluator` — 四臂评测评主指标与门禁的直接复用面
- `src/sif/search/personal_bench.py:85` `BOOTSTRAP_RESAMPLES = 10_000` / `:1868` `paired_bootstrap` / `:609` `strictly_above_noise_floor` / `:70` `SUPPRESS_BELOW` — 配对 bootstrap 与严格 1/N 否决（Phase 24 WR-06）
- `src/sif/search/embedder_verdict.py` / `src/sif/search/tuning_verdict.py` — 纯判定 verdict 规则、`decide_from_payload` / `VerdictDecision.to_dict` 的 artifact 排版参考
- `src/sif/search/anchor.py` — `AnchorResolution`（`terms` / `backend` / `generator_calls` / `cache_hits` / `fallback_reason`）、`AnchorResolver.resolve`、`derive_rule_anchors`、`normalize_query`、`LocalGGUFGenerator` / `OpenAICompatibleGenerator`、`AnchorBackendUnavailable` / `AnchorGenerationFailed` / `AnchorBudgetExceeded`、规则锚点 `rules` 后端不写 `llm_cache`
- `src/sif/core/models.py:393` — `SearchOptions.anchor_terms: list[str] | None`（唯一注入点）；`SearchType.ANCHOR` 枚举
- `src/sif/search/hybrid.py` / `src/sif/mcp/backend.py` — 两处前缀映射同步（`anchor:` 透传）、`SearchPipeline.last_anchor_resolution` 运行级元数据（每次 search 重置、不进 `SearchResult.to_dict`）
- `src/sif/cli/commands/search.py` — `query` 的 `--anchor` flag、`--explain` 的 stderr 成本元数据
- `tests/fixtures/bench/queries.json` — 56 条 graded fixture（tuning 36 / heldout 20，category 四维、无 `language` 字段）、`corpus_root: corpus`
- `tests/fixtures/bench/corpus/` — 150 文档冻结 corpus
- `tests/fixtures/bench/heldout_defaults.json` — held-out 默认值与基线
- `scripts/harrier_eval.py` / `scripts/chunk_sweep.py` / `scripts/breadcrumb_eval.py` — 隔离双臂 runbook、adequacy preflight、scope-keyed resume、`ARTIFACT_PATH` 默认、verdict stage machine 的排版参考
- `scripts/generate_bench_fixture.py` — fixture 生成口径（本阶段不重生成冻结 fixture）
- `tests/unit/mcp/test_wire_transcripts.py` + `tests/unit/mcp/goldens/*.json` — 5 份冻结 wire goldens（本阶段零改动）
- `tests/unit/mcp/test_packaging.py` — 13 项 runtime 依赖冻结断言（本阶段零改动）
- `pyproject.toml` / `uv.lock` — `llama-cpp-python==0.3.35` 锁定、coverage `fail_under = 90`
- `Makefile` / `scripts/generate_cli_ref.py` / `scripts/generate_config_ref.py` — `make docs-generate` 与 docs CI diff gate
- `.gitignore` — `.planning/tmp/` scratch 忽略规则（一次性 runbook / scratch DB 落点）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- `SearchEvaluator` + `ndcg_at_k` / `recall_at_k` / `hit_at_k` / `percentile` / `measure_query_times`：四臂评测主指标、Recall@10、p50/p95 的直接复用面，无需重写指标代码。
- `warrants_default_change`（held-out 0.01 tie rule）、`paired_bootstrap`（seed 10,000 percentile CI 排除 0）、`strictly_above_noise_floor`（严格 1/N）、`rank_sweep`（确定性 tuning 排名 / 严格 tie 边界）：D-09/D-10 门禁三条件与 tuning 排名的现成实现。
- `embedder_verdict.py` / `tuning_verdict.py` 的 `VerdictDecision.to_dict` / `decide_from_payload`：verdict artifact 与「每条拒绝都点名失败条件」的排版参考。
- `search_fn: (query, SearchOptions) -> list[SearchResult]`：`SearchOptions.anchor_terms` 是唯一注入点，四臂（+诊断臂）可由同一 evaluator 对同一 query 集构造不同 options/前缀组合出来，无需新增抽象层或改产品类型。
- `AnchorResolution` 运行级成本元数据（`backend` / `generator_calls` / `cache_hits` / `fallback_reason`）+ `SearchPipeline.last_anchor_resolution`：EVL-04 调用数 / 命中率 / 降级原因的直接来源。
- `sif eval --personal --min-heldout 101` + 语言感知加宽 + `--require-language`：D-01 第二轨（N≥101）与 D-02 per-language 的现成仪器（Phase 24 已实测 N=194）。
- Phase 25 冻结证明（11 文件 SHA-256、MCP 契约 `13 passed`、B0 基线 artifact）：D-13「默认与 v1.2.5 逐字节一致」契约层证据可复用。
- 25/23/24 的 phase-dir `bench/*.json` + `*-VERDICT.md` + `*-DISCUSSION-LOG.md`、`docs/benchmarking.md`：证据 artifact 与报告排版惯例。

### Established Patterns

- 零新增 runtime 依赖；MCP 7 工具 / 5 goldens / `QueryInput` / 13 deps 冻结；默认路径 byte-identical（不加 `anchor:` / `--anchor` 时与 v1.2.5 逐字节一致、零构造零模型加载）。
- held-out 纪律：tuning 只筛选 / adequacy，held-out 才定胜负；`keep-default` / insufficient-evidence 是有效交付；缺席证据记不足、绝不伪造（Phase 23）。
- verdict 门禁：0.01 tie rule（`round(delta, 6)`）+ 10,000 bootstrap CI 排除 0 + 严格 1/N 噪声地板否决；`min_heldout_for_epsilon_win=101` 必须记录。
- 论文数值不可迁移、必须本机实测；`LFM Open License v1.0` §5 与再分发义务写入文档。
- scratch / 一次性脚本放 gitignored `.planning/tmp/`；提交的只是代码、测试、文档与 phase 目录 artifact；JSON 为唯一权威、CSV + 报告同源生成。
- generator-owned docs（`docs/cli-reference.md` / `docs/configuration.md`）靠 `make docs-generate` 重生成、CI diff 为 0；hand-maintained 文档（`docs/benchmarking.md`、changelog、用户文档）单独维护。
- STATE.md / ROADMAP.md 不直接编辑；会话与状态变化走 `gsd_run`。
- 新增 `src/sif` Python 代码自动纳入 `fail_under = 90`；6-cell CI（py3.11–3.13 × ubuntu/macos）全绿。
- CLI 错误用 `click.ClickException`；日志到 stderr、logger 前缀 `sif`；非 TTY 输出保持纯文本 / JSON，告警不污染 stdout。

### Integration Points

- `src/sif/search/benchmark.py` / `src/sif/search/personal_bench.py`：四臂评测仪器、`Recall@10` 报告列、paired bootstrap / 噪声地板 / tuning 排名的复用落点（优先复用、不重写产品门禁）。
- `src/sif/search/anchor.py` + `src/sif/core/models.py` `SearchOptions.anchor_terms`：`search_fn` 注入四臂 / 诊断臂的构造面；`AnchorResolution` 供 EVL-04 成本列读取。
- `scripts/`（建议新增一次性 four-arm / verdict runbook，参照 `harrier_eval.py` 的 stage machine / adequacy / ARTIFACT_PATH 惯例）或 phase-dir `bench/`：评测脚本与证据产物落点；不进 `src/sif` 产品路径则无需新增 coverage 守卫。
- `tests/fixtures/bench/queries.json` + `corpus/`：committed 轨唯一查询/语料来源（**不改动冻结 fixture**，不加 `language` 字段）。
- `docs/benchmarking.md` + `.planning/PROJECT.md` Key Decisions：verdict 证据 / limitation / 论文数值不可迁移 / LFM 许可 / adopt 建议的文档落点。
- `.planning/phases/27-evidence-gate-verdict/`：待产出 `27-CONTEXT.md`、`27-DISCUSSION-LOG.md`、`27-VERDICT.md`、`bench/anchor-verdict.json`（权威）、`bench/four-arm-delta.csv`、后续 `27-*-PLAN.md` / `27-*-SUMMARY.md` / `27-VERIFICATION.md`。
- `.planning/tmp/phase-27/`：tuning adequacy 脚本、双轨 scratch DB、原始日志（gitignored）。

</code_context>

<specifics>
## Specific Ideas

- 已勘察事实：`tests/fixtures/bench/queries.json` 共 56 条（tuning 36 / heldout 20，category = keyword/synonym/multilingual/rival 各 14），**无 `language` 字段**；corpus 150 文档。heldout N=20 → `1/N = 0.05`，在 `0.01` tie rule + 严格 1/N 否决下 0.01 胜出结构性不可能；Phase 23 记录 `min_heldout_for_epsilon_win=101`，Phase 24 `--min-heldout 101` 实测 N=194。这是 D-01「双轨」的直接依据。
- Phase 25 信号证据：query-only 规则锚点在 36 条 tuning-only 查询上平均 paired nDCG@10 **+0.130203**、helped 6 / hurt 0 / unchanged 30、噪声下限 `1/36 = 0.027778`、固定种子重跑一致，判定 `directional-signal`；本阶段 D-03 tuning adequacy 与 D-08 主配对 `anchor` vs `lex` 与此同构。
- `anchor:` 注入实测（Phase 26）：锚点只能以 OR 备选扩展 FTS MATCH（字面 AND-prepend 实测 36/36 查询 0 结果）；`anchor_terms=[]` 语义为「显式无锚点」并绕过 resolver；`last_anchor_resolution` 每次 search 重置、绝不进 `SearchResult.to_dict`；规则锚点不缓存、生成器后端成功才写 `llm_cache`；`--anchor` 只在 `query` 命令上与 `--rerank` 并列。
- `26-REVIEW.md` INFO-1 已在 `26-REVIEW-DISPOSITION.md` 更正（2026-11-30）：词表守卫按短语判定，`machine learning` / `neural networks` / `deep learning` / `深度学习` 在 150 篇 bench 语料上都被保留，只有短语本身不在索引里才丢弃。Phase 27 的守卫 A/B 按更正后语义读，不要沿用「总是被丢弃」的旧注记。
- Phase 23 `keep-qwen3`（整体 Δ +0.00943，CI [−0.0296, +0.0484]，N=56，噪声地板 0.01786）与 Phase 24 `keep-default` / `keep-breadcrumb-off` 是「无胜出不切默认」的已发布先例；本阶段 `keep-default` 与之同构。
- 14 个讨论题全部采用推荐项；每题备选项与优劣记录在 `27-DISCUSSION-LOG.md`。讨论沿用 Phase 25/26 的中文惯例（response_language 未显式配置，用户此前要求中文讨论）。

</specifics>

<deferred>
## Deferred Ideas

- 把 `hybrid+anchor` 升默认、把规则锚点基线升级为默认后端、Qwen3-8B 级对照臂、MCP `anchor` 请求字段 —— REQUIREMENTS.md `v1.4+` / ANC-F1..F3；即使本阶段证据胜出也只记建议（D-12），需 v1.4 单列契约变更阶段并更新 5 份 wire goldens。
- 若未来要给 committed fixture 加 `language` 字段以在同一轨出 per-leg × per-language：本阶段明确否决（会触碰冻结 fixture / goldens / Phase 25 配对口径），列为潜在独立阶段，不是本阶段延期功能。
- 把 LLM 生成器臂纳入 adopt 主判定、远程 OpenAI-compatible 后端作为默认、改默认 embedder / RRF 权重 / `expand:` PRF —— 既有 Out of Scope / PROJECT.md 锁定。
- Web UI / REST / `sif serve`、可写 UI、服务层抽取、chat-with-notes —— 推迟 v1.4，Out of Scope 条款不反转。
- 全 45 配置 `SWEEP_GRID` 用于锚点臂、给 verdict 加 nDCG/Recall 双主门禁 —— 明确否决的备选项（D-10 / D-11），不是延期功能；理由见 `27-DISCUSSION-LOG.md`。

本轮未提出任何新能力请求，讨论始终留在 Phase 27 范围内。

</deferred>

---

*Phase: 27-Evidence Gate & Verdict*
*Context gathered: 2026-11-30*
