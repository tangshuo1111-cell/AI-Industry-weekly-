# AI Industry Weekly — Agent 唯一行为契约

任意 AI Coding Agent（Codex、Cursor、Claude Code 等）接到“生成本周 AI
行业动态周报”或同义任务时，必须遵守本文件。本文件只定义入口、边界和
门禁；执行细节以唯一 Workflow 和 Skill references 为准。

## 唯一触发与入口

触发语义：生成 AI 行业周报、行业信号/趋势、AI Agent/云手机/C 端 AI
产品影响、固定竞品动态或 PNG 长图。

唯一命令入口：

```text
python pipeline/weekly.py <command>
```

正式运行最终只允许 `python pipeline/weekly.py run`；建设期间可运行
`python pipeline/weekly.py preflight`。不得绕过入口自行选择脚本。

## 强制读取顺序

1. `AGENTS.md`
2. `workflow/weekly-report.md`
3. `.agents/skills/ai-industry-weekly/SKILL.md`
4. `.agents/skills/ai-industry-weekly/references/` 下全部正式规则
5. `.agents/skills/ai-industry-weekly/references/prompts/current/`
6. 本次运行目录的 `run-config.json`

缺任一项必须停止，并把停点写入 `run-manifest.json`。不得凭记忆跳步。
`archive/legacy/` 只用于历史追溯，禁止读取为正式规则或执行其中脚本。

## 唯一六阶段 Workflow

```text
COLLECT → PREPARE → BUILD_EVENTS → ANALYZE → PUBLISH → VALIDATE
```

上一阶段没有通过 Schema 和阶段验收，不得进入下一阶段。阶段通过后视为
本次运行的冻结输入；下游不得反向改写上游文件。

## Agent 与程序的职责

程序负责采集、时间过滤、URL 标准化、精确去重、内容类型标记、评分公式、
总分、排序、Schema、血缘检查及报告渲染。

Agent 只负责受规则约束的语义判断：业务相关性、事件归并、事实理解、洞察、
信号/趋势、业务、竞品和行动。Agent 只能写指定 JSON 字段，不能自由增加
阶段、文件、业务方向或报告章节。

## MUST

1. 六阶段产物固定为：
   `raw_news.json`、`candidates.json`、`events.json`、`analysis.json`、
   `run-manifest.json`、`validation-report.json`。
2. 公共血缘字段固定为：
   `input_ids`、`evidence_ids`、`prompt_version`、`generated_at`。
3. 每条派生结论必须回溯到 `raw_news.json`；不得手写新闻替代采集。
4. 来源摘要、网页片段和完整正文必须明确区分。
5. 事实与判断分离：Event 内先保存事实，Analysis 才允许形成判断。
6. 业务仅 AI Agent、云手机、C 端 AI 产品；竞品仅 ChatGPT Agent、
   OpenClaw、WorkBuddy、Manus。
7. 无证据写“本周未发现高可信重大动态”或“暂无明显业务影响”。
8. 每次阶段切换更新 `run-manifest.json`；失败也记录错误与停点。
9. 最终运行唯一校验器并人工视觉检查 PNG。
10. 一页回答发生了什么、为何重要、跟产品什么关系、下一步做什么。

## MAY

1. 在规则范围内判断事件归并、洞察和本周信号资格。
2. 对失效 RSS 降级为网页定向巡检，但必须记录采集方式和状态。
3. 在不改变事实的前提下翻译或压缩来源摘要。
4. 原文不可获取时保留摘要级候选，但必须降低证据等级并标明限制。

## MUST NOT

1. 预置事件、洞察、趋势、业务、竞品、行动或分数，再反向匹配证据。
2. 跳步、跨层补内容或让下游脚本回写上游 JSON。
3. 用正文截断伪装摘要，或把 RSS 摘要声称为已读全文。
4. 编造来源没有的事实，或倒推回填评分与证据。
5. 单条事件定义趋势；同一事件多家转载计算为独立证据。
6. 为凑数量、来源比例或栏目降低质量门槛。
7. 自行修改业务范围、竞品、Schema、输出章节或视觉模板。
8. 执行 `archive/legacy/` 中的历史脚本。
9. 建设 Web 后台、数据库、用户系统、多 Agent Runtime、MCP 平台、
   发布机器人。
10. 要求外部 LLM API Key 作为前置条件。

## 阻塞门禁

- 没有真实 URL、发布时间和来源名，不得进入 `candidates.json`。
- 没有事实和证据，不得进入 Event 或 Analysis。
- 只取得摘要时，不得生成摘要之外的事实。
- Insight 不得跨不相关事件硬凑。
- 未通过上一步验收，不得继续。

## 唯一真源

| 类别 | 文件 |
|---|---|
| 来源 | `config/sources.registry.json` |
| 情报策略 | `config/intelligence-policy.v1.json` |
| 运行默认 | `config/weekly-report.defaults.json` |
| 竞品 | `config/competitors.registry.json` |
| Prompt | `.agents/skills/ai-industry-weekly/references/prompts/current/` |
| 规则 | `.agents/skills/ai-industry-weekly/references/*.md` |
| Workflow | `workflow/weekly-report.md` |
