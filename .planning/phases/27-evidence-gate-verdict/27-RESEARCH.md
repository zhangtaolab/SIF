# Phase 27: Evidence Gate & Verdict - Research

**Researched:** 2026-11-30
**Domain:** Local hybrid search evaluation / held-out evidence gating (Python 3.11+, SQLite FTS5, in-process `SearchPipeline`, pytest)
**Confidence:** HIGH (all reusable APIs read in-repo this session; the four-arm harness was executed end-to-end on the frozen fixture)

## Summary

Phase 27 adds **no retrieval behaviour**. It adds an *evidence instrument*: a runbook that
injects the same fixture queries into `lex` / `anchor` / `hybrid` / `hybrid+anchor` (plus a
`vec:`+anchor diagnostic) through the existing `SearchPipeline` + `SearchOptions`, and then
applies the **already-published** verdict primitives (`noise_gate`, `paired_bootstrap`,
`warrants_default_change`, `strictly_above_noise_floor`) to decide `adopt` vs `keep-default`.
Every gate primitive already exists in `src/sif/search/benchmark.py` and
`src/sif/search/personal_bench.py`; no new metric or gate code is required.

I executed the four-arm evaluation against the committed 56-query fixture using the
deterministic `ConceptEmbedder` + `build_bench_db` substrate. It runs in seconds, needs no
model, and reproduces the committed held-out snapshot **exactly** (`0.8120158986791898`,
abs diff `0.0`). The main pair `anchor` vs `lex` yields **+0.127246** on tuning
(helped 6 / hurt 0) — the Phase 26 OR-injection number, *not* Phase 25's +0.130203 (which came
from a different RRF-probe mechanism). On the 20 held-out queries the delta is +0.0417 with a
`1/N = 0.05` floor, so a 0.01 win is **structurally impossible** — the committed track is a
reproducible comparison that honestly records `keep-default`, never the verdict track.

The personal track (`sif eval --personal --min-heldout 101`, N≥101) is the only route that can
produce `adopt`, and it requires a **user-approved corpus plus a real embedder**. Neither is
present in this environment (the Phase 24 corpus path is absent and the model cache is empty),
so the plan must treat the personal run as a `checkpoint:human-verify` dependency whose absence
still delivers `keep-default` with `insufficient-evidence`.

**Primary recommendation:** Put the instrument in a committed `scripts/four_arm_eval.py`
(+ `tests/unit/scripts/test_four_arm_eval.py`), reuse the product primitives unchanged, emit
`bench/anchor-verdict.json` (authoritative) + `bench/four-arm-delta.csv` + `27-VERDICT.md`
from one row list, and keep the personal track a conditional checkpoint. Do not touch
`src/sif`, `SearchOptions`, MCP, wire goldens, or dependencies.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Locked upstream — do not re-litigate

- v1.3 只做 LLM Anchor；Web UI 推迟 v1.4，`Web UI` 与 `chat-with-notes / ask` 的 Out of Scope 条款不反转（PROJECT.md / REQUIREMENTS.md / Phase 25/26）。
- LFM3-1.7B-GGUF Q4_K_M 是用户自行下载的可选实验臂，不打进 wheel/sdist、不默认启用、不自动下载；**默认仍是零模型确定性锚点基线**（PROJECT.md Key Decisions）。
- MCP 7 工具、5 份 wire goldens、`QueryInput` 不变；不新增 MCP `anchor` 请求字段；零新增 runtime 依赖；`test_packaging.py` 冻结的 13 项核心依赖不变（Phase 25 逐字节证明，Phase 26 保持）。
- Phase 25 判定 `directional-signal`（36 条 tuning-only 查询 +0.130203、helped 6/hurt 0、噪声下限 1/36），Phases 26/27 解锁；0.01 tie rule / 10,000 bootstrap / held-out / `1/N` 噪声地板是**本阶段的正式门禁**，现在才消费，Phase 25/26 未提前使用。
- Phase 23 记录 `min_heldout_for_epsilon_win=101`、Phase 24 用 `--min-heldout 101` 在 610 文档语料上取到 held-out N=194；Phase 24 WR-06 的 `strictly_above_noise_floor` 严格 1/N 否决是当前已发布的 verdict 规则。
- `anchor:` 前缀 / `--anchor` 默认走**零模型规则锚点**（`rules` 后端，不触碰 `llm_cache`、不加载模型）；`ANCHOR` 是纯 BM25 腿；`hybrid+anchor` 仅诊断臂、默认关闭、不替换默认 RRF 的 BM25 腿；`SearchOptions.anchor_terms` 是唯一注入点、settings 不绕过 `SearchOptions`（Phase 26 D-01..D-16）。
- 论文数值（+0.11–0.19 nDCG、1.5 s/query、158 查询）来自代码搜索基准，不可迁移到个人 Markdown 笔记、必须本机实测；`LFM Open License v1.0` §5（$10M 营收阈值）与再分发义务已在 Phase 26 写入用户文档 / Key Decisions（ROADMAP SC4，本阶段不重问、须在报告里保留声明）。
- `keep-default` 时默认检索行为与 `v1.2.5 (6c25e88d9913)` 完全一致、默认值不变仍被接受为交付（ROADMAP SC3）。

#### A. Held-out 语料与 N（EVL-01 / EVL-04 / EVL-05）

- **D-01:** held-out 证据走**双轨**：(1) 已提交的 `tests/fixtures/bench/queries.json`（56 条 graded fixture：tuning 36 / heldout 20、150 文档 corpus）作可复现的四臂 `search_fn` 注入对比，与 Phase 25 spike 同构、CI 可重跑；(2) `sif eval --personal --min-heldout 101` 在**用户批准语料**上加宽到 held-out N≥101，作为 0.01 门禁真正 admissible 的 verdict 轨（Phase 24 先例）。两轨都跑同样四臂（+诊断臂）。理由：committed fixture 的 1/20 = 0.05 噪声地板使 0.01 胜出**结构上不可能**（`min_heldout_for_epsilon_win=101`），只用它会把 verdict 锁死为 insufficient、假设不可证伪；只用个人语料则 CI 无法重跑。 — **Reversibility:** costly — 双轨口径决定 verdict artifact 结构与 `docs/benchmarking.md` 的 limitation 措辞；删除任一轨会让「adopt 可达」或「可复现」之一失效，需重跑全部证据。
- **D-02:** per-leg × per-language **分轨取、缺失记不足**：committed 轨用现有 `category`（keyword / synonym / multilingual / rival）作 per-leg 分组；per-language 只在 personal-eval 轨用 Phase 23/24 的语言感知检测与 `--require-language`；**不给冻结 fixture 加 `language` 字段**（避免改动 goldens / 基线 / Phase 25 配对口径）；缺席组合记 `insufficient`、绝不伪造（Phase 23 absent-evidence 惯例）。理由：fixture 无 `language` 字段，multilingual 类别不等于 per-language。 — **Reversibility:** reversible — 报告分组口径局部；但给 fixture 加字段会触碰冻结基线，已明确否决。
- **D-03:** 四臂正式跑之前先做 **tuning adequacy 前置检查**：在 tuning split 重跑 `lex` → `anchor` 配对 delta，确认 `search_fn` 注入与 Phase 25 的 +0.130203 口径一致再花四臂预算；纯本地零模型、不读 heldout、不判胜负（Phase 23 adequacy preflight 先例）。 — **Reversibility:** reversible — 前置脚本局部。

#### B. 四臂与锚点后端口径（EVL-01 / EVL-02 / EVL-04）

- **D-04:** 主 verdict 评测用**零模型规则锚点基线**（`rules` 后端，与 Phase 25 +0.130203 信号同源、可复现、CI 可重跑、与 PROJECT.md 默认基线一致）；**LLM 生成器只作可选诊断臂**，单独标注、**不进 adopt 判定**。理由：opt-in 本地 GGUF 需用户自备 LFM3 GGUF（主 pin 0.3.35 无法加载 `lfm3`）、不可在 CI 复现、与默认基线不对齐；远程 OpenAI-compatible 还会外发 query 文本。 — **Reversibility:** costly — 若把 LLM 臂纳入 adopt 判定，需失效全部缓存并重跑证据，且与「默认零模型基线」Key Decision 冲突。
- **D-05:** EVL-04 成本可见**如实记零＋诊断臂单列**：规则锚点轨明确记 `generator_calls=0`、`cache_hits=0`、`backend="rules"`（与 Phase 26 D-11「规则锚点不缓存」/ D-12 一致），**不伪造命中率、不把「零调用」写成 100% 命中**；LLM 诊断臂单独报调用数 / 命中率 / `fallback_reason` / `anchor_backend`。 — **Reversibility:** reversible — 报告字段局部。
- **D-06:** ROADMAP SC1 的 `vec:` + anchor **作第五诊断臂 + gain gap**：四臂之外加一个 `vec:`+anchor 诊断臂（向量腿 + 锚点增强 BM25 腿的 hybrid 变体），报告它相对 `hybrid+anchor` 的 gain gap；**只作诊断、不进 adopt 门禁、不新增 CLI 面**（靠 `search_fn` / `SearchOptions` 注入）。理由：SC1 点名要「报告 gain gap」，直接实测比从四臂推算诚实。 — **Reversibility:** reversible — 诊断臂 additive。
- **D-07:** `search_fn` 注入**复用现有类型**：`search_fn: (query, SearchOptions) -> list[SearchResult]`；四臂（+诊断臂）由同一 evaluator 对同一 query 集构造不同 `SearchOptions` / 前缀（`lex` 纯 BM25 / `anchor:` 纯 BM25 锚点 / `hybrid` / `hybrid+anchor`），复用 `SearchEvaluator` + `ndcg_at_k` + 新 `recall_at_k`，**不改 `SearchOptions` 形状、不动 MCP 契约、不新建评测专用抽象层**。 — **Reversibility:** costly — `SearchOptions` 是 CLI/MCP/pipeline 共享 dataclass，形状改动会波及已冻结的契约面。

