---
phase: 27-evidence-gate-verdict
verified: 2026-12-04T14:34:08Z
status: passed
score: 13/13 must-haves verified
covered_files:
  - ".planning/PROJECT.md"
  - ".planning/STATE.md"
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
  - ".planning/phases/27-evidence-gate-verdict/27-07-PLAN.md"
  - ".planning/phases/27-evidence-gate-verdict/27-07-SUMMARY.md"
  - ".planning/phases/27-evidence-gate-verdict/27-08-PLAN.md"
  - ".planning/phases/27-evidence-gate-verdict/27-08-SUMMARY.md"
  - ".planning/phases/27-evidence-gate-verdict/27-REVIEW-FIX.md"
  - ".planning/phases/27-evidence-gate-verdict/27-SECURITY.md"
  - ".planning/phases/27-evidence-gate-verdict/27-UAT.md"
  - ".planning/phases/27-evidence-gate-verdict/27-VALIDATION.md"
  - ".planning/phases/27-evidence-gate-verdict/27-VERDICT.md"
  - ".planning/phases/27-evidence-gate-verdict/bench/anchor-verdict.json"
  - ".planning/phases/27-evidence-gate-verdict/bench/four-arm-delta.csv"
  - "docs/benchmarking.md"
  - "docs/changelog.md"
  - "docs/search-algorithms.md"
  - "scripts/four_arm_eval.py"
  - "tests/unit/scripts/test_four_arm_eval.py"
covered_digest: "v4:sha256:7502927e79fbd4af360bbf39a40f2094fb4adf2681093b7645c1b854827e148e"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 11/13
  gaps_closed:
    - "零改动证明：git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src 退出 0，且四处陈述（docs/benchmarking.md、.planning/PROJECT.md 两处、27-05/27-06-SUMMARY）全部改写到该阶段边界并点名 T-27-17"
    - "阶段记录与权威 artifact 一致：27-04-SUMMARY.md 与 27-05-SUMMARY.md 各带 2026-12-04 supersession 指针与日期化 Regeneration Note，personal 数字与 bench/anchor-verdict.json 逐项相同，2026-12-01 原值逐字保留"
  gaps_remaining: []
  regressions: []
---

# Phase 27: Evidence Gate & Verdict 验证报告

