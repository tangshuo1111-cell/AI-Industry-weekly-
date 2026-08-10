# Phase 0 验收记录

状态：`APPROVED`（用户确认后已进入 Phase 1）  
范围：版本清理与唯一基线。尚未开始 Phase 1。

## 自动检查结果

运行：

```text
workspace/tools/python/python.exe workspace/scripts/check_phase0_baseline.py
```

结果：`passed`

检查到：

- 当前有效 Prompt 版本：仅 `v1.2`
- 当前正式配置：4 个唯一真源文件
- 正式脚本目录未发现 attempt、补丁或已知写死分析脚本
- 正式行为文件没有调用 `archive/legacy/`

## 验收回扣

| 验收项 | 结果 | 说明 |
|---|---|---|
| 正式区域只有一个 Workflow | 通过 | `workflow/weekly-report.md` |
| 正式区域只有一个 Skill | 通过 | `.agents/skills/ai-industry-weekly/SKILL.md` |
| 正式 Prompt 只暴露一个版本 | 通过 | 仅 `v1.2` 包含文件 |
| 重复来源配置退出正式目录 | 通过 | 仅 `sources.registry.json` 保留 |
| attempt / fix / enrich 退出正式路径 | 通过 | 已移至 `archive/legacy/scripts/` |
| 写死分析器退出正式路径 | 通过 | 已移至 `archive/legacy/scripts/hardcoded/` |
| 旧文件可恢复而非删除 | 通过 | 全部保留在 `archive/legacy/` |
| 正式文件不引用历史归档 | 通过 | 自动检查已覆盖 |
| 核心文件有基线校验值 | 通过 | `phase0-baseline.sha256.json` |
| Git 修改历史可用 | 未通过 | 项目存在 `.git`，但当前环境找不到 Git 可执行程序 |
| 人工确认正式/历史边界 | 待确认 | 等待用户复核本记录和基线清单 |

## 已知但未在本阶段修改的问题

1. 当前 `AGENTS.md`、Skill、Workflow 仍是旧 11 阶段流程。
2. 数据契约仍是多文件旧结构，尚未压缩为六阶段结构。
3. Prompt `v1.2` 尚未建立稳定的 `current` 入口。
4. 采集内容类型、双层评分、报告模板均未开始修改。

这些问题属于 Phase 1 及后续阶段，Phase 0 不跨层处理。

## 人工复核建议

请重点确认：

1. `archive/legacy/` 中被隔离的内容是否确实不应再进入正式执行。
2. `V1_FINAL_BASELINE.md` 中列出的唯一真源是否符合预期。
3. 是否同意 Phase 0 在补齐 Git 工具后冻结，随后进入 Phase 1。