#### C. Verdict 门禁细节（EVL-03 / EVL-05）

- **D-08:** adopt 门禁**主配对 = `anchor` vs `lex`**（与 Phase 25 spike 的 lex→anchor +0.130203 同构、与「anchor 增强 BM25」论文主张一致）；`hybrid+anchor` vs `hybrid` 作次级配对、`vec:`+anchor 只诊断。理由：ANC-04 锁定 `hybrid+anchor` 只是诊断臂、默认关闭，升它等价于改默认 RRF 的 BM25 腿（与范围边界冲突）。 — **Reversibility:** costly — 主配对定义 verdict 中 paired delta 的语义与 `warrants_default_change` 调用输入。
- **D-09:** 胜出需**同时满足三条**：(1) held-out mean delta ≥ 0.01（`round(delta, 6)` 的 tie rule，复用 `warrants_default_change`）；(2) 10,000 次 seeded percentile bootstrap 的 95% CI 排除 0（复用 `paired_bootstrap`）；(3) `|mean delta|` **严格 > 1/N**（复用 Phase 24 WR-06 `strictly_above_noise_floor`）。EVL-03 报告 N / `1/N` / helped-hurt-unchanged，artifact 记 `min_heldout_for_epsilon_win=101`。理由：与 Phase 23/24 现行 verdict 规则一致，避免「0.01 名义胜出却被自身噪声地板否决」被误判为赢。 — **Reversibility:** costly — 门禁是已发布 verdict 契约；改动会让 v1.2 的 keep 决策与本阶段结论口径分叉。
- **D-10:** SC3 的「tuning 排名」= **tuning split 上四臂按 mean nDCG@10 排名**（复用 `rank_sweep` 的确定性排序 / 严格 tie 边界精神），候选臂必须排第一且与基线差 ≥ epsilon 才进 held-out；结合 D-03 的 tuning adequacy。**tuning 只筛选、held-out 才定胜负**；不跑全 45 配置 `SWEEP_GRID`（与锚点四臂不同层）。 — **Reversibility:** reversible — 排名口径局部。
- **D-11:** 主指标 **paired nDCG@10**（与 Phase 25 / `warrants_default_change` / 所有既有门禁一致）；**新增 `Recall@10` 作附加诊断列**，`recall_at_k` 的 `total_relevant` 口径由 planner 核对（Phase 25 D-07 先例）；附带 `Hit@10`、p50/p95 延迟。不做 nDCG/Recall 双主（会与只认 nDCG 的既有门禁冲突、需新门禁代码）。 — **Reversibility:** reversible — 报告列 additive。

#### D. adopt 的交付语义（EVL-05 / ROADMAP SC3）

- **D-12:** 即使 held-out 证据胜出，本阶段交付的 `adopt` = **「证据支持升默认」的明确结论 + 写入 `docs/benchmarking.md` 与 PROJECT.md Key Decisions 的建议，但 v1.3 不改任何默认**（默认检索行为与 v1.2.5 逐字节一致、默认值不变）；真正的默认切换作为 ANC-F1 / ANC-F3 **留给 v1.4 单列契约变更阶段**。理由：REQUIREMENTS.md `v1.4+` / Out of Scope「`hybrid+anchor` 默认化 — v1.3 的定位是可证伪的诊断臂，不是默认行为变更」与 PROJECT.md 范围边界「不改默认检索行为」明确把默认化推迟；与 SC3「keep-default 时默认值不变」对称，并守住 v1.3 契约冻结。 — **Reversibility:** one-way — 反转需在 v1.4 重开范围决策、更新 5 份 wire goldens / `QueryInput`，并使 v1.2.5 冻结证明失效。
- **D-13:** `keep-default` 时「默认与 v1.2.5 逐字节一致」用**评测脚本 + 契约测试双证**：评测自身记录不加 `anchor:` / `--anchor` 的默认臂与基线 B0 逐字节一致；并复用 Phase 25 冻结证明（11 文件 SHA-256 `v1.2.5` START=END、MCP 契约 `13 passed`、7 工具 / 5 goldens / `QueryInput` / 13 deps 不变）作契约层证据。默认值不变由「零代码改动」+ 测试共同锁定，不只在文档里声明。 — **Reversibility:** reversible — 证据脚本局部。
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

### Deferred Ideas (OUT OF SCOPE)

- 把 `hybrid+anchor` 升默认、把规则锚点基线升级为默认后端、Qwen3-8B 级对照臂、MCP `anchor` 请求字段 —— REQUIREMENTS.md `v1.4+` / ANC-F1..F3；即使本阶段证据胜出也只记建议（D-12），需 v1.4 单列契约变更阶段并更新 5 份 wire goldens。
- 若未来要给 committed fixture 加 `language` 字段以在同一轨出 per-leg × per-language：本阶段明确否决（会触碰冻结 fixture / goldens / Phase 25 配对口径），列为潜在独立阶段，不是本阶段延期功能。
- 把 LLM 生成器臂纳入 adopt 主判定、远程 OpenAI-compatible 后端作为默认、改默认 embedder / RRF 权重 / `expand:` PRF —— 既有 Out of Scope / PROJECT.md 锁定。
- Web UI / REST / `sif serve`、可写 UI、服务层抽取、chat-with-notes —— 推迟 v1.4，Out of Scope 条款不反转。
- 全 45 配置 `SWEEP_GRID` 用于锚点臂、给 verdict 加 nDCG/Recall 双主门禁 —— 明确否决的备选项（D-10 / D-11），不是延期功能；理由见 `27-DISCUSSION-LOG.md`。