**Phase Goal:** 用四臂评测 + 配对 bootstrap + held-out 门禁产出 adopt/keep-default verdict；`keep-default` 是有效交付。
**Verified:** 2026-12-04T14:34:08Z
**Status:** passed
**Re-verification:** Yes — 上一份 27-VERIFICATION.md（2026-12-04T13:31:58Z，`gaps_found` 11/13）有 `gaps:` 段，本轮按再验证模式执行：两条失败项做完整三层检查加行为复跑，其余十一条做回归抽查并重新现场复测。所有数字都是本轮重新测的，未沿用上一份报告的结论。

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `lex` / `anchor` / `hybrid` / `hybrid+anchor` 加 `vec+anchor` 诊断臂由同一 evaluator 在同一冻结 fixture 上经 `search_fn` 注入评测，只有 `SearchOptions` 与前缀不同（EVL-01；SC1） | ✓ VERIFIED | artifact 的两条轨都含五臂（`committed_fixture.arms.tuning` / `.heldout` 与 `personal_corpus.arms`），committed tuning n=36 / held-out n=20，五臂 n 相同；fixture 由 `7e11372e..HEAD` 零 diff 守卫（本轮实测 exit 0）。`tests/unit/scripts/test_four_arm_eval.py` 70 passed，含 `test_committed_four_arms_evaluate_on_frozen_fixture`、`test_anchor_route_equals_literal_anchor_terms` |
| 2 | 每臂每 split 报 nDCG@10 / Recall@10 / Hit@10，Recall@10 分母只计 `grade > 0`，并报 `vec+anchor` 的 gain gap（EVL-02；SC1） | ✓ VERIFIED | 现场读 artifact：held-out 五臂 nDCG@10 0.75 / 0.7917 / 0.812016 / 0.848562 / 0.66429，Recall@10 0.75 / 0.8 / 0.825 / 0.875 / 0.725，Hit@10 0.75 / 0.8 / 0.85 / 0.9 / 0.85；`docs/benchmarking.md:379-390` 的四臂表逐格等于这些值。`diagnostics.vec_anchor_gain_gap` 含 `absolute` / `relative` / `gate` / `enters_decision=false` / 定义说明；`test_recall_at_10_uses_positive_grade_denominator`、`test_diagnostic_arm_gain_gap` passed |
| 3 | paired delta、10,000 次 seed-0 bootstrap 95% CI、N、`1/N` 噪声地板与 helped/hurt/unchanged 全部出自 `noise_gate`，常量与产品值镜像（EVL-03；SC2） | ✓ VERIFIED | `reproducibility.bootstrap_resamples=10000`、`bootstrap_seed=0`（现场读）；committed held-out 主配对 n=20、mean_delta 0.04169955、CI [0.0, 0.12509865]、floor 0.05、1/0/19；personal 主配对 N=105、-0.003664648、CI [-0.010333724, 0.0]、floor 0.00952381、0/2/103。`test_constants_match_shipped_product_values` passed |
| 4 | per-leg × per-language、p50/p95 延迟、生成器调用数与缓存命中率如实报告；弱组点名而不置零、缺席数据不编造（EVL-04；SC2） | ✓ VERIFIED | committed `per_leg` 按 `category` 分组（keyword/multilingual/rival 0.0，synonym 非零，各 n=5、floor 0.2、`sufficient=false`）；committed `per_language.status=insufficient`（"fixture has no language field"）。personal：`per_leg` body n=47 / title、`per_language` en n=105 / -0.003664648、`per_leg_language` 两组、`insufficient_groups` 点名 `leg=body/language=en/length=medium` 与 `leg=title/language=en/length=long`。顶层 `latency` 分 `committed_fixture` / `personal_corpus` / `observation` 且 `reproducible=false`（personal 每臂 samples=197，p50/p95/cold_start 齐备）。五臂 `costs` 全部 `generator_calls=0`、`cache_hits=0`、`cache_hit_rate=null`（rules 后端），未编造命中率 |
| 5 | 阶段顺序由代码强制，tuning 只筛选不决策、tie 边界严格，committed 轨永不 adopt，门禁边界可复述（EVL-03/04/05；SC2/SC3） | ✓ VERIFIED | 本轮现场复跑 `--preflight-only`：exit 0、`passed=true`、n=36、mean_delta 0.1272458611111111、6/0/30、`heldout_read=false`、`--out-dir` 内 0 个文件。committed `tuning_ranking`：hybrid+anchor 第 1（tie group 只有它）、anchor 第 2、screen passed；committed 块 `admissible_for_adopt=false`、`diagnostic_only=true` |
| 6 | 默认 `hybrid` 臂在 held-out 上以 1e-9 复现 `tests/fixtures/bench/heldout_defaults.json`，不匹配则失败退出（D-13；SC3） | ✓ VERIFIED | 本轮两次复跑的 `default_proof`：`matches=true`、`abs_diff=0.0`、`hybrid_arm_heldout_ndcg_at_10=0.812015899`、`hybrid_arm_heldout_hit_at_10=0.85`，baseline 指向该快照文件；`tests/fixtures/bench` 对 `7e11372e` 零 diff（exit 0）。`test_default_hybrid_arm_reproduces_snapshot`、`test_default_arm_snapshot_mismatch_fails_the_run` passed |
| 7 | verdict 为 `keep-default` / `sufficient`、`defaults_changed=false`，九条件齐备、四条拒绝理由点名，adopt 需要每条同时成立（EVL-05；SC3） | ✓ VERIFIED | 现场读 artifact：`decision=keep-default`、`evidence_status=sufficient`、`defaults_changed=false`、`min_heldout_for_epsilon_win=101`、`reasons=[personal_tuning_screen_failed, heldout_ci_includes_zero, heldout_mean_delta_below_epsilon, heldout_not_strictly_above_noise_floor]`；`rule.conditions` 九项与 artifact 字段一致（tuning screen false / CI 排除 0 false / epsilon false / 严格 1/N false，其余 true），`rule.adopt_means.v1_3_defaults_change=false` |
| 8 | personal 轨已实跑（option A）在 held-out N≥101；insufficient 路径存在且缺席证据绝不变成 verdict；personal 块只含聚合数字，LLM 臂不进决策（EVL-01/05；D-01/04/05） | ✓ VERIFIED | artifact `tracks.personal_corpus`：`status=ran`、label `ScholarCopilot-Dev`、5341 篇、指纹 `3a54adb528b4d8bc`、模型 `Qwen/Qwen3-Embedding-0.6B`（modelscope）、`top_k=10`、tuning 93 / heldout 105。`llm_generator_arm.status=not_run`、`enters_decision=false`。`insufficient_personal_block`（脚本 `:789`）与 `--insufficient-reason` 存在；`test_absent_personal_corpus_is_insufficient`、`test_personal_replay_is_aggregate_only`、`test_personal_llm_diagnostic_arm_is_labelled_and_isolated` passed。三份证据文件对 `/Users/` 与 `/home/` 的匹配数都是 0 |
| 9 | 三份同源 artifact（JSON 权威、CSV 与报告派生）、重跑内容摘要一致、`instrument_sha256` 等于当前脚本、落点与合并守卫成立（EVL-01/03/05；D-14） | ✓ VERIFIED | 我独立复算 `content_digest` = `e23c048e6863b4d490304224b8b63e6b0d98636475bcac5c1248b89637bcbbe1` = artifact 的 `reproducibility.content_sha256`；`shasum -a 256 scripts/four_arm_eval.py` = `8bf3874120ce03b8bc4cf4004426afd8fa66e490989edcbad0a63a818a07cc30` = `instrument_sha256`。两次独立 `--out-dir` 复跑都得 `content_sha256 f613c5f2b514…`，committed 块与 `diagnostics` 与已提交 artifact 逐值相同，CSV 与已提交文件字节一致 |
| 10 | 文档把论文数值判为不可迁移并记录 LFM License 约束；四臂/门禁/gain gap/per-leg/per-language/成本/延迟/tuning/默认证明/personal 表与复现命令齐备，数字可回溯到 artifact（EVL-01..05；SC4） | ✓ VERIFIED | `docs/benchmarking.md:365-511`：决策与四条理由逐字（:367）、四臂表（:379-390，逐格等于 artifact）、门禁表（:396-401）、默认证明与零改动边界（:448-457）、personal 表（:459-484，N=105 / -0.003665 / 指纹 / 旧→新说明）、limitation（:486-488）、论文数值不可迁移（:492）与 LFM `USD 10m + NOTICE`（:494）、摘要前缀 `e23c048e6863` 与仪器 `8bf3874120`（:498）、复现命令（:502-511）。`docs/search-algorithms.md:371-377` 以过去时陈述 `keep-default`；`docs/changelog.md:83` 有 runbook 与 verdict 条目。`pytest tests/test_docs.py` 23 passed |
| 11 | 本阶段不引入产品/默认行为改动：Phase 27 自身零产品改动、默认值不变，`adopt` 只是建议（SC3；EVL-05；D-12） | ✓ VERIFIED | 全历史扫描 `git log --oneline --all --grep="27-0[1-8]" --grep="phase-27" -- src pyproject.toml uv.lock` 返回 0 条 —— Phase 27 的任何提交都没有触及 `src/`、`pyproject.toml`、`uv.lock`。默认检索行为不变由第 6 条的 1e-9 快照复现证明；`tests/unit/search/test_anchor_injection.py` 14 passed 证明默认路径不加载锚点。artifact `defaults_changed=false`、`rule.adopt_means.v1_3_defaults_change=false` |
| 12 | 零改动证明（gap 1 关闭项）：`git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src` 退出 0，且四处陈述都改写到该阶段边界、点名 `51529ce6` = v1.3.0 版本号提交、说明其后 `src/` 改动来自 owner 批准的 1.3.x 发布且无一是 Phase 27 提交（27-07 must_haves 1-2；EVL-05） | ✓ VERIFIED | 现场逐字运行该命令 **exit 0**（区间 112 个提交，其中触及 `src`/`pyproject.toml`/`uv.lock` 的提交数 = 0）。四处陈述已改：`docs/benchmarking.md:457`、`.planning/PROJECT.md:145` 与 `:234`、`27-05-SUMMARY.md:104/:166/:172`、`27-06-SUMMARY.md:16/:69/:76/:111`，全部含阶段边界命令 + `51529ce6` = v1.3.0 + owner 批准的 1.3.1–1.3.4/quick task 限定 + `T-27-17` 指针。`git show --stat 51529ce6` 确认该提交只改发布元数据与 `src/sif/_version.py` |
| 13 | 阶段记录与权威 artifact 一致（gap 2 关闭项）：两份 SUMMARY 各带 2026-12-04 注记，personal 数字与 `bench/anchor-verdict.json` 逐项相同，2026-12-01 原值逐字保留（27-08 must_haves 1-3；EVL-01/03；D-14） | ✓ VERIFIED | `27-04-SUMMARY.md:94` 与 `27-05-SUMMARY.md:117` 各有 `Superseded (2026-12-04)` 指针；`:193` / `:219` 各有 `Regeneration Note (2026-12-04, evidence regeneration)`。注记值与 artifact 逐项相同：N=105、-0.003665、指纹 `3a54adb528b4d8bc`、内容摘要前缀 `e23c048e6863`、仪器前缀 `8bf3874120`。`git show --stat 3abdd6f7` = 17 insertions / 0 deletions，`98ab8e8b` = 15 insertions / 0 deletions，证明旧数字逐字未改（`N=114`、`0.000000`、`ac774aa32bb394d2`、`a672bc864453` 仍在文件内） |

