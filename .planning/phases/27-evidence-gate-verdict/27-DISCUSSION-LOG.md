# Phase 27: Evidence Gate & Verdict - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-30
**Phase:** 27-Evidence Gate & Verdict
**Areas discussed:** Held-out 语料与 N, 四臂与锚点后端口径, Verdict 门禁细节, adopt 的交付语义

---

## 选择要讨论的灰色区域

| Option | Description | Selected |
|--------|-------------|----------|
| Held-out 语料与 N | 用已提交的 56 条 fixture（heldout N=20 → 1/N=0.05，0.01 胜出结构上不可能）还是 sif eval --personal 加宽到 N≥101？per-leg × per-language 从哪来？ | ✓ |
| 四臂与锚点后端口径 | verdict 评测哪种锚点（零模型规则基线 vs opt-in LLM 生成器）？EVL-04 成本列怎么报？vec:+anchor gain gap 是否作第五诊断臂？search_fn 注入接口形状。 | ✓ |
| Verdict 门禁细节 | 主对比对是 anchor vs lex 还是 hybrid+anchor vs hybrid？是否叠加严格 1/N 否决？「tuning 排名」具体要求？ | ✓ |
| adopt 的交付语义 | 胜出时 v1.3 是否真的翻默认（与 ANC-F1/F3 推迟 v1.4 有张力），还是只记录证据＋建议？keep-default 默认逐字节一致如何证明？ | ✓ |

**User's choice:** 四块全部选中。
**Notes:** 用户沿用 Phase 25/26 的中文讨论惯例；14 题全部选择推荐项，未提出新能力请求。

---

## Held-out 语料与 N

### Q1. verdict 的 held-out 证据用哪条语料轨？

| Option | Description | Selected |
|--------|-------------|----------|
| 双轨（推荐） | committed 56 条 graded fixture 作可复现四臂 search_fn 注入对比（CI 可重跑、与 Phase 25 spike 同构）；另跑 sif eval --personal --min-heldout 101 在用户批准语料加宽到 N≥101 作 0.01 门禁真正 admissible 的 verdict 轨。两轨都跑同样四臂，记 min_heldout_for_epsilon_win=101。 | ✓ |
| 仅 committed fixture | 只用 56 条（heldout N=20），明确记 1/N=0.05 与 min_heldout=101，verdict 结构性锁死 keep-default（insufficient），不碰个人语料。最省事但假设不可证伪。 | |
| 仅加宽个人语料 | 只用 sif eval --personal 加宽到 N≥101 的真实语料做门禁，放弃 committed fixture 逐字节可复现对比。真实但需用户批准语料、CI 无法重跑。 | |

**User's choice:** 双轨（推荐）。
**Notes:** 勘察事实：fixture 只有 tuning 36 / heldout 20，1/20=0.05 噪声地板使 0.01 胜出结构性不可能；Phase 23 `min_heldout_for_epsilon_win=101`、Phase 24 `--min-heldout 101` 实测 N=194。

### Q2. EVL-04 的 per-leg × per-language 从哪里取？

| Option | Description | Selected |
|--------|-------------|----------|
| 分轨取、缺失记不足（推荐） | committed 轨用现有 category 作 per-leg 分组；per-language 只在 personal-eval 轨用 Phase 23/24 语言感知检测与 --require-language；不给冻结 fixture 加 language 字段；缺席组合记 insufficient，绝不伪造。 | ✓ |
| 给 fixture 加语言标注 | 直接给 queries.json 每条加 language 并回填，让 committed 轨也能出 per-leg × per-language。改动冻结 fixture，可能影响既有排名 goldens 与 Phase 25 配对口径。 | |
| 只用 category 顶替 | 把 category 当 language 维度报，不引入第二条轨。最简，但 multilingual 类别不等于 per-language，证据语义偏弱。 | |

**User's choice:** 分轨取、缺失记不足（推荐）。
**Notes:** fixture 无 `language` 字段；Phase 23 absent-evidence 惯例（缺席组合 sufficient=false、无 winner）。

### Q3. 四臂正式跑前要不要先复现 Phase 25 的 lex→anchor tuning 方向作 adequacy 前置检查？