本轮未提出任何新能力请求，讨论始终留在 Phase 27 范围内。
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| EVL-01 | `lex` / `anchor` / `hybrid` / `hybrid+anchor` 四臂可在同一 fixture 上通过 `search_fn` 注入评测 | `SearchEvaluator.evaluate_per_query` (`benchmark.py:547`) takes `(query) -> list[SearchResult]`; each arm is a closure over one hoisted `SearchPipeline` (`hybrid.py:241`) with `parse_prefix` / `default_search_type` / `SearchOptions.anchor_terms`. Empirically all four arms run on the frozen fixture (see Measured Baseline). |
| EVL-02 | 新增 `Recall@10`，并报告 `vec:` + anchor 诊断臂的 gain gap | `recall_at_k(relevance, total_relevant, k)` exists at `benchmark.py:53`; the aggregate is already exposed as `BenchReport.legacy_metrics["recall@10"]` (`benchmark.py:682`). `total_relevant` must count `grade > 0` only (`rival` fixtures carry a graded-0 neighbor). Diagnostic arm = `vec:` route with `anchor_terms` (inert on the vector leg; `test_hybrid.py:1049`). |
| EVL-03 | 报告 paired delta、10,000 次 bootstrap 95% CI、N / `1/N` noise floor 与 helped-hurt-unchanged 计数 | `noise_gate` (`personal_bench.py:1904`) returns exactly `GateResult{n, baseline_mean, current_mean, mean_delta, ci_low, ci_high, helped, hurt, unchanged, noise_floor, winner, regression, sufficient}`; `paired_bootstrap` (`:1868`) is seed-0, 10,000 resamples; `strictly_above_noise_floor` (`:609`). |
| EVL-04 | 报告 per-leg × per-language、p50/p95 延迟、生成调用数与缓存命中率 | Committed track groups by `category` (`benchmark.py:21`); per-language is `insufficient` because the fixture has no `language` field (verified). Personal track reuses `group_noise_gates` / `leg_language_noise_gates` (`:1969` / `:2088`). Latency from `report(clock=...)` / `measure_query_times` (`:115`). Costs from `AnchorResolution` (`anchor.py:184`). |
| EVL-05 | 只有 tuning 排名 + held-out 胜出（0.01 tie rule 且 CI 排除 0）才讨论升默认；否则记录 `keep-default` 且默认值不变 | Tuning rank uses `rank_sweep`'s rounded-delta tie rule (`benchmark.py:381`); held-out decision uses `warrants_default_change` (`:414`) + `noise_gate.winner`; `min_heldout_for_epsilon_win=101` (`embedder_verdict.py:40`). Default-byte-identical proof: hybrid arm reproduces `heldout_defaults.json` exactly (verified). |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Four-arm evaluation harness (`search_fn` injection, per-query rows) | Offline evidence runbook (`scripts/`) | Product evaluator (`src/sif/search/benchmark.py`) | D-07 says reuse `SearchEvaluator` + `SearchOptions`; the harness is one-off evidence code, not product retrieval. |
| Metric math (nDCG@10 / Recall@10 / Hit@10 / percentile) | Product evaluator (`src/sif/search/benchmark.py`) | — | Already shipped and tested; hand-rolling would duplicate and drift. |
| Paired-delta gate (bootstrap CI, 1/N floor, tie rule) | Product verdict primitives (`src/sif/search/personal_bench.py`) | — | `noise_gate` is the published Phase 24 WR-06 rule; the runbook only calls it. |
| Arm construction (`lex` / `anchor` / `hybrid` / `hybrid+anchor` / `vec:`) | Product pipeline (`SearchPipeline` + `SearchOptions`) | Runbook closures | `SearchOptions.anchor_terms` is the single injection point; no product change. |
| Cost metadata (calls / hits / fallback / backend) | Product resolver (`AnchorResolver` / `AnchorResolution`) | Runbook read of `last_anchor_resolution` | Rules backend is a pure function and never touches `llm_cache`. |
| Verdict decision + artifact assembly | Offline evidence runbook (`scripts/`) | Phase-dir `bench/` artifacts | Keeps `src/sif` untouched (zero coverage/MCP/docs-gen exposure). |
| Personal-corpus query synthesis + N adequacy | Product instrument (`sif eval --personal`, `ensure_heldout`) | Runbook personal mode | Reuse the Phase 23/24 instrument; do not resynthesize a second query set. |
| Documentation (evidence + limitations + licence) | Hand-maintained `docs/benchmarking.md` + `PROJECT.md` Key Decisions | — | Not generator-owned; `make docs-generate` must stay zero-diff. |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.11+ (3.12.8 in this env) | Runbook + tests | Project floor; `requires-python >= 3.11` after the 2026-11-28 3.10 removal. |
| pytest | 9.0.3 | Test runner + `abs=1e-9` snapshot equality | Locked in `uv.lock`; `pytest.approx` is the house float comparison. |
| pytest-cov | 7.1.0 | `--cov=src/sif`, `fail_under=90` | Runbook under `scripts/` is outside coverage; no gate impact. |
| sqlite-vec (`sqlite_vec`) | `>=0.1.9` | Loads the vec0 extension for `build_bench_db` | Required by the deterministic hybrid arm; verified importable in `.venv`. |
| ruff | 0.15.x | Lint/format | CI lints `src tests`; `make lint` lints repo-wide, so keep `scripts/` clean too. |
| ty | 0.0.97 | Type check (`ty check src/sif`) | Runbook is not type-checked by the gate, but new code should be fully annotated per CLAUDE.md. |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `sif.search.benchmark` | in-repo | `SearchEvaluator`, `ndcg_at_k`, `recall_at_k`, `hit_at_k`, `percentile`, `measure_query_times`, `rank_sweep`, `warrants_default_change` | Every metric and the tuning tie rule. |
| `sif.search.personal_bench` | in-repo | `noise_gate`, `paired_bootstrap`, `strictly_above_noise_floor`, `SUPPRESS_BELOW`, `BOOTSTRAP_RESAMPLES`, `ensure_heldout`, `evaluate_known_items`, group gates | Every held-out gate and the personal track. |
| `sif.search.anchor` | in-repo | `derive_rule_anchors`, `AnchorResolution`, `AnchorResolver` | Anchor arms and EVL-04 cost metadata. |
| `sif.search.hybrid` | in-repo | `PREFIX_ROUTES`, `SearchPipeline` | Route selection and arm construction. |
| `tests.support.bench` | in-repo (dev) | `ConceptEmbedder`, `build_bench_db`, `EMBEDDING_DIM=32` | The only deterministic, model-free substrate; same one `test_bench_snapshot.py` uses. |
| `scripts.harrier_eval` | in-repo | `write_json`, `write_committed_artifact` pattern, `preflight_adequacy` pattern | Reuse atomic sorted JSON + corpus-scoped overwrite guard. |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Committed `scripts/` runbook | `src/sif/search/evidence.py` product module | Product path would enter the 90% coverage gate and risk docs/MCP drift; D-07 forbids a new abstraction layer. |
| `tests.support.bench.ConceptEmbedder` | a real embedder on a real index | Real embedder is not CI-reproducible (model download, torch absent in `.venv`); use it only on the personal track. |
| Explicit `anchor_terms` on `bm25` route (personal titles) | `anchor:` prefix | Prefix parsing would reinterpret a real title starting with `vec:`/`hyde:`/`lex:`; `sif eval` already uses `parse_prefix=False`. Equivalence verified on all 56 fixture queries (0 diffs). |

**Installation:** none — this phase adds **no new runtime or dev dependencies**.

**Version verification:** `python 3.12.8`, `pytest 9.0.3`, `sqlite_vec` import OK, `ruff 0.15.10`, `ty 0.0.97` verified in this session; `uv.lock` unchanged.

## Package Legitimacy Audit

> Not applicable: this phase installs **no external packages**. It uses only the Python standard library (`json`, `csv`, `subprocess`, `sqlite3`, `hashlib`, `math`, `time`, `argparse`, `pathlib`) and existing project/test dependencies.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| — | — | — | — | — | — | No installs |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
                 committed fixture (tests/fixtures/bench/queries.json, SHA-256 pinned)
                                   │  read-only; split in memory (tuning 36 / heldout 20)
                                   ▼
     ┌──────────────────────────────────────────────────────────────────────┐
     │ scripts/four_arm_eval.py  (pure functions + argparse stage machine)  │
     │                                                                      │
     │  build_bench_db(corpus, ConceptEmbedder)  ──► in-memory SQLite schema │
     │        (deterministic, no model, no network)                         │
     │                                                                      │
     │  arm closures:                                                       │
     │    lex            ──► SearchPipeline.search("lex:<q>", options)       │
     │    anchor         ──► SearchPipeline.search("anchor:<q>", options)    │
     │    hybrid         ──► SearchPipeline.search(q, options)               │
     │    hybrid+anchor  ──► SearchPipeline.search(q, options+anchor_terms)  │
     │    vec+anchor     ──► SearchPipeline.search("vec:<q>", options)       │
     │                         │                                            │
     │                         ▼                                            │
     │             SearchEvaluator.evaluate_per_query  (per-query nDCG/Hit)  │
     │             SearchEvaluator.report(clock=...)   (aggregate + p50/p95) │
     │                         │                                            │
     │                         ▼                                            │
     │   per-query rows ──► noise_gate / paired_bootstrap /                  │
     │                      warrants_default_change / strictly_above_floor   │
     │                         │                                            │
     │                         ▼                                            │
     │   one row list ──► bench/four-arm-delta.csv                           │
     │                ──► bench/anchor-verdict.json  (authoritative)         │
     │                ──► 27-VERDICT.md                                     │
     └──────────────────────────────────────────────────────────────────────┘

     personal track (checkpoint): user-approved corpus + real embedder
       sif eval --personal --min-heldout 101  ──► query set / adequacy / N
       runbook replays the same four arms on that query set
       absent corpus/embedder ──► "insufficient-evidence", defaults unchanged
```

### Recommended Project Structure

```
scripts/
└── four_arm_eval.py          # committed, pure helpers + argparse; ARTIFACT_PATH -> phase dir
tests/unit/scripts/
└── test_four_arm_eval.py     # pure-function + committed-track tests (no model, no network)
.planning/phases/27-evidence-gate-verdict/
├── bench/
│   ├── anchor-verdict.json   # authoritative, generated
│   └── four-arm-delta.csv    # generated from the same rows
├── 27-VERDICT.md             # generated/curated report
└── (plan/summary artifacts)
.planning/tmp/phase-27/       # gitignored scratch: scratch DBs, raw logs, adequacy output
```

### Pattern 1: Two-track evidence runbook

**What:** One runbook, two modes. `--track committed` is deterministic and CI-reproducible; `--track personal` consumes a user-approved corpus and real embedder and is the only route to `adopt`.
**When to use:** Always — D-01 locks the dual-track structure.
**Example:**
```bash
# Committed track: reproducible, no model, seconds
.venv/bin/python scripts/four_arm_eval.py --track committed

# Personal track: manual checkpoint (user corpus + embed extra)
sif eval --personal --min-heldout 101 --no-save --json
.venv/bin/python scripts/four_arm_eval.py --track personal \
  --saved-run ~/Library/Caches/sif/eval/eval-<fingerprint>-<ts>.json \
  --corpus /path/to/approved/corpus