**Score:** 13/13 truths verified（0 present-behavior-unverified，0 override）。八份 PLAN 的 frontmatter truths 归并到这 13 行；ROADMAP SC1–SC4 与每个独立 must-have 主题都至少落在其中一行。

### Deferred Items

无。没有失败的 must-have 被排到后续里程碑阶段。（`ANC-F1` / `ANC-F3` 是 adopt 之后才可能发生的 v1.4 工作，不是本阶段 `keep-default` 交付的缺口。）

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `scripts/four_arm_eval.py` | 四臂证据 runbook、门禁语义、personal 轨、同源写入 | ✓ VERIFIED | 现 hash `8bf3874120ce…` = artifact 的 `instrument_sha256`；`insufficient_personal_block`（`:789`）、`--preflight-only`、`--out-dir`、`--insufficient-reason` 均可现场复跑 |
| `tests/unit/scripts/test_four_arm_eval.py` | 门禁边界、证明、personal、合并测试 | ✓ VERIFIED | 本轮 `70 passed in 13.68s`（0 skip） |
| `bench/anchor-verdict.json` | 权威证据 | ✓ VERIFIED | 现场读：keep-default / sufficient / defaults_changed false、九条件、四条理由、personal ran N=105、五臂两 split、gain gap、latency 分轨 |
| `bench/four-arm-delta.csv` | 与 JSON 同源的逐查询配对表 | ✓ VERIFIED | 与两次独立复跑的 CSV 字节一致，也与已提交文件字节一致 |
| `27-VERDICT.md` | 由同一 artifact 生成的报告 | ✓ VERIFIED | 首行 GENERATED 标记；小节齐备（`## Committed fixture track` :9、`## Personal corpus track` :117、`## Limitation` :165、`## Declarations` :171）；数值与 artifact 相同；无绝对路径 |
| `docs/benchmarking.md` | Phase 27 证据小节、Evidence Table 行、复现命令 | ✓ VERIFIED | 见 truth 10；`:457` 的零改动从句已改写到阶段边界 |
| `docs/search-algorithms.md` | `keep-default` 状态陈述 | ✓ VERIFIED | :371-377 过去时陈述并指向证据小节 |
| `docs/changelog.md` | runbook + verdict 条目 | ✓ VERIFIED | :83 |
| `.planning/PROJECT.md` | Key Decision 行 + 完成记录 | ✓ VERIFIED | 恰好一行 `Phase 27 verdict`（:233）、Validated 段（:141-146）；:145 / :234 的零改动从句都在阶段边界上 |
| `27-VALIDATION.md` | Manual-Only 行与签核 | ✓ VERIFIED | `status: validated`、`nyquist_compliant: true`；:319-325 以阶段边界陈述零改动 |
| `27-SECURITY.md` | 威胁登记与审计（gap 计划新增行） | ✓ VERIFIED | `threats_open: 0`、24 个不同 threat id（25 行表格：`T-27-21` 在 Accepted Risks Log 复现一次）全部 `closed`，新增 `T-27-19`…`T-27-23`，`T-27-21` disposition = `accept` |
| 27-07 / 27-08 的四个 artifacts | 四处陈述与两份 SUMMARY | ✓ VERIFIED | `verify.artifacts` 对这两份计划返回 `total: 0`（`must_haves.artifacts` 写成纯字符串，工具不解析）；我逐个手工确认：`docs/benchmarking.md`、`.planning/PROJECT.md`、`27-05-SUMMARY.md`、`27-06-SUMMARY.md` 都存在且已含阶段边界措辞 |