| Option | Description | Selected |
|--------|-------------|----------|
| 要（推荐） | 先用 tuning split 重跑 lex→anchor 配对 delta，确认 search_fn 注入与 +0.130203 口径一致再花四臂预算；纯本地零模型、不读 heldout、不判胜负（Phase 23 adequacy preflight 先例）。 | ✓ |
| 不要 | 直接跑四臂正式评测，不单独做 spike 复现；靠最终报告里的 anchor vs lex 列间接体现。 | |

**User's choice:** 要（推荐）。
**Notes:** 沿用 Phase 23 adequacy preflight 在花 embed 预算前先验证仪器口径。

---

## 四臂与锚点后端口径

### Q4. verdict 评测的 anchor 用哪种后端口径？

| Option | Description | Selected |
|--------|-------------|----------|
| 零模型规则锚点为主（推荐） | 主 verdict 用零模型规则锚点基线（与 Phase 25 +0.130203 同源、可复现、CI 可重跑、与 PROJECT.md 默认基线一致）；LLM 生成器只作可选诊断臂，单独标注不进 adopt 判定。 | ✓ |
| LLM 生成器为主 | 主 verdict 用 opt-in 本地 GGUF / OpenAI-compatible 生成器。需用户自备 LFM3 GGUF（主 pin 0.3.35 无法加载 lfm3），不可在 CI 复现，与默认基线不对齐。 | |
| 两者都进 adopt 判定 | 规则锚点与 LLM 生成器各跑一遍四臂，任一胜出即可讨论 adopt。证据更强但成本翻倍、结论口径变复杂。 | |

**User's choice:** 零模型规则锚点为主（推荐）。
**Notes:** `SearchOptions.anchor_terms` 是唯一注入点；`ANCHOR` 纯 BM25 腿；`rules` 后端零模型不触碰 llm_cache。

### Q5. EVL-04 的 generator_calls / cache_hit_rate 在零模型规则锚点轨怎么报？

| Option | Description | Selected |
|--------|-------------|----------|
| 如实记零＋诊断臂单列（推荐） | 规则锚点轨记 generator_calls=0、cache_hits=0、backend='rules'（与 D-11/D-12 一致），不伪造命中率；LLM 诊断臂单独报调用数 / 命中率 / fallback_reason。避免把「零调用」误写成 100% 命中。 | ✓ |
| 规则锚点视为命中 | 把规则锚点的确定性派生算作缓存命中，报高命中率。与 Phase 26「规则锚点不缓存」实现语义冲突。 | |

**User's choice:** 如实记零＋诊断臂单列（推荐）。
**Notes:** `AnchorResolution` 带 `generator_calls` / `cache_hits` / `fallback_reason` / `backend` 运行级元数据。

### Q6. ROADMAP SC1 点名的 vec: + anchor 诊断臂 gain gap 怎么落地？

| Option | Description | Selected |
|--------|-------------|----------|
| 第五诊断臂＋gain gap（推荐） | 四臂之外加一个 vec:+anchor 诊断臂（向量腿 + 锚点增强 BM25 腿的 hybrid 变体），报告它相对 hybrid+anchor 的 gain gap；只作诊断、不进 adopt 门禁、不新增 CLI 面（靠 search_fn/SearchOptions 注入）。 | ✓ |
| 只从四臂推算 | 不跑额外臂，用 hybrid+anchor 与 anchor/vec 的列推算 gap。最省预算，但 gain gap 非直接实测。 | |

**User's choice:** 第五诊断臂＋gain gap（推荐）。
**Notes:** SC1 字面要求「报告 gain gap」，直接实测比推算诚实。

### Q7. search_fn 注入接口形状怎么定？（EVL-01 字面要求）

| Option | Description | Selected |
|--------|-------------|----------|
| 复用现有类型（推荐） | search_fn: (query, SearchOptions) -> list[SearchResult]；四臂由同一 evaluator 对同一 query 集构造不同 SearchOptions/前缀，复用 SearchEvaluator + ndcg_at_k + 新 recall_at_k，不改 SearchOptions 形状、不动 MCP 契约。 | ✓ |
| 新建评测专用抽象层 | 为四臂定义独立 ArmSpec / ArmRunner dataclass 与协议层，与产品 SearchOptions 解耦。更清晰但新增一层需维护的抽象。 | |