```

### Pattern 2: Arm construction via `search_fn` closures

**What:** One hoisted `SearchPipeline` per arm; each evaluator call binds `SearchOptions` and a route. No `SearchOptions` shape change, no new protocol.
**When to use:** All arms, both tracks.
**Example:** see Code Examples.

### Pattern 3: Same-source artifact generation

**What:** Build one `rows` list; write JSON, CSV, and the Markdown report from it. The JSON is authoritative; the CSV and report never independently recompute.
**When to use:** `bench/anchor-verdict.json` + `bench/four-arm-delta.csv` + `27-VERDICT.md` (D-14).
**Example:** `scripts.chunk_sweep.build_sweep_artifact` + `write_committed_artifact` (`chunk_sweep.py:888`, `:951`), `harrier_eval.write_json` (`:521`).

### Anti-Patterns to Avoid

- **Computing means with `sum()` while the gate uses `math.fsum`:** `benchmark._mean` uses `sum`; `personal_bench._mean` uses `math.fsum`. Use `noise_gate`/`paired_bootstrap` for every gate mean and `math.fsum` for display aggregates, or the report and gate disagree on the 6th decimal.
- **Letting the committed track set the verdict:** at N=20 the `1/N` floor is 0.05; a 0.01 win can never be strict. Mark it `diagnostic_only`.
- **Promoting `hybrid+anchor` because it ranks first on tuning:** it is an ANC-04 diagnostic arm; the promotable pair is `anchor` vs `lex` (D-08).
- **Claiming the default arm equals B0:** B0 is `retrieval: bm25` (verified), not the hybrid default. Use `heldout_defaults.json` + contract facts instead.
- **Adding a `language` field to the frozen fixture:** rejected in D-02; it would move goldens/baselines.
- **Recomputing the CSV independently of the JSON:** D-14 requires same-source generation.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Per-query nDCG/Hit | new metric loop | `SearchEvaluator.evaluate_per_query` (`benchmark.py:547`) | Same `result_key`/`_grades_for`/`ndcg_at_k` path `report()` uses. |
| Aggregate nDCG/Hit/Recall@10 + p50/p95 | new aggregator | `SearchEvaluator.report(clock=...)` (`benchmark.py:627`) | `legacy_metrics["recall@10"]` is already the correct Recall@10. |
| Paired bootstrap + CI | `numpy`/`scipy` | `paired_bootstrap` (`personal_bench.py:1868`) | Seed-0, 10,000, house percentile; deterministic across machines. |
| The three-condition winner rule | new boolean logic | `noise_gate` (`:1904`) | Already encodes N floor, CI excluding 0, `round(mean,6) >= 0.01`, strict 1/N. |
| Strict noise-floor veto | raw `>` | `strictly_above_noise_floor` (`:609`) | Rounds both sides to 6 places (WR-06). |
| Tuning tie rule | raw subtraction | `rank_sweep` tie arithmetic (`benchmark.py:405`) / `warrants_default_change` (`:414`) | `round(best - value, 6) < EPSILON` makes 0.009999 a tie and 0.01 signal. |
| Deterministic fixture index | a second embedder | `tests.support.bench.build_bench_db` + `ConceptEmbedder` | The exact substrate `test_bench_snapshot.py` uses; reproduces the snapshot. |
| Anchor derivation | new table parser | `derive_rule_anchors` (`anchor.py:213`) | Frozen query-only rules; same table as Phase 25/26. |
| Cost metadata | new counters | `AnchorResolution` (`anchor.py:184`) + `last_anchor_resolution` | Rules backend reports `generator_calls=0`, `cache_hits=0`. |
| Group gates | new grouping | `group_noise_gates` / `leg_noise_gates` / `leg_language_noise_gates` (`personal_bench.py:1969`+) | Declared order, <10 suppression, absent = `n=0`. |
| Atomic sorted JSON + overwrite guard | `open().write` | `harrier_eval.write_json` (`:521`) + the `write_committed_artifact` pattern (`chunk_sweep.py:951`) | Temp-file replace; refuses a different decision/fingerprint. |
| Query synthesis + N widening | new sampler | `ensure_heldout` (`personal_bench.py:1118`) / `HeldoutFloorError` | Same instrument as `sif eval --personal`. |

**Key insight:** every arithmetic rule in the verdict is already shipped and tested. Phase 27's risk is not the math; it is picking the wrong substrate (committed vs personal) or letting a display mean disagree with the gate mean.

## Runtime State Inventory

> Omitted: Phase 27 is not a rename/refactor/migration phase. No stored data, service config, OS registration, secret key, or build artifact carries a string that changes. The only persisted additions are new phase-dir `bench/` artifacts (committed) and gitignored `.planning/tmp/phase-27/` scratch.

## Common Pitfalls

### Pitfall 1: Phase 25's +0.130203 is not reproducible by the shipped anchor route
**What goes wrong:** D-03 asks to confirm the injection matches Phase 25's +0.130203. The shipped Phase 26 route widens the FTS MATCH with OR alternatives and measures **+0.127246** (helped 6 / hurt 0) — verified this session on all 36 tuning queries. Phase 25 used RRF fusion of one BM25 probe per anchor (`spike-verdict.json`: `fusion: RRFFusion`, `probes: one BM25 probe per derived anchor`).
**Why it happens:** Phase 26 D-01 deliberately replaced multi-probe fusion with a single-leg OR expression so `anchor:` stays same-granularity as `lex:`.
**How to avoid:** Make the adequacy check assert *positive delta with helped > hurt* and record both numbers with the mechanism note. Do not assert equality to +0.130203.
**Warning signs:** a test pinned to `0.130203` fails on the shipped code; a reviewer reads the 0.003 difference as a regression.

### Pitfall 2: The committed track's `1/N = 0.05` makes 0.01 structurally impossible
**What goes wrong:** using the 20 held-out fixture queries as the verdict track yields `winner=False` forever.
**Why it happens:** `strictly_above_noise_floor` vetoes any `|mean delta| <= 1/N`; at N=20 the floor is 0.05, at N=36 it is 0.0278. A 0.01 delta only clears once N ≥ 101 (`min_heldout_for_epsilon_win=101`).
**How to avoid:** committed track = reproducible comparison (`diagnostic_only`); personal track N≥101 = verdict. Record `min_heldout_for_epsilon_win: 101` in the artifact.
**Warning signs:** an artifact that says `adopt` while `heldout_n: 20`.

### Pitfall 3: `total_relevant` must count `grade > 0`, not `len(grades)`
**What goes wrong:** `rival` queries carry a graded-0 neighbor (`rival/riv-010-a.md: 0`), so `len(grades)=3` but `total_relevant=2`. Dividing by 3 under-reports Recall@10.
**Why it happens:** the fixture uses a 0-3 scale where 0 is an explicitly judged rival.
**How to avoid:** `total_relevant = sum(1 for g in item.grades.values() if g > 0)` — exactly what `benchmark.py:609` and `:672` do. Prefer `report.legacy_metrics["recall@10"]`.
**Warning signs:** Recall@10 > 1.0 (wrong denominator smaller) or systematically low on `rival`.

### Pitfall 4: Float determinism — `sum` vs `math.fsum`
**What goes wrong:** `benchmark._mean` uses `sum`; `personal_bench._mean` uses `math.fsum` (documented Phase 17 regression: 100 × 0.01 averaged with `sum` on 3.10/3.11 gives `0.010000000000000007`). A runbook mean computed with `sum` can disagree with `noise_gate`'s `mean_delta` at the 6th decimal.
**Why it happens:** Python 3.12+ compensates float summation; 3.11 does not.
**How to avoid:** use `noise_gate`/`paired_bootstrap` for gate means; use `math.fsum` for any display mean; compare snapshots with `pytest.approx(abs=1e-9)`, never `==`.
**Warning signs:** tests pass locally on 3.12 and fail on 3.11; `round(x,6)` differs by one ULP.

### Pitfall 5: The frozen fixture has no `language` field — per-language is `insufficient`
**What goes wrong:** labelling `multilingual` as per-language evidence.
**Why it happens:** the fixture's four `category` values are a failure-mode axis, not a language axis; `queries.json` has `corpus_root`, `queries`, `relevance_key`, `version` and no `language` (verified).
**How to avoid:** committed track groups by `category`; per-language is `{status: "insufficient", reason: "fixture has no language field"}`. Personal track uses `SynthesizedQuery.language` + `--require-language`.
**Warning signs:** a per-language table with numbers on the committed track.

### Pitfall 6: B0 is a BM25-only saved run, not the hybrid default
**What goes wrong:** comparing the default hybrid arm to `bench/b0.json` and reporting a nonzero delta as drift.
**Why it happens:** B0 (`19-search-correctness/bench/b0.json`) has `retrieval: "bm25"`, `top_k: 10`, 100 synthesized queries, corpus fingerprint `8c006123784348d1`; it was the dedup no-drift check, not the default baseline.
**How to avoid:** D-13's default-arm proof = the hybrid arm's held-out metrics reproduce `tests/fixtures/bench/heldout_defaults.json` (`0.8120158986791898`, measured abs diff `0.0`) + `test_bench_snapshot.py` + the Phase 25 11-file manifest / `13 passed` contract tests + `git diff` review of the default branch.
**Warning signs:** a claim "default == B0" with a nonzero delta.

### Pitfall 7: Prefix reinterpretation on personal query text
**What goes wrong:** a synthesized title such as `vec: embedding notes` is routed as a `vec:` operator instead of literal text, aborting without an embedder or measuring the wrong route.
**Why it happens:** `SearchPipeline(parse_prefix=True)` strips known prefixes; `sif eval` constructs its pipeline with `parse_prefix=False` for exactly this reason (`eval.py:678-702`).
**How to avoid:** committed track may use prefixes (fixture queries are safe and it exercises the shipped routes); personal track uses `parse_prefix=False` + `default_search_type` per arm + explicit `derive_rule_anchors`. Verified equivalent on all 56 fixture queries (0 ranking diffs).
**Warning signs:** a personal run aborting on a title containing a colon.

### Pitfall 8: Cost metadata fiction
**What goes wrong:** reporting a 100% cache-hit rate for the rules backend because "nothing was generated".
**Why it happens:** the rules backend is a pure function and never touches `llm_cache` (`AnchorResolver.resolve`, `anchor.py:652-656`).
**How to avoid:** record `backend="rules"`, `generator_calls=0`, `cache_hits=0`, `fallback_reason=null`; put the LLM diagnostic arm in a separate block with its own calls/hits/fallback and exclude it from the verdict.
**Warning signs:** `cache_hit_rate: 1.0` on the main track.

### Pitfall 9: Artifact leaks personal paths or query text
**What goes wrong:** the committed JSON contains absolute paths, titles, or query strings from the personal corpus.
**Why it happens:** the runbook naturally holds `DocumentRecord.path` and query text.
**How to avoid:** follow `harrier_eval.build_artifact` — reduce corpus roots to basenames, store counts/fingerprints only, never query text or absolute paths; the personal block is aggregate-only.
**Warning signs:** an absolute path in `bench/anchor-verdict.json`.

### Pitfall 10: Corpus-scoped overwrite clobber
**What goes wrong:** a committed-fixture rerun overwrites the personal verdict (or vice versa).
**Why it happens:** a single `(decision, corpus_fingerprint)` guard cannot distinguish two tracks.
**How to avoid:** key the guard on `(decision, tracks.committed_fixture.fixture.sha256, tracks.personal_corpus.corpus.fingerprint, personal status)`; refuse a different identity without `--force` (Phase 24 WR-04 precedent).
**Warning signs:** a personal verdict silently replaced by a fixture run.

### Pitfall 11: Latency is not deterministic — do not gate on it
**What goes wrong:** CI asserts a p50/p95 value and flakes.
**Why it happens:** `measure_query_times` / `report(clock=...)` measures wall clock; the committed track's numbers are hardware-dependent.
**How to avoid:** the test asserts only that `p50_ms`/`p95_ms`/`cold_start_ms` are finite and ≥ 0; the report marks latency as a local observation with the environment block. Compare only same-arm-family latencies (anchor vs lex, both BM25).
**Warning signs:** a latency assertion in a test.

### Pitfall 12: `build_bench_db` calls `pytest.skip` outside a test
**What goes wrong:** running the runbook without sqlite-vec raises `_pytest.outcomes.Skipped` (a `BaseException`), producing a confusing traceback.
**Why it happens:** `tests/support/bench.py:125` calls `pytest.skip("sqlite-vec not available")`.
**How to avoid:** check `import sqlite_vec` first and exit with a clear message; document that the runbook needs the dev environment (same as the test suite).
**Warning signs:** `Skipped: sqlite-vec not available` from a script.

### Pitfall 13: Frozen-path pathspec now matches Phase 26's new test file
**What goes wrong:** `git diff --exit-code v1.2.5..HEAD -- src/sif/mcp/ tests/unit/mcp/` is non-empty because Phase 26 added `tests/unit/mcp/test_backend_anchor.py`; `pyproject.toml`/`uv.lock` also differ by the owner-approved 3.10 removal.
**Why it happens:** the Phase 25 freeze gate used a directory pathspec, not the 11-file manifest.
**How to avoid:** re-verify the **11-file manifest** (`shasum -a 256` START=END) and the two contract test files (`13 passed`), not the directory diff; record the 3.10 override as in `26-VERIFICATION.md`.
**Warning signs:** treating the Phase 26 test file as a contract breach.

### Pitfall 14: `26-REVIEW.md` INFO-1 guard semantics were corrected
**What goes wrong:** reading the Phase 26 vocabulary guard as "multi-word anchors are always dropped".
**Why it happens:** `26-REVIEW-DISPOSITION.md` (2026-11-30) corrected it: the guard judges the phrase as one phrase and keeps `machine learning` / `neural networks` / `deep learning` / `深度学习` on the 150-doc bench corpus; it drops only a phrase absent from the index.
**How to avoid:** read the corrected semantics; the behavior is pinned by `test_guard_judges_a_multi_word_anchor_as_one_phrase`.
**Warning signs:** a report claiming the guard always strips multi-word anchors.

## Code Examples

### Four-arm construction (committed track)

```python
# Source: verified in this session against src/sif/search/hybrid.py:241-394,
# src/sif/search/bm25.py:259-281, tests/unit/search/test_bench_snapshot.py:115-123.
from tests.support.bench import EMBEDDING_DIM, ConceptEmbedder, build_bench_db
from sif.core.models import SearchOptions
from sif.search.anchor import derive_rule_anchors
from sif.search.hybrid import SearchPipeline

