# AI Industry Weekly V1 Final 基线

状态：Phase 0 approved；Phase 1 更新正式入口后继续沿用  
范围：只定义正式边界，不代表后续 Workflow、采集、分析和渲染已经验收。

## 唯一正式真源

| 类别 | 正式路径 |
|---|---|
| Agent 行为契约 | `AGENTS.md` |
| Workflow | `workflow/weekly-report.md` |
| Skill | `.agents/skills/ai-industry-weekly/SKILL.md` |
| 当前 Prompt | `.agents/skills/ai-industry-weekly/references/prompts/current/` |
| 来源清单 | `config/sources.registry.json` |
| 情报策略 | `config/intelligence-policy.v1.json` |
| 运行默认 | `config/weekly-report.defaults.json` |
| 竞品清单 | `config/competitors.registry.json` |
| 正式脚本 | `workspace/scripts/` 中未归档文件 |
| 历史文件 | `archive/legacy/` |
| 上游项目 | `workspace/upstream/` |
| 运行证据 | `workspace/runs/` |
| 最终产物 | `output/` |

## 当前正式边界

1. 产品价值链固定为「事件 → 理解 → 洞察 → 信号/趋势 → 决策」。
2. 业务方向固定为 AI Agent、云手机、C 端 AI 产品。
3. 竞品固定为 ChatGPT Agent、OpenClaw、WorkBuddy、Manus。
4. 不要求外部 LLM API Key；执行当前任务的 AI 编程 Agent 负责语义判断。
5. 脚本只负责确定性工作，不得包含某周具体事件、洞察、趋势、业务结论和行动建议。
6. 所有旧 Prompt、单次 attempt 脚本、补丁脚本和写死分析脚本只能位于 `archive/legacy/`。

## Phase 0 隔离清单

### Prompt

- `v1` → `archive/legacy/prompts/v1/`
- `v1.1` → `archive/legacy/prompts/v1.1/`
- `v1.2` 内容已收口到唯一稳定入口 `prompts/current/`，具体版本记录在
  `prompts/current/VERSION`。

### 配置

- `source-catalog.v1.json` → 历史归档
- `sources.json` → 历史归档
- `sources.v1-rss.json` → 历史归档
- `sources.registry.json` → 唯一正式来源清单

### 脚本

- attempt-07 / attempt-08 一次性分析脚本 → 历史归档
- `_fix_attempt08.py` / `_enrich_competitors08.py` → 历史归档
- 写死结论分析器 → 历史归档
- 被替换的报告生成器和校验器 → 历史归档
- 临时 `_*.py` 检查脚本 → 历史归档
- Skill 内重复的 normalize / render / validate 脚本 → 历史归档

## 暂未冻结事项

以下属于后续阶段，不在 Phase 0 擅自修改：

- `AGENTS.md`、Skill 和 Workflow 仍描述旧 11 阶段流程；
- Prompt `v1.2` 尚未改名为稳定 `current`；
- 采集器仍未区分 RSS 摘要、RSS 全文、网页片段和网页正文；
- 六阶段数据 Schema 尚未建立；
- 双层评分尚未实现；
- 报告模板与 PNG 尚未重新验收。

## 变更规则

Phase 0 通过人工复核后，本文件状态改为 `FROZEN`。冻结后：

1. 新旧边界变化必须先解冻 Phase 0。
2. 禁止把 `archive/legacy/` 文件复制回正式路径后直接执行。
3. 正式路径新增 Prompt、来源真源、报告生成器或校验器时必须更新本基线并重新检查。