**User's choice:** 复用现有类型（推荐）。
**Notes:** 避免改 `SearchOptions`（CLI/MCP/pipeline 共享 dataclass）与冻结契约面。

---

## Verdict 门禁细节

### Q8. adopt 门禁的主配对对比是哪一对？

| Option | Description | Selected |
|--------|-------------|----------|
| anchor vs lex（推荐） | 主配对 = anchor（纯 BM25 锚点臂）vs lex，与 Phase 25 spike lex→anchor +0.130203 同构、与「anchor 增强 BM25」论文主张一致；hybrid+anchor vs hybrid 作次级配对，vec:+anchor 只诊断。 | ✓ |
| hybrid+anchor vs hybrid | 主配对 = 诊断臂 hybrid+anchor vs hybrid（默认 hybrid 检索）。贴 SC「四臂」口径，但 ANC-04 锁定 hybrid+anchor 只是诊断臂、默认关闭，升它等价于改默认 RRF 的 BM25 腿（与范围边界冲突）。 | |
| 逐臂对默认基线 | 每个候选臂都对当前默认（hybrid）算 paired delta，取最优者判 adopt。覆盖全但不区分诊断臂与候选臂，verdict 语义易混。 | |

**User's choice:** anchor vs lex（推荐）。
**Notes:** `warrants_default_change` 只认 held-out nDCG；主配对定义 paired delta 语义。

### Q9. 除了「0.01 tie rule + CI 排除 0」，是否叠加 Phase 24 WR-06 严格 1/N 噪声地板否决？

| Option | Description | Selected |
|--------|-------------|----------|
| 叠加（推荐） | 胜出需同时满足 held-out mean delta ≥ 0.01、10,000 bootstrap 95% CI 排除 0、且 |mean delta| 严格 > 1/N（strictly_above_noise_floor）。与 Phase 23/24 现行 verdict 一致；EVL-03 报 N / 1/N 自然落地；记录 min_heldout_for_epsilon_win=101。 | ✓ |
| 只用 ROADMAP 字面两条 | 严格按 SC3 字面：0.01 tie rule + CI 排除 0，不加 WR-06 否决。1/N 只报告不否决。口径更简单但与 Phase 24 已发布 verdict 规则不一致。 | |

**User's choice:** 叠加（推荐）。
**Notes:** `paired_bootstrap`（seed 10,000 percentile）、`warrants_default_change`（round delta,6 ≥ 0.01）、`strictly_above_noise_floor`（Phase 24 WR-06）均为现成实现。

### Q10. SC3 的「tuning 排名」具体指什么？

| Option | Description | Selected |
|--------|-------------|----------|
| tuning 四臂排名＋前置方向（推荐） | tuning split 上四臂按 mean nDCG@10 排名（复用 rank_sweep 确定性排序 / 严格 tie 边界精神），候选臂必须第一且与基线差 ≥ epsilon 才进 held-out；结合 D-03 tuning adequacy；tuning 只筛选、held-out 定胜负。 | ✓ |
| 仅复现 Phase 25 方向 | 「tuning 排名」只理解为 Phase 25 的 helped>hurt 方向性信号复现，不做四臂 tuning 排名表。 | |
| 全 45 配置 sweep | 复用 rank_sweep 跑 45 配置网格选最优再 held-out。与锚点四臂评测不同层，成本大且 ANC 臂不进 SWEEP_GRID。 | |

**User's choice:** tuning 四臂排名＋前置方向（推荐）。
**Notes:** tuning 只筛选、held-out 才定胜负，沿用 Phase 18/23 saved-run 纪律。

### Q11. 四臂评测的主指标组合怎么定？（EVL-02 新增 Recall@10）

| Option | Description | Selected |
|--------|-------------|----------|
| nDCG@10 主、Recall@10 次级（推荐） | 主指标沿用 paired nDCG@10（与 Phase 25 / warrants_default_change / 所有既有门禁一致）；新增 Recall@10 作附加诊断列，total_relevant 口径由 planner 核对（Phase 25 D-07 先例）；附带 Hit@10、p50/p95。 | ✓ |
| nDCG@10 与 Recall@10 双主 | 两者都作胜出必需条件。更严，但 warrants_default_change 只认 nDCG，需新门禁代码且论文 / Phase 25 口径都是 nDCG 主。 | |