conn = build_bench_db(corpus_root, ConceptEmbedder())
opts = SearchOptions(limit=10, include_content=False, include_highlights=False)

def arm_search(arm: str):
    if arm == "lex":
        pipeline = SearchPipeline(conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM)
        return lambda q: pipeline.search(f"lex:{q}", opts)
    if arm == "anchor":
        pipeline = SearchPipeline(conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM)
        return lambda q: pipeline.search(f"anchor:{q}", opts)
    if arm == "hybrid":
        pipeline = SearchPipeline(conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM)
        return lambda q: pipeline.search(q, opts)
    if arm == "hybrid+anchor":
        pipeline = SearchPipeline(conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM)
        return lambda q: pipeline.search(
            q,
            SearchOptions(
                limit=10, include_content=False, include_highlights=False,
                anchor_terms=derive_rule_anchors(q),
            ),
        )
    if arm == "vec+anchor":  # diagnostic: anchors are inert on the vector leg
        pipeline = SearchPipeline(conn, embedder=ConceptEmbedder(), embedding_dim=EMBEDDING_DIM)
        return lambda q: pipeline.search(f"vec:{q}", opts)
    raise ValueError(arm)
```

### Personal-track arm construction (literal mode, no prefix parsing)

```python
# Source: verified equivalent to the anchor: route on all 56 fixture queries.
# Mirrors sif eval's literal-mode pipeline (src/sif/cli/commands/eval.py:678-702).
pipeline = SearchPipeline(
    conn, embedder=embedder, embedding_dim=embedding_dim,
    default_search_type="bm25", parse_prefix=False,
)
search = lambda q: pipeline.search(
    q, SearchOptions(limit=10, include_content=False, include_highlights=False,
                     anchor_terms=derive_rule_anchors(q)),
)
```

### The gate (reuse, do not reimplement)

```python
# Source: src/sif/search/personal_bench.py:1904-1966.
from sif.search.personal_bench import noise_gate, paired_bootstrap, strictly_above_noise_floor
from sif.search.benchmark import warrants_default_change

baseline = [e.ndcg_at_10 for e in lex_evals]      # per-query, same order
candidate = [e.ndcg_at_10 for e in anchor_evals]  # paired one-to-one
gate = noise_gate(baseline, candidate)
# gate.winner is True only when:
#   n >= SUPPRESS_BELOW (10)
#   and (ci_low > 0 or ci_high < 0)
#   and round(mean_delta, 6) >= EPSILON (0.01)
#   and strictly_above_noise_floor(mean_delta, 1.0 / n)
```

### Recall@10 per query

```python
# Source: src/sif/search/benchmark.py:53-61, :672.
total_relevant = sum(1 for g in item.grades.values() if g > 0)
recall = recall_at_k(evaluation.grades, total_relevant, 10)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Phase 25 RRF multi-probe anchor arm | Phase 26 single-leg OR-alternative MATCH | 2026-11-28 | +0.130203 → +0.127246; same signal, different mechanism. |
| `anchor_terms` as an implied prepend | OR alternatives after the AND chain | Phase 26 | AND-prepend produced 0 results on 36/36 tuning queries. |
| Directory-pathspec freeze check | 11-file SHA-256 manifest + contract tests | Phase 25 validation, 2026-11-30 | Phase 26's new test file no longer reads as a breach. |
| `min_heldout` default 25 | `--min-heldout 101` for verdict runs | Phase 24 | Makes the 0.01 gate admissible (`1/N < 0.01`). |