`verify.artifacts` 结果：27-01 2/2、27-02 2/2、27-03 2/2、27-05 5/5、27-06 3/3；27-04 为 1/2，唯一未过项是 `27-VERDICT.md` 的 `Missing pattern: Personal track`（报告小节标题是 `## Personal corpus track`，属字面模式不匹配，内容完整——见 Anti-Patterns ℹ️）。

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `scripts/four_arm_eval.py` | `src/sif/search/benchmark.py` | `SearchEvaluator.evaluate_per_query` / `report` / `recall_at_k` | WIRED | `verify.key-links` 27-01 5/5 |
| `scripts/four_arm_eval.py` | `src/sif/search/personal_bench.py` | `noise_gate`、`strictly_above_noise_floor`、`require_matching_corpus` 等 | WIRED | 27-02 / 27-03 各判 verified |
| `scripts/four_arm_eval.py` | `src/sif/search/hybrid.py` | `SearchPipeline` + `SearchOptions.anchor_terms` | WIRED | 27-01 verified |
| `scripts/four_arm_eval.py` | `scripts/harrier_eval.py` | `write_json`、`run_command`、`assert_within_scratch` | WIRED | 27-01 / 27-03 verified |
| `scripts/four_arm_eval.py` | `src/sif/cli/commands/eval.py` | `_load_embedder` + `_search_identity_check` | WIRED | 27-03 / 27-04 verified |
| `scripts/four_arm_eval.py` | `src/sif/search/anchor.py` | 可选 LLM 诊断臂 | WIRED | 27-03 verified |
| `bench/anchor-verdict.json` | `scripts/four_arm_eval.py` | `reproducibility.instrument_sha256` | WIRED | 两边同为 `8bf3874120ce…`，等于当前脚本 sha256（本轮实测） |
| `bench/anchor-verdict.json` | `tests/fixtures/bench/heldout_defaults.json` | `default_proof` | WIRED | `matches=true`、abs_diff 0.0 |
| `docs/benchmarking.md` | `bench/anchor-verdict.json` | `content_sha256` 前缀 + 仪器前缀 | WIRED | `e23c048e6863` / `8bf3874120` 与 artifact 一致 |
| `.planning/PROJECT.md` | `docs/benchmarking.md` | Key Decisions 行引用 artifact | WIRED | :233 |
| `27-VERDICT.md` | `bench/anchor-verdict.json` | 同源生成 | WIRED | 报告值与 artifact 一致 |
| `docs/benchmarking.md`（27-07） | `27-SECURITY.md` | `T-27-17` 的阶段边界措辞 | WIRED | :457 末句点名 T-27-17 |
| `27-05-SUMMARY.md`（27-07） | `27-06-SUMMARY.md` | 两条契约层证据引用同一提交边界与同一条审计记录 | ⚠️ PARTIAL（语义成立，字面路径缺失） | 工具报 `Target not referenced in source`：`27-05-SUMMARY.md` 里没有 `27-06-SUMMARY.md` 这个字面路径。声明的 `via` 语义已核实成立——两份文件都含 `8babd7a1..51529ce6^` 与 `T-27-17`（27-05 :166/:172/:193，27-06 :16/:69/:76/:111）。属字面路径 vs 语义关系的口径差，不是断链 |
| `27-04-SUMMARY.md`（27-08） | `bench/anchor-verdict.json` | `main_pair.heldout`、`corpus.fingerprint`、`content_sha256` | WIRED | 注记四项值与 artifact 逐项相同 |
| `27-05-SUMMARY.md`（27-08） | `27-UAT.md` | `Evidence regeneration note (2026-12-04)` 的措辞与口径 | ⚠️ PARTIAL（语义成立，全文路径缺失） | 工具报 `Target not referenced in source`（它比对完整相对路径）；`27-05-SUMMARY.md:229` 明确写 "The wording of this note follows `27-UAT.md`'s `Evidence regeneration note (2026-12-04)`"，口径确实对齐。同上，属字面路径口径差 |