**User's choice:** nDCG@10 主、Recall@10 次级（推荐）。
**Notes:** `recall_at_k(relevance, total_relevant, k)` 已在 benchmark.py；口径核对留 planner。

---

## adopt 的交付语义

### Q12. 若 held-out 证据胜出，Phase 27 到底交付什么？（ROADMAP「讨论升默认」vs REQUIREMENTS「默认化推迟 v1.4」的张力）

| Option | Description | Selected |
|--------|-------------|----------|
| 证据＋建议，默认值不变（推荐） | adopt verdict = 「证据支持升默认」明确结论 + docs/benchmarking.md 与 Key Decisions 建议，但 v1.3 不改任何默认（默认检索行为与 v1.2.5 逐字节一致）；真正默认切换作为 ANC-F1/F3 留 v1.4 单列契约变更阶段。与 Out of Scope / PROJECT.md 范围边界对称，守住 v1.3 契约冻结。 | ✓ |
| 胜出即翻默认 | 证据胜出就在 v1.3 把锚点臂 / hybrid+anchor 升为默认。与 ROADMAP 字面「讨论升默认」最接近，但直接反转 Out of Scope、违反 PROJECT.md「不改默认检索行为」并需重开范围决策。 | |
| 只记 keep-default | 无论证据如何一律记 keep-default，本阶段不产生 adopt 分支。最保守，但 EVL-05 明确要求「adopt 或 keep-default verdict」，少一条分支。 | |

**User's choice:** 证据＋建议，默认值不变（推荐）。
**Notes:** 这是本阶段识别出的真实范围张力；用户选择守住 Out of Scope 与 v1.3 契约冻结，把默认化推迟 v1.4。

### Q13. keep-default 时「默认与 v1.2.5 逐字节一致」怎么证明？

| Option | Description | Selected |
|--------|-------------|----------|
| 评测脚本＋契约测试双证（推荐） | 评测自身记录不加 anchor: / --anchor 的默认臂与基线 B0 逐字节一致；并复用 Phase 25 冻结证明（11 文件 SHA-256 v1.2.5 START=END、MCP 契约 13 passed、7 工具 / 5 goldens / QueryInput / 13 deps 不变）作契约层证据。 | ✓ |
| 仅契约测试复用 | 只重跑 Phase 25 的冻结 / 契约测试，不额外在评测脚本里证明默认臂逐字节一致。 | |
| 仅文档声明 | 在报告里写明默认值不变，不做机器可复核的逐字节证明。 | |

**User's choice:** 评测脚本＋契约测试双证（推荐）。
**Notes:** 默认值不变由「零代码改动」+ 测试共同锁定。

### Q14. verdict 证据 artifact 用哪套排版？

| Option | Description | Selected |
|--------|-------------|----------|
| phase-dir JSON 权威＋CSV＋报告（推荐） | 沿用 25/23/24：27-VERDICT.md + bench/anchor-verdict.json（唯一权威）+ bench/four-arm-delta.csv 同源生成；docs/benchmarking.md 记证据与 limitation；JSON 记 verdict / 双轨 / 四臂+诊断臂 / bootstrap CI / N / 1/N / helped-hurt-unchanged / per-leg×per-language / p50-p95 / 调用数命中率 / 论文数值不可迁移声明 / LFM 许可约束。 | ✓ |
| 单 JSON 加报告 | 只交一个权威 JSON + 一份 Markdown verdict 报告，不另出配对 delta CSV。更轻但少了逐行可复核表。 | |

**User's choice:** phase-dir JSON 权威＋CSV＋报告（推荐）。
**Notes:** 沿用 Phase 25 `bench/spike-verdict.json` + `spike-delta.csv`、Phase 23 `harrier-verdict.json` 惯例。

---

## 收尾确认

| Option | Description | Selected |
|--------|-------------|----------|
| 准备好写 CONTEXT.md | 决策已足够，直接生成 27-CONTEXT.md + 27-DISCUSSION-LOG.md 并提交。 | ✓ |
| 再探剩余灰色区域 | 还有实现选择没谈到（双轨冲突以哪轨为准、insufficient 字面值、p50/p95 采样口径、CI 可复现边界等），再列 2–4 个继续谈。 | |