**Deprecated/outdated:**
- The Phase 25 `spike_delta.py` RRF construction is a historical template, not the shipped arm.
- `26-REVIEW.md` INFO-1's "always dropped" wording is superseded by `26-REVIEW-DISPOSITION.md`.

## Measured Baseline (executed this session)

Substrate: `tests.support.bench.build_bench_db` + `ConceptEmbedder` (`EMBEDDING_DIM=32`), `SearchOptions(limit=10, include_content=False, include_highlights=False)`, fixture SHA-256 `90a3b0652abe8cfb4d4017d8ea52b5745da5595f8e305d821703570820fefced`.

| Split | N | lex | anchor | hybrid | hybrid+anchor | vec+anchor | anchor−lex | 1/N |
|-------|---|-----|--------|--------|---------------|------------|------------|-----|
| tuning | 36 | 0.750000 | 0.877246 | 0.865513 | 0.912221 | 0.769967 | **+0.127246** (helped 6 / hurt 0) | 0.027778 |
| heldout | 20 | 0.750000 | 0.791700 | 0.812016 | 0.848562 | 0.664290 | +0.041700 (helped 1 / hurt 0) | 0.050000 |

| Gate (held-out, main pair) | Value |
|---|---|
| n | 20 |
| mean_delta | +0.04169955 |
| 95% CI | [0.0, +0.12509865] (includes 0) |
| helped / hurt / unchanged | 1 / 0 / 19 |
| noise_floor | 0.05 |
| winner | **False** |
| sufficient | True |

| Diagnostic | tuning | heldout |
|---|---|---|
| gain lex→anchor | +0.127246 | +0.041700 |
| gain hybrid→hybrid+anchor | +0.046708 | +0.036546 |
| gap hybrid+anchor − vec+anchor | +0.142254 | +0.184272 |

| Default proof | Value |
|---|---|
| hybrid arm held-out nDCG@10 (`report`) | `0.8120158986791898` |
| `heldout_defaults.json` held-out nDCG@10 | `0.8120158986791898` |
| abs diff | `0.0` |
| anchor resolution (rules) | `terms=["specification","standard"]`, `backend="rules"`, `generator_calls=0`, `cache_hits=0`, `fallback_reason=None` |
| anchor-route vs literal-bm25+anchor_terms equivalence | 0 of 56 queries differ |

These values are reproducible on the current tree and are the right assertions for the Wave 0 tests.

## Recommended Plan Decomposition (waves)

Dependency ordering: `Wave 1 → Wave 2 → Wave 4` and `Wave 1 → Wave 3 → Wave 4`. Wave 2 and
Wave 3 are independent of each other; Wave 4 consumes whichever verdict Wave 2/3 produced.

| Wave | Plan | Scope | Depends on | Verification |
|------|------|-------|------------|--------------|
| 1 | 27-01 — Evidence instrument core | `scripts/four_arm_eval.py`: constants (`EVAL_K=10`, `BOOTSTRAP_RESAMPLES=10_000`, `SEED=0`, `SUPPRESS_BELOW=10`, `MIN_HELDOUT=101`, `ARTIFACT_PATH`), arm construction (`committed` prefixes + `literal` mode), `evaluate_four_arms`, `per_query_rows`, `rank_arms` (strict tie), `main_pair_gate`, `secondary_gate`, `gain_gap`, `cost_summary`, `build_artifact`, `write_committed_artifact`, `write_csv`, `write_report`. Plus `tests/unit/scripts/test_four_arm_eval.py` (the 12 Wave 0 tests). **No `src/sif` change.** | — | Quick run command green; fixture SHA-256 unchanged. |
| 2 | 27-02 — Committed-track evidence | Tuning adequacy preflight (expect +0.127246 helped 6/hurt 0; record Phase 25 +0.130203 as mechanism reference), four-arm run, held-out gate (`winner=False`, N=20, floor 0.05), tuning ranking (record `hybrid+anchor` first but `anchor` is the promotable candidate), default-arm snapshot reproduction (abs `0.0`), cost metadata (`rules`, 0/0), gain gap. Emit the committed block of `bench/anchor-verdict.json`, `bench/four-arm-delta.csv`, `27-VERDICT.md` (draft). | Wave 1 | Artifact/CSV same-source test; snapshot test; deterministic rerun SHA-256. |
| 3 | 27-03 — Personal-track runbook (conditional checkpoint) | Add `--track personal --saved-run <path> --corpus <root>`; replay the `sif eval --personal --min-heldout 101` saved run (or call `ensure_heldout` with the same args); `require_matching_corpus`; four arms in literal mode; per-leg × per-language gates; real cost metadata; adequacy block. **Checkpoint:** user supplies corpus + embedder. If absent, write `evidence_status: "insufficient"` and keep-default. | Wave 1 | Pure-function tests with stub records; `test_absent_personal_corpus_is_insufficient`; manual-only row in `27-VALIDATION.md`. |
| 4 | 27-04 — Verdict + documentation + gate | Finalize `decision` (personal winner → `adopt` + recommendation, defaults unchanged; otherwise `keep-default`), update `bench/anchor-verdict.json`, `27-VERDICT.md`, add the `docs/benchmarking.md` section (four-arm table, gate, limitations, paper-numbers-not-transferable, LFM licence), add the PROJECT.md Key Decision, record `min_heldout_for_epsilon_win=101` and `defaults_changed: false`. | Waves 2, 3 | `pytest tests/test_docs.py`; `make docs-generate` zero diff; full suite + ruff/format/ty; MCP `13 passed`; 11-file manifest. |

Anti-scope for the plan: no `SearchOptions` change, no MCP field, no new dependency, no default
value change, no fixture edit, no `src/sif` code unless the planner consciously accepts the 90%
coverage gate.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The fifth diagnostic arm is the literal `vec:` route with `anchor_terms` (anchors inert), and `gain gap = nDCG(hybrid+anchor) − nDCG(vec+anchor)`. The alternative reading is `hybrid+anchor` itself, which is not a distinct arm. | Summary / Architecture Patterns | The report's "gain gap" column could be computed against the wrong baseline. Recommendation below gives both numbers and lets the planner pin one. |
| A2 | The personal track can only run with a user-supplied corpus and a real embedder, both absent in this environment. | Summary / Environment Availability | If assumed runnable in CI, the plan schedules an impossible task. |
| A3 | The default-arm byte-identical proof uses `heldout_defaults.json` + `test_bench_snapshot.py` + Phase 25 contract facts, **not** B0 (which is BM25-only). | Pitfall 6 | A B0 comparison would show a nonzero delta and be misread as drift. |
| A4 | The tuning adequacy check targets a positive `anchor−lex` delta with helped>hurt (≈+0.127246), not exact equality to Phase 25's +0.130203. | Pitfall 1 | A test pinned to +0.130203 fails on shipped code. |
| A5 | The verdict decision literal for missing evidence is `keep-default` with `evidence_status: "insufficient"`, keeping EVL-05's two-value wording; an alternative is a third `insufficient-evidence` literal (Phase 23 precedent). | Open Questions | Artifact wording differs from the planner's expectation; defaults never change either way. |
| A6 | Latency is recorded as a local observation and never asserted in CI. | Pitfall 11 | Flaky CI or a false performance claim. |
| A7 | The runbook lives in `scripts/` and its tests in `tests/unit/scripts/`, outside the `--cov=src/sif` gate. | Architecture Patterns | If placed in `src/sif`, the 90% coverage gate and docs/test exposure apply. |

**If this table is empty:** n/a — A1–A7 need planner confirmation (A1, A5 are decisions; A2–A4, A6–A7 are plan constraints).

## Open Questions (RESOLVED)

All five questions are closed by the written PLAN.md files (planner revision, 2026-11-30). Each question keeps its original text; the **RESOLVED** bullet under it names where the decision lives.

1. **Which reading of `vec:`+anchor is authoritative (A1)?**
   - What we know: the literal `vec:` route ignores `anchor_terms` (vector leg only), so `vec+anchor == vec`; the parenthetical in D-06 describes "vector leg + anchor-enhanced BM25 leg", which is `hybrid+anchor`.
   - What's unclear: whether "gain gap relative to hybrid+anchor" means `hybrid+anchor − vec+anchor` (marginal BM25-anchor leg) or `hybrid+anchor − hybrid` (anchor's marginal gain inside hybrid).
   - Recommendation: report **both** and pin the primary as `hybrid+anchor − vec+anchor`, with a note that `vec+anchor` is inert by ANC-02.
   - **RESOLVED** — A-27-1 in `27-01-PLAN.md`: the primary gain gap is `mean nDCG@10(hybrid+anchor) − mean nDCG@10(vec+anchor)`; the relative difference, that pair's `noise_gate`, and the `hybrid → hybrid+anchor` increment are reported alongside it, with the note that `vec+anchor` is inert by ANC-02. Implemented by 27-01 Task 2 (`diagnostics.vec_anchor_gain_gap`).