`verify.key-links` 汇总：27-01 5/5、27-02 4/4、27-03 4/4、27-04 2/2、27-05 3/3、27-06 3/3、27-07 1/2、27-08 1/2。两条 PARTIAL 都不构成 NOT_WIRED：它们声明的是"两份记录口径一致"这一语义关系，本轮已逐条核对成立。

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `bench/anchor-verdict.json` | 四臂指标 / 门禁 / personal 块 / gain gap | 冻结 fixture → 逐查询求值 → `noise_gate` → artifact | 是 —— 本轮两次独立 `--out-dir` 复跑逐值复现 committed 块与 `diagnostics`；personal 块来自 operator 批准语料上的 saved run（`saved_run_sha256 02421baf…`） | ✓ FLOWING |
| `bench/four-arm-delta.csv` | 逐查询行 | 与 JSON 同一 `rows` 列表 | 是 —— 与两次复跑字节一致，也与已提交文件字节一致 | ✓ FLOWING |
| `27-VERDICT.md` | 渲染表格 | 同一 artifact 经 `render_report` | 是 —— GENERATED 头 + 数值与 artifact 相同 | ✓ FLOWING |
| `docs/benchmarking.md` | 文档数值 | artifact 字段 + `content_sha256` 前缀 | 是 —— 四臂表逐格等于 artifact；personal 表 N=93/-0.004631、N=105/-0.003665、floor、help/hurt/unchanged 逐格一致 | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| 仪器测试套件 | `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov -p no:randomly` | 70 passed in 13.68s | ✓ PASS |
| 文档 + 契约 + bench 快照 + 锚点隔离 | `.venv/bin/python -m pytest tests/test_docs.py tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py tests/unit/search/test_bench_snapshot.py tests/unit/search/test_anchor_injection.py -q --no-cov -p no:randomly` | 65 passed in 2.59s（23 + 13 + 15 + 14） | ✓ PASS |
| committed 轨可复现（两次独立 `--out-dir`） | `.venv/bin/python scripts/four_arm_eval.py --track committed --out-dir <mktemp>` ×2 | 两次都 exit 3（committed-only 证据不足，预期），`content_sha256 f613c5f2b514…` 相同；committed 块与 `diagnostics` 与已提交 artifact 相等 | ✓ PASS |
| 同源 CSV | `cmp` 两次复跑 CSV 与已提交 CSV | 三份字节完全一致 | ✓ PASS |
| tuning 前置只读且不写文件 | `four_arm_eval.py --track committed --preflight-only --json --out-dir <tmp>` | exit 0；n=36、mean_delta 0.1272458611111111、6/0/30、`heldout_read=false`；目录内 0 个文件 | ✓ PASS |
| 内容摘要与仪器哈希 | 独立复算 `content_digest`；`shasum -a 256 scripts/four_arm_eval.py` | `e23c048e6863…` 与 `8bf3874120ce…` 均与 artifact 记录相同 | ✓ PASS |
| **零改动证明（阶段边界，gap 1）** | `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src` | **exit 0**；该区间 112 个提交，触及这三条路径的提交数 0 | ✓ PASS |
| 反向对照（绝对值确实已过期） | `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock src` | exit 1；`src/` 17 files +613/−76；`pyproject.toml`/`uv.lock` 对该基线仍 exit 0 | ✓ PASS（证明"必须改写基线"这一判断成立） |
| 其后 `src/` 改动无一是 Phase 27 提交 | `git log --oneline 51529ce6..HEAD -- src`；`git log --all --grep="27-0[1-8]" --grep="phase-27" -- src pyproject.toml uv.lock` | 15 个提交触及 `src/`，无一含 phase-27 标记；全历史 grep 结果为 0 条 | ✓ PASS |
| 契约与 fixture 零 diff | 9 个 MCP 冻结路径对 `v1.2.5`；`git diff --exit-code 7e11372e..HEAD -- tests/fixtures/bench` | 两条都 exit 0 | ✓ PASS |
| 证据文件不含绝对路径 | 对 JSON / CSV / 报告计 `/Users/` 与 `/home/` | 全部 0 匹配 | ✓ PASS |
| 决策覆盖门禁 | `gsd_run query check.decision-coverage-verify <phase-dir> <phase-dir>/27-CONTEXT.md` | `total 14, honored 14, not_honored []`，`blocking: false` | ✓ PASS |

