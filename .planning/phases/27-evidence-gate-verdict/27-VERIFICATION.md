---
phase: 27-evidence-gate-verdict
verified: 2026-12-04T13:31:58Z
status: gaps_found
score: 11/13 must-haves verified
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
covered_digest: "v4:sha256:7c7637b3982a59dd531036f04460cb54cbabf8ba7dfb1cc7075f41932c397bb1"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 12/12
  gaps_closed: []
  gaps_remaining:
    - "零改动证明中「src/ 自 8babd7a1 起零 diff」这一条在 HEAD 上不成立"
    - "27-04-SUMMARY.md / 27-05-SUMMARY.md 仍以 2026-12-01 的 personal 数字叙述"
  regressions:
    - "docs/benchmarking.md:457、.planning/PROJECT.md:145 与 :234 的「src/ 零改动」句子在 2026-12-03 合并 v1.3.0 之后变为不成立"
gaps:
  - truth: "零改动证明：`pyproject.toml`、`uv.lock` 与 `src/` 自 `8babd7a1` 起零 diff（27-05 must_have 第 9 条、27-06 Task 4 的契约层证据），且该结论被 docs 与 PROJECT.md 复述为事实"
    status: failed
    reason: "逐字运行 `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock src` 现在退出 1：`src/` 自 `8babd7a1` 起有 17 个文件、+613/−76 行改动，来自 16 个提交，全部是 Phase 27 之后的 v1.3.0–v1.3.4 与 quick task 工作（`51529ce6` … `bb46b5f1`），没有一个带 27 前缀；`pyproject.toml` 与 `uv.lock` 仍零 diff。Phase 27 自身的提交确实不改 `src/`，但记录与文档里的绝对陈述现在与事实相反。"
    artifacts:
      - path: "docs/benchmarking.md"
        issue: ":457 的「with `src/` zero-diff since that commit」在 HEAD 上为假"
      - path: ".planning/PROJECT.md"
        issue: ":145（`src/` … 零改动）与 :234（`src/` 自 `8babd7a1` 起零改动）在 HEAD 上为假"
      - path: ".planning/phases/27-evidence-gate-verdict/27-05-SUMMARY.md"
        issue: ":163 的 Gate Results 行把一个现在退出 1 的命令记为 exit 0，且无时间范围限定"
      - path: ".planning/phases/27-evidence-gate-verdict/27-06-SUMMARY.md"
        issue: ":16/:69/:76 以同一命令作为契约层证据"
    missing:
      - "把零改动证明的基线从 `8babd7a1` 改为 Phase 27 自身的提交区间（例如 `383cf8a6^..HEAD`），或在四处陈述里写明 `src/` 只被 Phase 27 之后的 v1.3.0–1.3.4 发布工作改动、Phase 27 本身零改动"
  - truth: "阶段记录与权威 artifact 一致：personal 数字、语料指纹与内容摘要不得与 `bench/anchor-verdict.json` 冲突"
    status: partial
    reason: "27-04-SUMMARY.md 与 27-05-SUMMARY.md 仍把 2026-12-01 的 personal 块当作当前状态叙述（held-out N=114、指纹 `ac774aa32bb394d2`、held-out delta 0.000000、tuning N=83 / -0.007695、`content_sha256` 前缀 `a672bc864453`），且没有 supersession 注记；当前 artifact 是 N=105 / `3a54adb528b4d8bc` / -0.003665 / `e23c048e6863`。docs/benchmarking.md、PROJECT.md、STATE.md、27-UAT.md、27-SECURITY.md、27-VALIDATION.md 已同步或带注记，只有这两份 SUMMARY 未处理。"
    artifacts:
      - path: ".planning/phases/27-evidence-gate-verdict/27-04-SUMMARY.md"
        issue: ":14、:38、:92、:107-109 以旧数字描述已合并的 personal 块"
      - path: ".planning/phases/27-evidence-gate-verdict/27-05-SUMMARY.md"
        issue: ":41、:127、:178 以 N=114 / 旧指纹 / 旧 digest 前缀描述 docs 小节"
    missing:
      - "在这两份 SUMMARY 顶部加一条与 27-UAT.md 同款的 supersession 注记（2026-12-04 用当前仪器重生成，personal 块为 N=105 / 3a54adb528b4d8bc，旧数字仅为本轮执行时的测量），或按新证据重写相关段落"
---

# Phase 27: Evidence Gate & Verdict 验证报告

