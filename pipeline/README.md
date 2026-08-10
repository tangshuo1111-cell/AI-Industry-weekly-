# Pipeline

本目录只放正式六阶段流水线。唯一入口是 `pipeline/weekly.py`。

| 目录 | 输入 | 输出 |
|---|---|---|
| `collect/` | 来源注册表、运行配置 | `raw_news.json`、`source_health.json` |
| `prepare/` | `raw_news.json`、Agent 判断 | `candidates.json` |
| `events/` | 候选、原文证据、Agent 判断 | `events.json` |
| `analyze/` | 事件、Agent 判断、评分规则 | `analysis.json` |
| `publish/` | 事件和分析 | MD、HTML、PNG、来源表 |
| `validate/` | 各阶段产物 | 验收结果 |

一次性实验、插件审计和历史生成器不得放入本目录。