2. **Does the personal track consume a saved run or re-synthesize?**
   - What we know: `sif eval --personal --min-heldout 101` produces a saved run (`SavedRun` with query/split/leg/language/target), and `require_matching_corpus` guards it.
   - What's unclear: whether to replay the saved run (stronger pairing contract) or call `ensure_heldout` directly (fewer moving parts).
   - Recommendation: replay the saved run for the four arms; it is the Phase 18 pairing contract and avoids a second query set.
   - **RESOLVED** — A-27-6 in `27-03-PLAN.md`: the personal track replays the saved run written by `sif eval --personal --all --min-heldout 101 --json`, without `--no-save` (the example command at line 244 of this file carries `--no-save`, which would write no saved run for `--saved-run` to replay; the plan does not follow that part). `replay_personal_track` and `run_personal_track` implement it in 27-03 Task 1 and Task 2.

3. **Third decision literal or `keep-default` + `evidence_status`?**
   - What we know: EVL-05 says "否则记录 `keep-default`"; Phase 23 used `insufficient-evidence`.
   - What's unclear: which shape best satisfies both.
   - Recommendation: `decision ∈ {adopt, keep-default}` plus `evidence_status ∈ {sufficient, insufficient}` and `reasons[]`; this never contradicts EVL-05 and still names insufficiency.
   - **RESOLVED** — A-27-4 in `27-03-PLAN.md`: `decision` keeps EVL-05's two literals (`adopt` / `keep-default`), `evidence_status` carries `sufficient` / `insufficient`, and `reasons[]` names each unmet condition; no third decision literal is introduced. Implemented by 27-03 Task 2.

4. **Where does the verdict decision function live?**
   - What we know: `embedder_verdict` / `tuning_verdict` are product-path pure functions with tests; D-07 forbids a new evaluation abstraction.
   - What's unclear: whether a ~20-line `decide_anchor_default` belongs in `src/sif/search/` for durable tests or in `scripts/`.
   - Recommendation: `scripts/` (zero coverage/MCP/docs exposure); if moved to `src/sif`, it must ship with ≥90% coverage tests.
   - **RESOLVED** — `decide_anchor_default` lives in `scripts/four_arm_eval.py` (27-01-PLAN.md, Task 1 action step 7; the personal-track branches are completed in 27-03 Task 2), per D-07: no evaluation code enters `src/sif`, so the coverage, MCP and docs gates are untouched. The recommendation was adopted as written, so it needed no separate planner assumption.

5. **Is a real embedder available for the personal run?**
   - What we know: `.venv` has no `torch`; the model cache is empty; the Phase 24 corpus path is absent.
   - What's unclear: whether the user will supply both.
   - Recommendation: treat as a checkpoint; record `insufficient-evidence` if absent.
   - **RESOLVED** — A-27-7 in `27-04-PLAN.md` records the measured facts (`.venv` has no torch or sentence-transformers, the model cache is empty, the Phase 24 corpus path is gone), so the personal run is a `gate=blocking-human` checkpoint in 27-04 Task 1. When the operator supplies nothing, 27-04 Task 2 takes the scripted `--insufficient-reason` path built in 27-03 Task 2, and the artifact records `decision: keep-default` with `evidence_status: insufficient` (A-27-4) rather than a separate `insufficient-evidence` literal.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | all | ✓ | 3.12.8 | — |
| pytest | all tests | ✓ | 9.0.3 | — |
| pytest-cov | coverage gate | ✓ | 7.1.0 (locked) | `--no-cov` for targeted runs |
| sqlite-vec (`sqlite_vec`) | committed hybrid arm | ✓ | import OK | none — committed hybrid needs it |
| ruff | lint | ✓ | 0.15.9 (system) / 0.15.10 (`.venv`) | — |
| ty | type check | ✓ (`.venv`) | 0.0.97 | — |
| git | freeze proof | ✓ | 2.54.0 | — |
| shasum | manifest | ✓ | 6.04 | — |
| uv | lock/env | ✓ | 0.9.26 | — |
| `torch` (`.[embed]`) | personal-track hybrid arms | ✗ | — | BM25-only cannot provide hybrid arms; use the committed track |
| User-approved personal corpus | personal track | ✗ | — | record `insufficient-evidence`, deliver `keep-default` |
| Embedding model cache | personal track | ✗ (empty) | — | same as above; a download needs network |
| graphify graph | graph context | ✗ | — | not needed |

**Missing dependencies with no fallback:**
- sqlite-vec (blocking for the committed hybrid arm; present here).
- A user-approved personal corpus + a working embedder (blocking for `adopt`; `keep-default` remains a valid delivery).

**Missing dependencies with fallback:**
- `torch` / model cache → use `ConceptEmbedder` for the committed track; personal track deferred to a checkpoint.

## Validation Architecture

