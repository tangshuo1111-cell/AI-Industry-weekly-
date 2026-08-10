# Weekly Report Workflow（唯一执行顺序）

状态：V1 Final 六阶段契约。任意 Agent 必须按顺序执行，不得跳步、并行改写
相邻阶段或绕过唯一入口。

## 0. 启动与恢复

1. 按 `AGENTS.md` 必读顺序加载规则。
2. 运行 `python pipeline/weekly.py preflight`。
3. 从运行默认创建本次 `run-config.json` 和 `run-manifest.json`。
4. 若恢复失败运行，只能从最后一个通过验收的冻结阶段继续。

配置缺失或规则不一致时立即停止。

## 1. COLLECT｜采集

目标：如实保存来源提供的原始信息，不做相关性和行业判断。

执行：

1. 读取唯一来源清单。
2. 采集标题、URL、来源名、发布时间及 Feed 提供的内容。
3. 内容类型只能是 `rss_full_text`、`rss_summary`、`title_only`、
   `web_full_text`、`web_excerpt`。
4. 内容来源只能是 `source_provided`、`page_extracted`、
   `agent_generated`。
5. 保留来源原文或摘要，不覆盖、不改写。
6. 记录每个来源成功、失败、降级和条数。

输出：

```text
raw_news.json
source_health.json
```

门禁：采集失败不得生成虚假条目；网页开头截断不得标为摘要或正文；
`raw_news.json` 写入后不可由下游改写。

## 2. PREPARE｜候选准备

目标：用标题、RSS 摘要和基础元数据筛出值得补证的候选。

执行：

1. 时间过滤、字段标准化、URL 规范化和精确去重。
2. 生成不增加事实的简短事情复述。
3. 给出候选评分分项、理由和证据，由程序复算 `provisional_score`。
4. 达到门槛的候选进入原文补证名单；低分项记录淘汰原因。

输出：

```text
candidates.json
```

门禁：候选评分只决定是否补证，不能直接决定最终 TOP；来源摘要与 Agent
复述分字段保存；无 URL、发布时间、来源名的条目不得进入候选。

## 3. BUILD_EVENTS｜事件构建

目标：为高价值候选补证，并归并成可核验事件。

执行：

1. 按“原文 → 官方公告/产品页 → 可靠交叉来源 → RSS 摘要”补证。
2. 获取不到全文时记录 `content_limitations`，不得假装读过全文。
3. 按主体、产品、核心动作、时间和事实归并同一事件。
4. 同一事件多家转载只形成一个 Event。
5. 在 Event 内保存纯事实理解和全部证据关系。

输出：

```text
events.json
```

门禁：`facts` 只能陈述可验证事实；不同厂商或能力变化不得按主题捆包；
没有证据的事件不得输出。

## 4. ANALYZE｜情报分析

目标：基于冻结 Event 形成洞察、信号/趋势、业务、竞品和行动。

执行：

1. Insight 解释事件背后的变化，不重复标题。
2. Signal 必须满足本周多事件、多主体、同方向。
3. Trend 还需多周历史验证；不足时只能称为 Signal。
4. Business 只分析三个固定业务方向。
5. Competitor 只分析四个固定竞品，并保留专项巡检记录。
6. Action 必须包含验证方法、成功标准和输出物。
7. Agent 给出最终评分分项、理由和证据，程序复算总分与排序。

输出：

```text
analysis.json
```

门禁：每条判断引用 Event 和 Evidence；单事件不能称为趋势；无关业务写
“暂无明显业务影响”；无可信竞品动态写“本周未发现高可信重大动态”；
不得为了凑 TOP 数量降低门槛。

## 5. PUBLISH｜发布

目标：按固定模板生成报告，不新增分析结论。

固定章节：

1. 本周核心判断
2. 重点事件与事件理解
3. 行业洞察
4. 本周信号 / 趋势
5. 业务决策
6. 竞品判断
7. 行动建议
8. 证据来源

输出：

```text
weekly_report.md
weekly_report.html
weekly_report.png
sources.json
```

门禁：发布器只读取 `events.json` 和 `analysis.json`；不得在模板或脚本中
补写结论；新产物不得覆盖历史运行。

## 6. VALIDATE｜总验收

唯一校验器检查文件与 Schema、来源、时间窗、内容类型、全链路血缘、双层
评分、事实与判断、趋势/业务/竞品/行动门槛、报告章节及 PNG 视觉质量。

输出：

```text
validation-report.json
run-manifest.json
```

最终状态只能是 `passed`，或包含 `stage`、`error`、`stopped_at` 的 `failed`。

## 阶段冻结规则

每一阶段通过后记录输入/输出校验值，在 manifest 标记 `passed`，下游只读
该阶段产物。如需修改，先解冻本层，再重跑本层及全部下游验收。