**User's choice:** 准备好写 CONTEXT.md。
**Notes:** 14 题全部采用推荐项；剩余细节归入 CONTEXT.md 的 Claude's Discretion。

---

## Claude's Discretion

用户 14 题全部选择推荐项，未另行指定细节。以下执行细节留给 researcher / planner 在锁定决策范围内决定（详见 CONTEXT.md `<decisions>` 的 Claude's Discretion 段）：

- 双轨 verdict 冲突时以哪轨为准的措辞；`insufficient-evidence` 时 decision 字面值与 reasons 形状；是否单独命名第三态。
- p50/p95 采样口径、paired bootstrap 的 seed、`SUPPRESS_BELOW` 分组抑制阈值。
- `Recall@10` 的 `total_relevant` 口径核对、gain gap 的精确定义、per-leg 分组键在 CSV 里的列名。
- `search_fn` 注入的最小接口实现位置、tuning adequacy 脚本命名与 scratch 落点。
- `hybrid+anchor` 次级配对 / `vec:`+anchor 诊断臂的组合与门禁隔离方式。
- 契约测试双证的确切命令、冻结路径复核形式。
- artifact 字段顺序、同源生成方式、docs / Key Decisions 落点措辞、LFM 许可文案复用。
- 新增 pytest 回归 / 90% coverage 补测（若评测仪器落进 `src/sif`）、`make docs-generate` / docs CI diff gate 是否触发。

## Deferred Ideas

- 把 `hybrid+anchor` 升默认、把规则锚点基线升级为默认后端、Qwen3-8B 级对照臂、MCP `anchor` 请求字段 —— REQUIREMENTS.md `v1.4+` / ANC-F1..F3；即使证据胜出也只记建议（D-12），需 v1.4 单列契约变更阶段并更新 5 份 wire goldens。
- 给 committed fixture 加 `language` 字段以在同一轨出 per-leg × per-language —— 本阶段明确否决（触碰冻结 fixture / goldens / Phase 25 配对口径），列为潜在独立阶段，不是延期功能。
- 把 LLM 生成器臂纳入 adopt 主判定、远程 OpenAI-compatible 后端作为默认、改默认 embedder / RRF 权重 / `expand:` PRF —— 既有 Out of Scope / PROJECT.md 锁定。
- Web UI / REST / `sif serve`、可写 UI、服务层抽取、chat-with-notes —— 推迟 v1.4，Out of Scope 不反转。
- 全 45 配置 `SWEEP_GRID` 用于锚点臂、给 verdict 加 nDCG/Recall 双主门禁 —— 明确否决的备选项（D-10 / D-11），不是延期功能。

本轮未提出任何新能力请求，讨论始终留在 Phase 27 范围内。

---

## 规划期补充确认（2026-12-01，/gsd-plan-phase 27）

计划校验达到修订迭代上限（3 轮）后仍有 1 个 blocker，编排器向用户提出三问。它们都不是讨论期的原始问题，而是对已有决策的读法确认与执行细节：

| 问题 | 用户选择 | 影响 |
|---|---|---|
| 达到修订迭代上限后如何继续 | 带指引再修一轮 | 授权第 4 轮定向修订：`27-VERDICT.md` 落盘路径契约、27-06 的报告路径自动校验、报告内改用仓库相对路径、统一退出码表述 |
| D-10「候选臂必须排第一」的读法 | 可提升候选中第一 | 确认规划器假设 A-27-3；`hybrid+anchor`、`vec:`+anchor 为诊断臂，不参与「排第一」判定（已写入 CONTEXT.md D-10） |
| 27-01 的上下文加载是否瘦身 | 一并瘦身 | 不再整份加载 `STATE.md`，`personal_bench.py` 改按行读取 |

同日由编排器在 CONTEXT.md 的 D-03、D-13 下补注了研究实测的事实前提修正（Phase 25 的 +0.130203 与已发布路径的 +0.127246 机制不同；`bench/b0.json` 是 BM25-only），均标注为「已向用户报告」，不是新的用户决策。