> `workflow.nyquist_validation` is `true` in `.planning/config.json` (key absent = enabled). This section is consumed to create `27-VALIDATION.md`.

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.0.3 + pytest-cov 7.1.0 |
| Config file | `pyproject.toml` → `[tool.pytest.ini_options]` (`addopts = --cov=src/sif ...`), `[tool.coverage.report] fail_under = 90` |
| Quick run command | `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py tests/unit/search/test_bench_snapshot.py -q --no-cov` |
| Full suite command | `.venv/bin/python -m pytest -q` (or `make test`; note `.venv` lacks torch, so use the pytest fallback) |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| EVL-01 | Four arms evaluate the frozen fixture; fixture never written | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_committed_four_arms_evaluate_on_frozen_fixture -q --no-cov` | ❌ Wave 0 |
| EVL-01 | `anchor:` route ≡ literal `bm25` + `anchor_terms` (personal-track safety) | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_anchor_route_equals_literal_anchor_terms -q --no-cov` | ❌ Wave 0 |
| EVL-02 | `Recall@10` uses `total_relevant = count(grade>0)`; `rival` 0-grades excluded | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_recall_at_10_uses_positive_grade_denominator -q --no-cov` | ❌ Wave 0 (metric itself covered in `test_benchmark_metrics.py`) |
| EVL-02 | Diagnostic `vec:`+anchor gap is computed and marked `diagnostic` | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_diagnostic_arm_gain_gap -q --no-cov` | ❌ Wave 0 |
| EVL-03 | `noise_gate` returns the three-condition winner; committed held-out is not a winner | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_committed_heldout_gate_is_structurally_unadmissible -q --no-cov` | ❌ Wave 0 (gate itself covered in `test_personal_bench.py`) |
| EVL-03 | Seed-0 bootstrap is deterministic | unit | `pytest tests/unit/search/test_personal_bench.py -q --no-cov` | ✅ existing |
| EVL-04 | Per-category rows on committed; per-language `insufficient`; costs zero on rules | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_per_language_is_insufficient_and_costs_are_zero -q --no-cov` | ❌ Wave 0 |
| EVL-04 | Latency fields present and non-negative; no exact-value assertion | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_latency_fields_are_present_and_non_negative -q --no-cov` | ❌ Wave 0 |
| EVL-05 | Tuning tie rule: 0.009999 is a tie, 0.01 is not | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_tuning_rank_tie_rule_is_strict_at_epsilon -q --no-cov` | ❌ Wave 0 |
| EVL-05 | Default hybrid arm reproduces `heldout_defaults.json` | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_default_hybrid_arm_reproduces_snapshot -q --no-cov` | ✅ related `test_bench_snapshot.py` |
| EVL-05 | Artifact schema + same-source CSV + `min_heldout_for_epsilon_win: 101` | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_artifact_and_csv_are_same_source -q --no-cov` | ❌ Wave 0 |
| EVL-05 | Overwrite guard refuses a different personal-track fingerprint | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_overwrite_guard_refuses_different_track -q --no-cov` | ❌ Wave 0 |
| EVL-05 | Absent personal corpus → `insufficient-evidence`, no fabricated verdict | unit | `pytest tests/unit/scripts/test_four_arm_eval.py::test_absent_personal_corpus_is_insufficient -q --no-cov` | ❌ Wave 0 |
| CTR (inherited) | MCP/wire/packaging contract unchanged | unit | `pytest tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py -q --no-cov` | ✅ existing (`13 passed`) |
| CTR (inherited) | Default path imports no anchor module; default MATCH byte-identical | unit | `pytest tests/unit/search/test_anchor_injection.py -q --no-cov` | ✅ existing |
| Docs | `docs/benchmarking.md` code blocks valid; `make docs-generate` zero diff | unit/CLI | `pytest tests/test_docs.py -q --no-cov`; `make docs-generate && git diff --exit-code docs/cli-reference.md docs/configuration.md` | ✅ existing |

### Sampling Rate

- **Per task commit:** quick run command above (`--no-cov`, < 60 s).
- **Per wave merge:** `.venv/bin/python -m pytest -q` (full suite; expect ~3,380 passed / 1 skipped, coverage ≥ 90%).
- **Phase gate:** full suite green + `ruff check src tests` + `ruff format --check src tests` + `ruff check scripts tests` + `ruff format --check scripts tests` + `ty check src/sif` + `make docs-generate` zero diff.

### Wave 0 Gaps

- [ ] `tests/unit/scripts/test_four_arm_eval.py` — the 12 tests above (EVL-01..05).
- [ ] `tests/unit/scripts/__init__.py` already exists; reuse the spec-loading pattern from `test_chunk_sweep.py` (`_load_module`).
- [ ] No shared fixture needed: `build_bench_db` + `ConceptEmbedder` are the substrate; the fixture is the frozen pack.
- [ ] Framework install: none — pytest/sqlite-vec present.

**Manual-only verifications (record in `27-VALIDATION.md`):**
- The personal-corpus run (`sif eval --personal --min-heldout 101` + four arms) needs a user-approved corpus and a real embedder; absence is the `insufficient-evidence` path, not a test failure.
- The committed artifact generation is deterministic; a rerun must produce byte-identical JSON/CSV (assert via SHA-256 in the task verify, not a pytest test).

## Security Domain

`security_enforcement` is absent from `.planning/config.json` → treat as enabled.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No auth surface added. |
| V3 Session Management | no | No sessions. |
| V4 Access Control | no | No access-controlled resources. |
| V5 Input Validation | yes | Fixture/JSON parsing already validated by `SearchEvaluator._validate_fixture`; saved-run parsing by `validate_saved_run`; runbook paths guarded by an `_inside(scratch_root)` check (Phase 25 precedent). |
| V6 Cryptography | yes (hash identity only) | SHA-256 via `hashlib` for fixture/script/corpus identity; never hand-rolled crypto. |
| V7 Logging | yes | Query text and absolute paths must not enter the committed artifact; logs to stderr. |
| V9 Communications | yes (none) | Rules backend makes no network call; the LLM diagnostic arm is opt-in and must warn on egress (`_warn_egress_once`). |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Path traversal via `--out` / `--db` / `--scratch-root` | Tampering | Resolve and refuse the project root, home, or outside the scratch root (Phase 25 `_inside`, Phase 23 `assert_within_scratch`). |
| Committed artifact leaks personal corpus paths/query text | Information Disclosure | Aggregate-only personal block; basenames only; no query text; `harness_eval.build_artifact` precedent. |
| Untrusted saved-run JSON | Tampering / DoS | `validate_saved_run` (size cap, field types, forbidden content/snippet); never trust the saved fingerprint for the current corpus (`require_matching_corpus`). |
| Query text egress via the LLM arm | Information Disclosure | Rules backend default; LLM arm opt-in, separate block, `_warn_egress_once`; excluded from the verdict. |
| Fixture mutation as evidence | Tampering | Assert the frozen fixture SHA-256 (`90a3b065…`) before and after; write only under the phase dir. |
| Artifact overwrite by a different run | Tampering | Corpus-scoped overwrite guard with `--force`. |

## Sources

### Primary (HIGH confidence)
- `src/sif/search/benchmark.py` — `recall_at_k:53`, `ndcg_at_k:86`, `hit_at_k:99`, `percentile:104`, `measure_query_times:115`, `rank_sweep:381`, `warrants_default_change:414`, `SearchEvaluator:430`, `evaluate_per_query:547`, `report:627`, `_mean:36`, `CATEGORIES:21`, `SPLITS:22`, `EPSILON:33`.
- `src/sif/search/personal_bench.py` — `BOOTSTRAP_RESAMPLES:85`, `SUPPRESS_BELOW:64`, `strictly_above_noise_floor:609`, `paired_bootstrap:1868`, `noise_gate:1904`, `GateResult:375`, `BootstrapResult:359`, `group_noise_gates:1969`, `leg_noise_gates:2015`, `language_noise_gates:2051`, `leg_language_noise_gates:2088`, `ensure_heldout:1118`, `evaluate_known_items:1260`, `require_matching_corpus:2184`.
- `src/sif/search/anchor.py` — `AnchorResolution:184-199` (`terms/backend/generator_calls/cache_hits/fallback_reason`), `derive_rule_anchors:213`, `AnchorResolver:616`, `resolve:644`.
- `src/sif/core/models.py` — `SearchType:84`, `ANCHOR = "anchor":92`, `SearchResult:296`, `SearchOptions:349`, `anchor_terms: list[str] | None = None:393`.
- `src/sif/search/hybrid.py` — `PREFIX_ROUTES:43-48`, `HybridSearcher:83`, `SearchPipeline:241`, `search:334`, `_resolve_anchor:559`.
- `src/sif/search/bm25.py` — `_build_fts_query:259`, OR alternative `:281`.
- `src/sif/cli/commands/eval.py` — `_search_fn:678-702` (literal mode), `--min-heldout:1017-1027` (range 25–500).
- `src/sif/cli/commands/bench.py` — `_tuning_evaluator:325`, `_measure_state:298`.
- `tests/support/bench.py` — `ConceptEmbedder:42`, `build_bench_db:100`, `EMBEDDING_DIM:29`.
- `tests/unit/search/test_bench_snapshot.py` — `_measure_heldout:115`, `TestHeldoutSnapshotReproduction:235`, `pytest.approx(abs=1e-9):252`.
- `tests/unit/search/test_hybrid.py:1049` / `:1070` — `anchor_terms` touches only the BM25 leg and reaches it in hybrid mode.
- `tests/unit/search/test_anchor_injection.py:145` / `:158` — OR MATCH shape; injected terms bypass the resolver.
- `tests/fixtures/bench/queries.json` — 56 queries (tuning 36 / heldout 20; keyword/synonym/multilingual/rival 14 each), `relevance_key: "path"`, no `language`; SHA-256 `90a3b0652abe8cfb4d4017d8ea52b5745da5595f8e305d821703570820fefced`.
- `tests/fixtures/bench/heldout_defaults.json` — held-out nDCG@10 `0.8120158986791898`, Hit@10 `0.85`, per-category.
- `docs/benchmarking.md` — held-out/per-category evidence style, personal-bench and gate rules, commands section.
- `docs/search-algorithms.md:349-356` — `LFM Open License v1.0` §5 wording to reuse.
- `scripts/harrier_eval.py` — `ARTIFACT_PATH:40`, `preflight_adequacy:693`, `build_artifact:926`, `write_json:521`, `write_committed_artifact:1001`.
- `scripts/chunk_sweep.py` — `ARTIFACT_PATH:57`, `write_committed_artifact:951`.
- `scripts/breadcrumb_eval.py` — `ARTIFACT_PATH:60`.
- `.planning/phases/25-contract-freeze-feasibility-spike/bench/spike-verdict.json` — Phase 25 RRF mechanism, +0.130203.
- `.planning/phases/26-anchor-arm-deterministic-cache/26-RESEARCH.md:79,143,399-400` — OR injection +0.127246, helped 6 / hurt 0.
- `.planning/phases/25-contract-freeze-feasibility-spike/25-VALIDATION.md` — audit findings (pathspec, living state, key path).
- `.planning/milestones/v1.2-phases/19-search-correctness/bench/b0.json` — `retrieval: "bm25"`, 100 queries, fingerprint `8c006123784348d1`.
- `.planning/milestones/v1.2-phases/23-harrier-gated-evaluation/bench/harrier-verdict.json` — artifact envelope shape.
- `.planning/config.json` — `nyquist_validation: true`, `commit_docs: true`.
- This session's executed probe (see Measured Baseline).

### Secondary (MEDIUM confidence)
- `27-DISCUSSION-LOG.md` — the 14 recommended-option answers (Q5/Q6/Q8/Q9/Q10/Q11/Q13/Q14).

### Tertiary (LOW confidence)
- None — no web search was needed; the phase is entirely in-repo.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — verified imports/versions and the exact reusable APIs in-repo; no new dependencies.
- Architecture: HIGH — the four-arm harness was executed end-to-end on the frozen fixture; the anchor-route/literal equivalence was verified on all 56 queries; the snapshot reproduces exactly.
- Pitfalls: HIGH — the two mechanism numbers (+0.130203 vs +0.127246), the N=20 floor, the B0 BM25-only fact, and the `total_relevant` denominator were all observed directly.
- Personal track: MEDIUM — the corpus and embedder are absent, so the plan depends on a user checkpoint.

**Research date:** 2026-11-30
**Valid until:** 2027-01-15 (stable in-repo contract; re-check if Phase 26 semantics or the fixture change).
</content>