### Probe Execution

不适用 —— 本阶段没有声明 `scripts/*/tests/probe-*.sh`，PLAN 与 SUMMARY 都未引用任何 probe 脚本。证据是已提交 artifact 加仪器测试套件与上面三次独立复跑。

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/unit/scripts/test_four_arm_eval.py` | EVL-01…05 | 70 | 0 | No —— 期望值手工钉死；同源比较测的正是被声明的"派生文件 vs 来源"契约 | Value / Behavioral | PASS |
| `tests/test_docs.py` | EVL-01/05（文档） | 23 | 0 | No | Value | PASS |
| `tests/unit/mcp/test_wire_transcripts.py`, `test_packaging.py` | 契约冻结 | 13 | 0 | No | Value / Behavioral | PASS |
| `tests/unit/search/test_bench_snapshot.py` | EVL-03（默认证明） | 15 | 0 | No | Value | PASS |
| `tests/unit/search/test_anchor_injection.py` | SC3（默认路径隔离） | 14 | 0 | No | Behavioral | PASS |

**Disabled tests on requirements:** 0。**Circular patterns detected:** 0。**Insufficient assertions:** 0。期望值来源：VALID —— 快照与 fixture 早于本阶段且零 diff，artifact 由本轮两次独立复跑逐值复现。

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| EVL-01 | 27-01, 27-03, 27-04, 27-05, 27-06, 27-08 | 四臂可在同一 fixture 上经 `search_fn` 注入评测 | ✓ SATISFIED | truth 1 / 8；27-08 额外负责把 personal 记录的当前值对齐 artifact |
| EVL-02 | 27-01, 27-03, 27-05, 27-06 | 新增 Recall@10 + `vec:`+anchor 诊断臂 gain gap | ✓ SATISFIED | truth 2；文档四臂表与 `diagnostics.vec_anchor_gain_gap` |
| EVL-03 | 27-01 … 27-06, 27-08 | paired delta、10,000 次 bootstrap 95% CI、N / `1/N` 地板、helped-hurt-unchanged | ✓ SATISFIED | truth 3 / 9；27-08 让两份 SUMMARY 的摘要与配对数字回到 authority |
| EVL-04 | 27-01 … 27-06 | per-leg × per-language、p50/p95、生成器调用数与缓存命中率 | ✓ SATISFIED | truth 4；两轨分组 gate、latency 块、如实记零、弱组点名 |
| EVL-05 | 27-01 … 27-07 | 只有 tuning + held-out（0.01 且 CI 排除 0）才讨论升默认；否则 `keep-default` 且默认值不变 | ✓ SATISFIED | truth 5 / 7 / 11 / 12；27-07 负责把零改动证明改到阶段边界 |

无 ORPHANED：`REQUIREMENTS.md:106-110` 只把 EVL-01…EVL-05 映射到 Phase 27（状态 Complete），五个 ID 都被计划声明（27-01/27-03/27-05/27-06 五个全包；27-02 EVL-03/04/05；27-04 EVL-01/03/04/05；27-07 EVL-05；27-08 EVL-01/EVL-03）。

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `docs/benchmarking.md` | 457 | "Every later `src/` change belongs to the owner-approved 1.3.1-1.3.4 releases and quick tasks" 的分类略宽：`bb46b5f1`（ci(docs) 对齐 config 生成器）也改了 `src/sif/config/settings.py` 3 行，既不是发布号提交也不是 `quick-*` 任务 | ℹ️ Info | 操作性断言（阶段边界 exit 0、无一是 Phase 27 提交）逐条成立，只有这一句的分类词偏宽；15 个后续 `src/` 提交中 14 个是 1.3.x 发布或 quick task |
| `.planning/STATE.md` | 427 | `[Phase 27]: 27-06: … pyproject.toml/uv.lock/src zero-diff vs owner-approved 8babd7a1` 行内没有日期，读快了像当前事实 | ℹ️ Info | 该行是 27-06 会话的过去式记录（同批 2026-12-01 条目在 :433），不对 HEAD 作断言；`STATE.md` 由 orchestrator 拥有、不在 27-07 的 `files_modified` 内。若要消除歧义，可补一句日期或改为阶段边界措辞 |
| `27-06-SUMMARY.md` | 133-135 | Evidence Record 表里的 `content_sha256 ef267c09…` / `instrument_sha256 9bab90deee27… (equals current scripts/four_arm_eval.py)` 是 2026-12-01 那一轮的 committed-only 摘要，"equals current" 现在不成立 | ℹ️ Info | 该表同轮的决策、held-out 主配对（n 20 / 0.04169955 / 1-0-19 / winner false）、default proof 与 CSV 行数都与当前 artifact 一致，只有 run-local 摘要过期；文件 frontmatter `completed: 2026-12-01` 且三节 Regeneration Note 都带日期，27-08 的范围明确不含该文件 |
| `27-04-PLAN.md` 的 artifact pattern vs `27-VERDICT.md` | — | 计划的 `contains: "Personal track"` 与报告实际小节标题 `## Personal corpus track` 不匹配 | ℹ️ Info | 字面模式不匹配，不是缺失/占位工件：小节内容完整（status ran、label、指纹、N=105、各 gate 表） |