**Phase Goal:** 用四臂评测 + 配对 bootstrap + held-out 门禁产出 adopt/keep-default verdict；`keep-default` 是有效交付。
**Verified:** 2026-12-04T13:31:58Z
**Status:** gaps_found
**Re-verification:** 前一份 27-VERIFICATION.md（2026-12-02，`passed` 12/12）没有 `gaps:` 段，因此本轮按初始模式重新确立 must-have（ROADMAP SC1–SC4 + 六份 PLAN 的 `must_haves`），不沿用旧结论；旧报告的 `261fb0575682…` / `bbb3f31b6328…` / N=114 已被 2026-12-04 的重生成取代。

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `lex` / `anchor` / `hybrid` / `hybrid+anchor` 加 `vec+anchor` 诊断臂由同一 evaluator 在同一冻结 fixture 上经 `search_fn` 注入评测，只有 `SearchOptions` 与前缀不同（EVL-01；SC1） | ✓ VERIFIED | `scripts/four_arm_eval.py:343-377` 每个臂一个 hoisted `SearchPipeline` 闭包，锚点只经 `replace(options, anchor_terms=derive_rule_anchors(query))`；`:317-327` 用 `SearchEvaluator.evaluate_per_query`；fixture 由 `FIXTURE_SHA256=90a3b065…` 守卫。artifact 的 `tracks.committed_fixture.arms.{tuning,heldout}` 与 `tracks.personal_corpus.arms` 都含五臂。`test_committed_four_arms_evaluate_on_frozen_fixture`、`test_anchor_route_equals_literal_anchor_terms` 通过 |
| 2 | 每臂每 split 报 nDCG@10、Recall@10、Hit@10，Recall@10 分母只计 `grade > 0`，并报 `vec+anchor` 的 gain gap（EVL-02；SC1） | ✓ VERIFIED | `arm_summary`（`:1296-1321`）用 `total_relevant = sum(1 for grade in item.grades.values() if grade > 0)` 调 `recall_at_k`；`src/sif/search/benchmark.py:53-61` 按 `grade > 0` 二值化。committed held-out 五臂 nDCG@10 0.75 / 0.791699562 / 0.812015899 / 0.848562362 / 0.664290155、Recall@10 0.75 / 0.8 / 0.825 / 0.875 / 0.725、Hit@10 0.75 / 0.8 / 0.85 / 0.9 / 0.85。`diagnostics.vec_anchor_gain_gap` 有 `absolute` / `relative` / `gate` / `role=diagnostic` / `enters_decision=false` / `inert_note`。`test_recall_at_10_uses_positive_grade_denominator`、`test_diagnostic_arm_gain_gap` 通过 |
| 3 | paired delta、10,000 次 seed-0 bootstrap 95% CI、N、`1/N` 噪声地板与 helped/hurt/unchanged 全部出自 `noise_gate`，常量与产品值镜像（EVL-03；SC2） | ✓ VERIFIED | `gate()`（`:385-395`）返回 `noise_gate(...).to_dict()`；`:76-80` 的 `EPSILON=0.01` / `BOOTSTRAP_RESAMPLES=10_000` / `BOOTSTRAP_SEED=0` / `SUPPRESS_BELOW=10` / `MIN_HELDOUT_FOR_EPSILON_WIN=101` 与 `src/sif/search/personal_bench.py:64,85` 一致，`test_constants_match_shipped_product_values` 钉死。artifact `reproducibility.bootstrap_resamples=10000`、`seed=0`；committed held-out 主配对 n=20、mean_delta 0.04169955、CI [0.0, 0.12509865]、floor 0.05、1/0/19 |
| 4 | per-leg × per-language、p50/p95 延迟、生成器调用数与缓存命中率如实报告；弱组被点名而不置零、缺席数据不编造（EVL-04；SC2） | ✓ VERIFIED | committed `per_leg` 按 `category` 分组（keyword / multilingual / rival 0.0，synonym 0.1667982，各 N=5、floor 0.2、`sufficient=false`）；committed `per_language.status=insufficient`（"fixture has no language field"）；personal `per_leg` title N=58 −0.006634 / body N=47 0.0、`per_language` en N=105 −0.003665、`per_leg_language` 两组、`insufficient_groups` 点名 `leg=body/language=en/length=medium` 与 `leg=title/language=en/length=long`。`latency` 分轨分臂记 p50/p95/cold_start/samples（personal 每臂 197 样本），`reproducible=false` 且不进内容摘要（`test_personal_latency_never_enters_the_content_digest`）。五臂 costs 全部 `generator_calls=0`、`cache_hits=0`、`cache_hit_rate=None`（rules 后端），未编造命中率 |
| 5 | 阶段顺序由代码强制，tuning 只筛选不决策、tie 边界严格，committed 轨永不 adopt，门禁边界可复述（EVL-03/04/05；SC2/SC3） | ✓ VERIFIED | `run_committed_track`（`:1992-2008`）先 `_assert_fixture_unchanged` → 建库 → `tuning_adequacy`，adequacy 不过直接返回 `EXIT_INSUFFICIENT` 不花四臂预算；`rank_arms`（`:490-515`）用 `round(best - mean, 6) < EPSILON` 的严格边界；`decide_anchor_default`（`:660-766`）从不读 committed winner。现场复跑 `--preflight-only`：exit 0、`passed=true`、n=36、mean_delta 0.1272458611111111、6/0/30、`heldout_read=false`、`--out-dir` 内零文件写出。committed `tuning_ranking`：hybrid+anchor 第 1（tie group 只有它，`winner_declared=true`）、anchor 第 2（among promotable 第 1）、screen `passed=true`；committed 块 `admissible_for_adopt=false`、`diagnostic_only=true` |
| 6 | 默认 `hybrid` 臂在 held-out 上以 1e-9 复现 `tests/fixtures/bench/heldout_defaults.json`，不匹配则以失败退出而不是静默继续（D-13；SC3） | ✓ VERIFIED | `default_proof`（`:1414+`）：`matches=true`、`abs_diff=0.0`、hybrid held-out nDCG@10 0.812015899 / Hit@10 0.85 与快照相同、`tolerance=1e-9`；`run_committed_track` 在 `matches=false` 时抛 `ValueError`（落在 exit 1）。`test_default_hybrid_arm_reproduces_snapshot`、`test_default_arm_snapshot_mismatch_fails_the_run` 通过；`tests/fixtures/bench` 自 `7e11372e` 起 `git diff --exit-code` 退出 0 |
| 7 | verdict 为 `keep-default` / `sufficient`、`defaults_changed=false`，九个条件齐备、四条拒绝理由点名，adopt 需要每一条同时成立（EVL-05；SC3） | ✓ VERIFIED | artifact：`decision=keep-default`、`evidence_status=sufficient`、`defaults_changed=false`、`min_heldout_for_epsilon_win=101`、`reasons=[personal_tuning_screen_failed, heldout_ci_includes_zero, heldout_mean_delta_below_epsilon, heldout_not_strictly_above_noise_floor]`。我用 artifact 自身字段独立复算了九个条件（tuning adequacy true / personal ran true / N≥101 true / tuning screen false / gate sufficient true / CI 排除 0 false / epsilon false / 严格 1/N false / committed held-out 正值 true），与 `rule.conditions` 逐项相同。`test_adopt_requires_every_condition`、`test_two_track_direction_disagreement_never_adopts`、`test_committed_track_can_never_adopt` 通过 |
| 8 | personal 轨已实跑（option A）在 held-out N≥101；insufficient 路径存在且缺席证据绝不变成 verdict；personal 块只含聚合数字，LLM 臂不进决策（EVL-01/05；D-01/04/05） | ✓ VERIFIED | artifact `tracks.personal_corpus`：`status=ran`、`role=verdict_track`、`admissible_for_adopt=true`、label `ScholarCopilot-Dev`、5341 篇、指纹 `3a54adb528b4d8bc`、模型 `Qwen/Qwen3-Embedding-0.6B`（modelscope，dim 1024）、`top_k=10`、tuning 93 / heldout 105、`saved_run_sha256=02421baf…`、`query_set_fingerprint=0d60764e75777542`；主配对 held-out −0.003665（CI [−0.010334, 0.0]，floor 0.009524，0/2/103）。`llm_generator_arm.status=not_run`、`enters_decision=false`。`insufficient_personal_block` 与 `--insufficient-reason` 存在；`test_absent_personal_corpus_is_insufficient`、`test_personal_replay_grades_by_document_id`、`test_personal_replay_refuses_a_corpus_fingerprint_mismatch`、`test_personal_replay_is_aggregate_only`、`test_personal_llm_diagnostic_arm_is_labelled_and_isolated` 通过。三份证据文件对 `/Users/` 与 `/home/` 的匹配数都是 0 |
| 9 | 三份同源 artifact（JSON 权威、CSV 与报告派生）、重跑内容摘要与 CSV 字节一致、`instrument_sha256` 等于当前脚本、落点与覆盖/合并守卫成立（EVL-01/03/05；D-14） | ✓ VERIFIED | `write_committed_artifact`（`:2637-2661`）先原子写 JSON，再由同一 artifact 的 `rows` 渲染 CSV 与报告；`artifact_paths`（`:2186-2192`）是唯一落点解析口（phase 目录下有 `27-VERDICT.md`，`bench/` 下只有 JSON 与 CSV）。我独立复算 `content_digest` = `e23c048e6863b4d490304224b8b63e6b0d98636475bcac5c1248b89637bcbbe1`，与 `reproducibility.content_sha256` 相同；`sha256(scripts/four_arm_eval.py)` = `8bf3874120ce03b8bc4cf4004426afd8fa66e490989edcbad0a63a818a07cc30` = artifact 记录的 `instrument_sha256`。两次独立 `--out-dir` 重跑都得到 `content_sha256 f613c5f2b514…`、CSV 与已提交文件字节一致、`tracks.committed_fixture` 与 `diagnostics` 与已提交 artifact 完全相等、退出码 3。CSV 与 JSON 的 56 行 × 23 列逐格比对（浮点按 6 位显示容差）0 处不一致。`merge_personal` 要求同仪器哈希；`write_committed_artifact` 在 personal 已记录且身份不同时先拒绝再写 |
| 10 | 文档把论文数值判为不可迁移并记录 LFM License 约束；四臂/门禁/gain gap/per-leg/per-language/成本/延迟/tuning/默认证明/personal 表与复现命令齐备，数字可回溯到 artifact（EVL-01..05；SC4） | ✓ VERIFIED | `docs/benchmarking.md:365-511` 的 `Anchor Four-Arm Evidence Gate (Phase 27)` 小节：决策与四条理由逐字（:367）、四臂表（:379-390）、门禁表（:396-401）、gain gap（:409-412）、per-leg 与 per-language（:420-427）、成本与延迟（:429-431）、tuning adequacy 与排名（:433-446）、默认证明（:448-457）、personal 轨（:459-484，含 N=105 / 指纹 / −0.003665 / 旧→新指纹说明）、limitation（:486-488）、论文数值不可迁移（:492）与 LFM `5 USD 10m + NOTICE（:494）、`content_sha256` 前缀 `e23c048e6863` 与仪器 `8bf3874120`（:498）、复现命令（:502-511）；Evidence Table 行（:566）。`docs/search-algorithms.md:369-375` 用过去时陈述 `keep-default` / `sufficient`；`docs/changelog.md:83` 有 runbook 与 verdict 条目。我逐行核对了四臂表、门禁表、gain gap、per-leg、personal 三张表与 committed 延迟表，全部等于 artifact 当前值；`pytest tests/test_docs.py` 23 passed |
| 11 | 本阶段不引入产品/默认行为改动：默认检索行为与 v1.2.5 一致、默认值不变，`adopt` 只是建议（SC3；EVL-05；D-12） | ✓ VERIFIED | Phase 27 的全部提交没有一个触及 `src/`、`pyproject.toml` 或 `uv.lock`（`git log --grep="27" 8babd7a1..HEAD -- src` 与 `-- pyproject.toml uv.lock` 都是 0 条）；对 `8babd7a1` 而言 `pyproject.toml` / `uv.lock` 仍零 diff，对 `v1.2.5` 的唯一差异是 owner 批准的 Python 3.10 移除（`requires-python`、classifier、<3.11 专用锁条目）。默认检索行为不变由第 6 条的 1e-9 快照复现证明，`tests/unit/search/test_anchor_injection.py` 14 passed 证明默认路径不加载锚点。artifact `defaults_changed=false`、`rule.adopt_means.v1_3_defaults_change=false` |
| 12 | 零改动证明：`pyproject.toml`、`uv.lock` 与 `src/` 自 `8babd7a1` 起零 diff；9 个 MCP 冻结路径自 `v1.2.5` 零 diff；bench fixture 自 `7e11372e` 零 diff（27-05 must_have 9、27-06 Task 4） | ✗ FAILED | 9 个 MCP 冻结路径（`src/sif/mcp/protocol.py`、`src/sif/mcp/tools.py`、两份契约测试、五份 goldens）与 bench fixture 都仍 `git diff --exit-code` 退出 0，但 `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock src` 现在退出 1：`src/` 有 17 个文件、+613/−76 行，来自 16 个 Phase 27 之后的提交（v1.3.0–v1.3.4 与 quick task），Phase 27 自身零改动。该绝对陈述被 `docs/benchmarking.md:457` 与 `.planning/PROJECT.md:145/:234` 复述为事实 → 见 gaps 第 1 条 |
| 13 | 阶段记录与权威 artifact 一致（数字、指纹、摘要） | ✗ FAILED | docs/benchmarking.md、PROJECT.md、STATE.md、27-UAT.md、27-SECURITY.md、27-VALIDATION.md 已同步到 `8bf3874120` / `e23c048e6863` / `3a54adb528b4d8bc` / N=105，且 UAT 有显式 supersession 注记；但 `27-04-SUMMARY.md` 与 `27-05-SUMMARY.md` 仍以 N=114 / `ac774aa32bb394d2` / delta 0.000000 / `a672bc864453` 叙述当次执行，与当前 artifact 冲突且无注记 → 见 gaps 第 2 条 |

**Score:** 11/13 truths verified（0 present-behavior-unverified）。六份 PLAN 共 59 条 frontmatter truths 归并到上面 13 行；ROADMAP SC1–SC4 与每个独立 must-have 主题都至少落在其中一行。

### Deferred Items

无。没有任何失败的 must-have 被排到后续里程碑阶段。（`ANC-F1` / `ANC-F3` 是 adopt 之后才可能发生的 v1.4 工作，不是本阶段 `keep-default` 交付的缺口。）

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `scripts/four_arm_eval.py` | 四臂证据 runbook、门禁语义、personal 轨、同源写入 | ✓ VERIFIED | 2835 行；`tuning_adequacy` / `default_proof` / `replay_personal_track` / `decide_anchor_default` / `merge_personal` / `artifact_paths` / `write_committed_artifact` / `render_report` 齐备；导入为 stdlib + 延迟加载 `sif`；默认路径不导入 anchor |
| `tests/unit/scripts/test_four_arm_eval.py` | 门禁边界、证明、personal、合并测试 | ✓ VERIFIED | 70 个测试全部通过（13.76s，0 skip）；含 WR-13 的 `test_committed_artifact_matches_its_recorded_digest_limitation_and_csv` |
| `bench/anchor-verdict.json` | 权威证据 | ✓ VERIFIED | 2639 行；`decision=keep-default`、`evidence_status=sufficient`、`defaults_changed=false`、personal `status=ran` N=105、五臂两 split、`diagnostics.vec_anchor_gain_gap` 齐备；仪器哈希与内容摘要均可独立复算 |
| `bench/four-arm-delta.csv` | 与 JSON 同源的逐查询配对表 | ✓ VERIFIED | 57 行（56 行 + 表头）、23 列；与 artifact `rows` 逐格 0 差异；与两次重跑字节一致 |
| `27-VERDICT.md` | 由同一 artifact 生成的报告 | ✓ VERIFIED | 首行为 GENERATED 标记；决策/理由/四臂/门禁/gain gap/tuning/默认证明/personal/limitation 齐备；无绝对路径；不在 `bench/` 下 |
| `docs/benchmarking.md` | Phase 27 证据小节、Evidence Table 行、复现命令 | ✓ VERIFIED | 见 truth 10；唯 :457 的 `src/` 零改动从句为 gaps 第 1 条所指 |
| `docs/search-algorithms.md` | `keep-default` 状态陈述 | ✓ VERIFIED | :369-375 过去时陈述并指向证据小节 |
| `docs/changelog.md` | runbook + verdict 条目 | ✓ VERIFIED | :83 |
| `.planning/PROJECT.md` | Key Decision 行 + 完成记录 | ✓ VERIFIED | 恰好一行 `Phase 27 verdict`（:233），Validated 段（:141-146）；:145 / :234 的 `src/` 零改动从句为 gaps 第 1 条所指 |
| `27-VALIDATION.md` | Manual-Only 行与签核 | ✓ VERIFIED | `status: validated`、`nyquist_compliant: true`；:314 记录 70 tests；签核齐备 |
| `27-SECURITY.md` | 威胁登记与审计 | ✓ VERIFIED | `threats_open: 0`、19 行威胁全部 `closed`；T-27-SC 引用的 `8babd7a1..HEAD -- pyproject.toml uv.lock` 仍为 0 |

`verify.artifacts` 结果：27-01 2/2、27-02 2/2、27-03 2/2、27-05 5/5、27-06 3/3；27-04 为 1/2，唯一未过项是 `27-VERDICT.md` 的 `Missing pattern: Personal track`（见 Anti-Patterns）。

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `scripts/four_arm_eval.py` | `src/sif/search/benchmark.py` | `SearchEvaluator.evaluate_per_query` / `report` / `recall_at_k` | WIRED | `:317-327`、`:1296-1321` |
| `scripts/four_arm_eval.py` | `src/sif/search/personal_bench.py` | `noise_gate`、`strictly_above_noise_floor`、`require_matching_corpus`、`resolve_saved_targets`、`evaluate_known_items` | WIRED | gate `:385-395`；决策 `:673-720`；personal 回放 `:1753+` |
| `scripts/four_arm_eval.py` | `src/sif/search/hybrid.py` | `SearchPipeline` + `SearchOptions.anchor_terms` | WIRED | `:343-377`、`:1449+`（literal 臂） |
| `scripts/four_arm_eval.py` | `scripts/harrier_eval.py` | `write_json`、`run_command`、`assert_within_scratch` | WIRED | `:2654`、`:892+`、`:1403+` |
| `scripts/four_arm_eval.py` | `src/sif/cli/commands/eval.py` | `_load_embedder` + `_search_identity_check` | WIRED | personal 回放导入 eval 命令模块 |
| `scripts/four_arm_eval.py` | `src/sif/search/anchor.py` | 可选 LLM 诊断臂 `AnchorResolver.resolve` | WIRED | `:1673+` |
| `bench/anchor-verdict.json` | `scripts/four_arm_eval.py` | `reproducibility.instrument_sha256` | WIRED | 两边同为 `8bf3874120ce…`，且等于当前脚本 sha256 |
| `bench/anchor-verdict.json` | `tests/fixtures/bench/heldout_defaults.json` | `default_proof` | WIRED | `matches=true`、abs_diff 0.0、Hit@10 0.85 |
| `docs/benchmarking.md` | `bench/anchor-verdict.json` | `content_sha256` 前缀 + 仪器前缀 | WIRED | `e23c048e6863` / `8bf3874120` 与 artifact 一致 |
| `.planning/PROJECT.md` | `docs/benchmarking.md` | Key Decisions 行引用 `anchor-verdict.json` | WIRED | :233 |
| `27-VERDICT.md` | `bench/anchor-verdict.json` | 同源生成 | WIRED | 报告值与 artifact 一致，由 `write_committed_artifact` 从同一对象渲染 |

`verify.key-links` 对每份计划都判 `all_verified`：27-01 5/5、27-02 4/4、27-03 4/4、27-04 2/2、27-05 3/3、27-06 3/3。

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `bench/anchor-verdict.json` | 四臂指标 / 门禁 / personal 块 / gain gap | 冻结 fixture → 逐查询求值 → `noise_gate` → artifact | 是 —— committed 块与 diagnostics 由两次独立重跑逐值复现；personal 块来自 operator 批准语料上的 saved run（`saved_run_sha256 02421baf…`） | ✓ FLOWING |
| `bench/four-arm-delta.csv` | 逐查询行 | 与 JSON 同一 `rows` 列表 | 是 —— 56×23 逐格 0 差异、与重跑字节一致 | ✓ FLOWING |
| `27-VERDICT.md` | 渲染表格 | 同一 artifact 经 `render_report` | 是 —— GENERATED 头 + 数值与 artifact 相同 | ✓ FLOWING |
| `docs/benchmarking.md` | 文档数值 | artifact 字段 + `content_sha256` 前缀 | 是 —— 四臂/门禁/gain gap/per-leg/personal/延迟逐行核对一致 | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| 仪器测试套件 | `.venv/bin/python -m pytest tests/unit/scripts/test_four_arm_eval.py -q --no-cov` | 70 passed in 13.76s | ✓ PASS |
| 文档 + 契约 + bench 快照 + 锚点隔离 | `.venv/bin/python -m pytest tests/test_docs.py tests/unit/mcp/test_wire_transcripts.py tests/unit/mcp/test_packaging.py tests/unit/search/test_bench_snapshot.py tests/unit/search/test_anchor_injection.py -q --no-cov` | 65 passed in 2.61s（23 + 13 + 15 + 14） | ✓ PASS |
| committed 轨可复现（两次独立 `--out-dir`） | `.venv/bin/python scripts/four_arm_eval.py --track committed --out-dir <mktemp>` ×2 | 两次都得到 `content_sha256 f613c5f2b514…`；committed 块与 diagnostics 与已提交 artifact 完全相等；CSV 字节一致；exit 3（证据不足，符合预期） | ✓ PASS |
| 同源 CSV vs JSON | 56 行 × 23 列逐格比对（浮点按 CSV 6 位显示容差） | 0 处不一致 | ✓ PASS |
| tuning 前置只读且不写文件 | `four_arm_eval.py --track committed --preflight-only --json --out-dir <tmp>` | exit 0；n=36、mean_delta 0.1272458611111111、6/0/30、`heldout_read=false`；目录内 0 个文件 | ✓ PASS |
| 内容摘要与仪器哈希 | 独立复算 `content_digest` + `shasum -a 256 scripts/four_arm_eval.py` | `e23c048e6863…` 与 `8bf3874120ce…` 均与 artifact 记录相同 | ✓ PASS |
| 契约与 fixture 零 diff | 9 个 MCP 冻结路径 vs `v1.2.5`；`7e11372e..HEAD -- tests/fixtures/bench` | 两条都 exit 0 | ✓ PASS |
| 零改动证明（逐字） | `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock src` | **exit 1**；`src/` 17 files, +613/−76（16 个 Phase 27 之后的提交） | ✗ FAIL |
| 证据文件不含绝对路径 | 对 JSON / CSV / 报告 / docs 计 `/Users/` 与 `/home/` | 全部 0 匹配 | ✓ PASS |
| 决策覆盖门禁 | `gsd_run query check.decision-coverage-verify` | `total 14, honored 14, not_honored []` | ✓ PASS |

### Probe Execution

不适用 —— 本阶段没有声明 `scripts/*/tests/probe-*.sh`，PLAN 与 SUMMARY 也未引用任何 probe 脚本；证据是已提交 artifact 加仪器测试套件与上面三次独立复跑。

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/unit/scripts/test_four_arm_eval.py` | EVL-01…05 | 70 | 0 | No —— 期望值手工钉死；`test_artifact_and_csv_are_same_source` 比较的是"派生文件 vs 其来源"，这正是被测契约；`test_committed_artifact_matches_its_recorded_digest_limitation_and_csv` 用独立复算的 `content_digest` 校验已提交证据 | Value / Behavioral | PASS |
| `tests/test_docs.py` | EVL-01/05（文档） | 23 | 0（4 处 `pytest.skip` 只在生成文档缺失时触发，本次均未触发） | No | Value | PASS |
| `tests/unit/mcp/test_wire_transcripts.py`, `test_packaging.py` | 契约冻结 | 13 | 0 | No | Value / Behavioral | PASS |
| `tests/unit/search/test_bench_snapshot.py` | EVL-03（默认证明） | 15 | 0 | No | Value | PASS |
| `tests/unit/search/test_anchor_injection.py` | SC3（默认路径隔离） | 14 | 0 | No | Behavioral | PASS |

**Disabled tests on requirements:** 0。**Circular patterns detected:** 0。**Insufficient assertions:** 0。期望值来源：VALID —— 快照与 fixture 早于本阶段且零 diff，artifact 由本轮三次独立复跑逐值复现。

### Decision Coverage

`check.decision-coverage-verify`：`skipped: false, blocking: false, total: 14, honored: 14, not_honored: []` —— 所有可追踪的 CONTEXT.md 决策都由已交付工件兑现（非阻塞）。

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| EVL-01 | 27-01, 27-03, 27-04, 27-05, 27-06 | 四臂可在同一 fixture 上经 `search_fn` 注入评测 | ✓ SATISFIED | 五个臂闭包；两轨 arms 齐备；literal 模式等价；personal 回放 |
| EVL-02 | 27-01, 27-03, 27-05, 27-06 | 新增 Recall@10 + `vec:`+anchor 诊断臂 gain gap | ✓ SATISFIED | `recall_at_k` 的 `grade > 0` 分母；`diagnostics.vec_anchor_gain_gap`（绝对/相对/配对 gate），文档与 `test_diagnostic_arm_gain_gap` 覆盖 |
| EVL-03 | 27-01 … 27-06 | paired delta、10,000 次 bootstrap 95% CI、N/`1/N` 地板、helped-hurt-unchanged | ✓ SATISFIED | 全部 gate 由 `noise_gate` 产出；常量镜像测试；两次重跑同一摘要 |
| EVL-04 | 27-01 … 27-06 | per-leg × per-language、p50/p95、生成器调用数与缓存命中率 | ✓ SATISFIED | 两轨分组 gate；latency 块；如实记零；弱组点名 |
| EVL-05 | 27-01 … 27-06 | 只有 tuning + held-out（0.01 且 CI 排除 0）才讨论升默认；否则 `keep-default` 且默认值不变 | ✓ SATISFIED | 九条件决策；`keep-default` / `sufficient`；`defaults_changed=false`；本阶段零产品改动 |

无 ORPHANED：REQUIREMENTS.md 只把 EVL-01…EVL-05 映射到 Phase 27，五个 ID 都被计划声明（27-01 五个全包；27-02 覆盖 EVL-03/04/05；27-04 覆盖 EVL-01/03/04/05）。

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `docs/benchmarking.md` | 457 | "with `src/` zero-diff since that commit" 在 HEAD 上为假 | ⚠️ Warning | 已在 gaps 第 1 条结构化（记录与文档的零改动绝对陈述） |
| `27-04-SUMMARY.md` / `27-05-SUMMARY.md` | 见 gaps | 以 2026-12-01 的 N=114 / 旧指纹 / 旧 digest 当作当前状态，且无 supersession 注记 | ⚠️ Warning | 已在 gaps 第 2 条结构化 |
| `27-04-PLAN.md` 的 artifact pattern vs `27-VERDICT.md` | — | 计划的 `contains: "Personal track"` 与报告实际小节标题 `## Personal corpus track` 不匹配，`verify.artifacts` 报 `Missing pattern` | ℹ️ Info | 字面模式不匹配，不是缺失/占位工件：小节内容完整（status ran、label、指纹、N=105、各 gate 表） |
| `27-REVIEW-DISPOSITION.md` | — | 剩余 6 条 Info 级评审发现（如 off-POSIX redaction 覆盖面、stage 表可恢复性边界） | ℹ️ Info | 记录在案的建议性质量项，不否定任一 must-have 或 verdict |

Phase 27 修改的代码/文档文件中没有 `TBD` / `FIXME` / `XXX` 债务标记，也没有占位符或空实现流到用户可见输出。

### Human Verification Notes

不是 `human_needed`（gaps_found 优先），但下列人工判断点建议 owner 过目：

1. **语料批准是否仍然成立** —— 2026-12-04 的 personal 轨是在同一 operator 批准根（`ScholarCopilot-Dev`，5341 篇）上 `--run-stages` 全量重跑的，但语料内容已变（指纹 `ac774aa32bb394d2` → `3a54adb528b4d8bc`）。`27-UAT.md` Test 1 已把新指纹 / N=105 记为 `pass`；如需重新确认"批准的是这个根而不是某个快照"，由 owner 决定。
2. **两条 gaps 的修法** —— 两条都是文档/记录层的一行级修订（或由 owner 记一条 override），不涉及实现代码。

### Gaps Summary

阶段目标本身已经达成，证据真实且可复现：`bench/anchor-verdict.json` 由当前仪器 `8bf3874120…` 生成，内容摘要 `e23c048e6863…` 可由我独立复算；两次独立 `--out-dir` 重跑复现出同一个 committed-only 摘要 `f613c5f2b514…`、字节一致的 CSV 与逐值相同的 committed 块 / diagnostics，退出码 3；personal 轨 `status=ran`、held-out N=105（过 101 门）、`admissible_for_adopt=true`；九条件只有四条不成立，所以 verdict 仍是 `keep-default` / `sufficient`、`defaults_changed=false`，四条拒绝理由与 artifact 逐字一致；默认 `hybrid` 臂以 1e-9 复现 held-out 快照；Phase 27 自身没有任何提交触及 `src/`、`pyproject.toml`、`uv.lock`。

两条缺口都在"记录与真实仓库状态不一致"这一层：

1. **零改动证明的基线过期。** `src/` 自 `8babd7a1` 起已被 Phase 27 之后的 v1.3.0–1.3.4 发布工作改动了 17 个文件（+613/−76，16 个提交，无一属于 Phase 27），所以逐字命令现在退出 1，而 `docs/benchmarking.md:457`、`.planning/PROJECT.md:145/:234` 仍把它当作当前事实，`27-05/27-06-SUMMARY` 也把它记为 exit 0。修法是把证明基线换成 Phase 27 自身的提交区间，或在这几处注明 `src/` 只被阶段之后的发布工作改动。
2. **两份 SUMMARY 未同步。** `27-04-SUMMARY.md` 与 `27-05-SUMMARY.md` 仍以 N=114 / `ac774aa32bb394d2` / delta 0.000000 / `a672bc864453` 描述当前 personal 证据；权威 artifact 是 N=105 / `3a54adb528b4d8bc` / −0.003665 / `e23c048e6863`。补一条与 `27-UAT.md` 同款的 supersession 注记即可。

若 owner 认为这两条属于"阶段完成后由其他工作导致的记录漂移"、愿意显式接受，可在本文件 frontmatter 追加 `overrides:` 条目（`must_have` 为第 12 条的零改动证明；`reason` 写 `src/` 仅由 Phase 27 之后的 v1.3.0–1.3.4 改动、Phase 27 自身零产品改动；并填 `accepted_by` / `accepted_at`）。在此之前，本阶段按 `gaps_found` 处理。

---

_Verified: 2026-12-04T13:31:58Z_
_Verifier: Claude (gsd-verifier)_
