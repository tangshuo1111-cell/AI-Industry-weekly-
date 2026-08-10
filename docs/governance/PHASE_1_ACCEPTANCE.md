# Phase 1 验收记录

状态：`AWAITING_MANUAL_REVIEW`

## 本层目标

让任何 AI 编程 Agent 不依赖历史对话，也能找到同一入口、同一 Skill、
同一六阶段 Workflow 和同一 Prompt。

## 自动验收

以下检查均已通过：

```text
python workspace/scripts/check_phase0_baseline.py
python workspace/scripts/check_phase1_contract.py
python workspace/scripts/weekly.py preflight
```

正式 `run` 当前会在 `COLLECT` 明确阻塞，因为 Phase 2 尚未实现和验收。这是
预期行为，用于阻止 Agent 绕过分层建设并制造假完成。

## 验收回扣

| 验收项 | 结果 | 说明 |
|---|---|---|
| 能识别周报任务为 Skill 触发 | 通过 | Skill description 与 AGENTS 已固定 |
| 能找到唯一启动方式 | 通过 | `python workspace/scripts/weekly.py` |
| 六个阶段完全一致 | 通过 | AGENTS、Workflow、Skill 同步 |
| 不会选择旧脚本 | 通过 | 唯一入口规定且 legacy 禁止执行 |
| 不要求外部 LLM API Key | 通过 | 契约明确 |
| 业务和竞品范围固定 | 通过 | 三方向、四竞品 |
| Prompt 只有稳定入口 | 通过 | 仅 `prompts/current/` 活跃 |
| 数据契约已压缩为六阶段 | 通过 | 四个核心数据文件加运行/验收文件 |
| 未完成阶段能正确停止 | 通过 | `run` 在 COLLECT 返回 blocked |
| Phase 0 回归检查 | 通过 | 无旧版本重新泄漏 |
| 人工复核 | 待确认 | 等待用户确认后冻结 |

用户已确认进入 Phase 2。复读规则时发现 `trend-rule.md` 仍引用旧独立文件，
已在 Phase 2 开工前修正为 `analysis.json.signals/trends` 并重新回归检查。

## 人工复核重点

1. 六阶段名称和职责是否符合产品设计。
2. 唯一入口在建设期明确阻塞是否符合预期。
3. Prompt 使用稳定 `current` 路径、内部 VERSION 记录真实版本是否清楚。
4. 是否同意下一层只建设 COLLECT，不开始候选评分和分析。