Phase 27 修改的代码/文档文件中没有 `TBD` / `FIXME` / `XXX` 债务标记（对 `docs/benchmarking.md`、`.planning/PROJECT.md`、`27-04/27-05/27-06-SUMMARY.md`、`scripts/four_arm_eval.py` 逐个扫描，0 命中），也没有占位符或空实现流到用户可见输出。

### 排除清单（27-07 must_have 3 要求逐条点名）

本轮对全仓库扫描 `8babd7a1`（26 个文件），除四处已改写的陈述外，剩余出现都落在下列可核对的类别里：

1. **历史 PLAN 记录** —— `27-05-PLAN.md:197/:220/:261`、`27-06-PLAN.md:101/:132`、`27-07-PLAN.md`、`27-08-PLAN.md` 保留旧命令形式（那时写下、那时执行）。
2. **带 2026-12-04 注记的 UAT 记录** —— `27-UAT.md:263/:279/:280/:291/:299` 是 2026-12-01 的逐条答案，文件 `:13-19` 的 `## Evidence regeneration note (2026-12-04)` 明确声明下方数值已被取代。
3. **带日期的 STATE.md 记录** —— `:156`/`:165`（2026-11-30）、`:433`（2026-12-01）、`:450`（CI 矩阵历史），以及 `:427`（27-06 会话记录，见上方 ℹ️）。
4. **其他里程碑的历史记录** —— `25-UAT.md`、`25-SECURITY.md:126`、`26-REVIEW*.md`、`26-SECURITY.md:80`、`26-VERIFICATION.md:51`、`ROADMAP.md:72/:113` 都是 Phase 25/26 当时状态的记录；`.planning/tmp/phase-27/backup-20261204/` 是 2026-12-04 重生成前的备份。

