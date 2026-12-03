# SIF 开发进度：v1.2 已交付，当前停在 1.2.5，下一里程碑未规划 {#sif-progress}

三个里程碑 v1.0 / v1.1 / v1.2 全部交付并归档，当前版本 1.2.5（2026-11-27）；发布后又完成四个补丁版本和一轮搜索正确性修补，质量门全绿，v1.3 尚未立项。

- 26 个阶段、150 个计划全部交付：v1.0（11 阶段 / 68 计划）、v1.1（7 / 27）、v1.2（8 / 55）[](source:state)
- v1.2.0 之后 168 个提交：补丁 1.2.1 → 1.2.5 加 Phase 19 gap round，重新验证 passed，UAT 18/18[](source:state)
- 质量门全绿：3321 个用例、覆盖率 95.03%（门槛 90%）、`ruff` / `ruff format` / `ty` 通过 [](source:state)
- 三件遗留事已有记录：MCP Registry 公开 listing、Windows 完整支持、GGUF 模型臂，均为决策性推迟

@answer scope="v1.0 → v1.2.5 · 日期为发布日精度 · 来源 .planning/STATE.md 与 docs/CHANGELOG.md"
@meta locale=zh-CN

@source state title=".planning/STATE.md（规划状态）" path=.planning/STATE.md
@source changelog title="docs/CHANGELOG.md（发布记录）" path=docs/CHANGELOG.md
@source version title="src/sif/_version.py（当前版本号）" path=src/sif/_version.py lines=1:3

## 发布时间线 {#timeline}

@timeline id=releases title="发布历史（2026-04 → 2026-11）"
| lane ship | 里程碑交付 |
| lane patch | 发布后修补 |
| start | 2026-04-14T00:00:00+08:00 | v1.0 开工 | ship | action |
| v10 | 2026-11-07T00:00:00+08:00 | v1.0 交付（11 阶段 / 68 计划） | ship | change |
| v11 | 2026-11-12T00:00:00+08:00 | v1.1 交付（7 阶段 / 27 计划） | ship | change |
| v12 | 2026-11-18T00:00:00+08:00 | v1.2 交付，1.2.0 发布到 PyPI | ship | change |
| p121 | 2026-11-18T06:00:00+08:00 | 1.2.1：torch 下限与 issue #4 修复 | patch | action |
| p122 | 2026-11-19T00:00:00+08:00 | 1.2.2：Windows 可移植性修补 | patch | action |
| p124 | 2026-11-26T00:00:00+08:00 | 1.2.4：golden 快照浮点容差 | patch | action |
| now | 2026-11-27T00:00:00+08:00 | gap round 验证通过，1.2.5 发布 | patch | recovery |

时间点只到日期精度；同日事件按时序错开小时以便阅读。[](source:changelog)

## 三个里程碑对比 {#milestones}

| 里程碑 | 规模 | 交付日 | 主题 |
| --- | --- | --- | --- |
| v1.0 | 11 阶段 / 68 计划 | 2026-11-07 | 基础引擎：BM25 + 向量 + 混合检索 |
| v1.1 | 7 阶段 / 27 计划 | 2026-11-12 | 实时索引与搜索质量 |
| v1.2 | 8 阶段 / 55 计划 | 2026-11-18 | 搜索精度与 Agent 体验 |

## v1.2 交付了什么 {#v12-scope}

@tree id=v12-capabilities title="v1.2 能力面（阶段 17–24）"
| root | v1.2 交付能力 | - |
| search | 搜索精度 | root |
| agent | MCP 与集成 | root |
| embed | Embedding 与模型 | root |
| eng | 工程与发布 | root |
| eval | `sif eval --personal` 个人评测 | search |
| dym | rapidfuzz 拼写建议 | search |
| title | 标题加权 FTS 重建 | search |
| page | `--offset` 分页与 per-chunk 去重 | search |
| mcp | SDK v2 七工具服务器 | agent |
| daemon | `mcp daemon` 与传输安全 | agent |
| plugin | Claude Code plugin / marketplace | agent |
| ident | embedder identity 缓存桶 | embed |
| crumb | chunk breadcrumb 覆盖层 | embed |
| pull | `sif models pull` 模型拉取 | embed |
| ci | 8-cell CI 矩阵（py3.10–3.13） | eng |
| oidc | OIDC trusted publishing | eng |
| hygiene | 死代码层删除与卫生守卫 | eng |

## 发布后修补了什么 {#patch-round}

@steps id=patch-steps
| p121 | 1.2.1（11-18） | torch 依赖下限上调；修复 GitHub issue #4 的 L2 范数门提前中止；CI 矩阵调整 |
| p122 | 1.2.2（11-19） | Windows conda 环境验证与可移植性守卫 |
| p124 | 1.2.4（11-26） | SC1 golden 快照容忍 1-ULP 浮点漂移 |
| gap | Phase 19 gap round（11-27） | `--min-score` 改为对显示分做精确阈值比较；help / MCP 文本写明分数标尺；per-chunk 机器格式布局确认；重新验证 passed，UAT 18/18 |
| p125 | 1.2.5（11-27） | 版本号提升、文档再生成；评测脚本归档路径修复收尾（WR-04） |

## 质量门现状 {#quality}

@facts id=quality-facts
| 测试用例（当前收集） | 3321 个 |
| v1.2 收官运行 | 3234 通过 / 1 跳过 |
| 覆盖率 | 95.03%，门槛 `fail_under=90` |
| 静态检查 | `ruff` / `ruff format` / `ty` 全绿 |
| CI 矩阵 | ubuntu / macos × py3.10–3.13，共 8 格 [](source:state)

## 下一步与遗留事项 {#next}

- [ ] 规划下一个里程碑：v1.3 未立项，可用 `/gsd-new-milestone` 启动
- [ ] MCP Registry 公开 listing：维护者 `mcp-publisher login github` 后运行 `python scripts/publish_registry.py --publish`
- [ ] 复核三项推迟决策仍然有效：Windows 完整支持推迟到 v2、GGUF 臂条件后续 MODEL-F1、Harrier 维持 `keep-qwen3` [](source:state)

当前版本号 1.2.5 定义在 `src/sif/_version.py`。 [](source:version)
