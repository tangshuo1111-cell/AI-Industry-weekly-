# 六阶段数据契约

公共血缘字段：`input_ids`、`evidence_ids`、`prompt_version`、
`generated_at`。详细 JSON Schema 在对应阶段实现和验收时冻结。

| 阶段 | 正式文件 | 职责 |
|---|---|---|
| COLLECT | `raw_news.json` | 来源原始内容与内容类型；Schema：`schemas/raw-news.collect.v1.schema.json` |
| PREPARE | `candidates.json` | 去重、事情复述、候选评分、补证状态 |
| BUILD_EVENTS | `events.json` | 归并事件、事实、证据和内容限制 |
| ANALYZE | `analysis.json` | 洞察、信号/趋势、业务、竞品、行动、最终评分 |
| PUBLISH | MD/HTML/PNG/`sources.json` | 固定报告输出 |
| VALIDATE | `validation-report.json` | 总体验收 |

每次运行还必须包含 `run-config.json`、`run-manifest.json`；采集可附带
`source_health.json`。

下游不得回写上游文件。旧的 `normalized_news.json`、
`event_understanding.json`、`insights.json`、`weekly_signals.json`、
`trends.json`、`business_analysis.json`、`competitor_scan.json` 和
`actions.json` 不再是 V1 Final 正式接口。