### 供 owner 参考的说明（不是 human_verification 项）

以下两点不阻塞、也不改变 verdict，只是留给 owner 判断的记录层收尾；本轮没有任何 must-have 依赖无法自动核实的行为，因此没有 `human_verification` 项。

1. **语料批准的范围** —— 2026-12-04 的 personal 轨是在同一 operator 批准根（`ScholarCopilot-Dev`，5341 篇）上 `--run-stages` 全量重跑的，语料内容指纹已从 `ac774aa32bb394d2` 变为 `3a54adb528b4d8bc`。`27-UAT.md` Test 1 已把新指纹 / N=105 记为 `pass`；若 owner 想重新确认"批准的是这个根而不是某个快照"，可以在 27-UAT.md 追加一句。
2. **STATE.md:427 与 27-06-SUMMARY 的 run-local 摘要** —— 见 Anti-Patterns 两条 ℹ️。两者都是 `orchestrator` 拥有的历史记录文件，本阶段计划明确不改；若要统一口径，可由 orchestrator 追加日期化指针（与 27-08 的做法一致）。

### Gaps Summary

阶段目标已达成，两条上一轮的缺口都已实证关闭，没有新缺口：

1. **零改动证明（gap 1，原 11/13 的第一处失败）** —— `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src` 本轮现场 **exit 0**（112 个提交，触及这三条路径 0 个）；`51529ce6` 经 `git show --stat` 确认只改发布元数据与 `src/sif/_version.py`；其后的 15 个 `src/` 提交无一含 phase-27 标记（全历史 grep 也是 0），因此"Phase 27 自身零产品改动"这一陈述在任意 HEAD 上成立。四处陈述（docs、PROJECT.md 两处、27-05/27-06 SUMMARY 共七处证据点）全部改写到该边界并点名 `T-27-17`。

2. **记录 vs 权威 artifact（gap 2，原 11/13 的第二处失败）** —— `27-04-SUMMARY.md` 与 `27-05-SUMMARY.md` 各带顶部 `Superseded (2026-12-04)` 指针与末尾日期化 `Regeneration Note`；注记值（N=105 / -0.003665 / `3a54adb528b4d8bc` / `e23c048e6863` / `8bf3874120`）与 `bench/anchor-verdict.json` 逐项相同；两次提交都是纯插入（17 + 15 行、0 删除），2026-12-01 的原值逐字保留。

权威证据本身也重新测了一遍，没有回退：`content_sha256 e23c048e6863…` 可由我独立复算；`instrument_sha256` 等于当前 `scripts/four_arm_eval.py` 的 sha256；两次独立 `--out-dir` 复跑得到同一个 committed-only 摘要 `f613c5f2b514…`、字节一致的 CSV、逐值相同的 committed 块与 diagnostics，退出码 3；personal 轨 `status=ran`、held-out N=105（过 101 门）、`admissible_for_adopt=true`；九条件只有四条不成立，所以 verdict 仍是 `keep-default` / `sufficient` / `defaults_changed=false`，四条拒绝理由与 artifact 逐字一致；默认 `hybrid` 臂以 1e-9 复现 held-out 快照；`27-SECURITY.md` 24 个威胁全部 `closed`、`threats_open: 0`、`T-27-21` 记为 accepted risk。

---

_Verified: 2026-12-04T14:34:08Z_
_Verifier: Claude (gsd-verifier)_
