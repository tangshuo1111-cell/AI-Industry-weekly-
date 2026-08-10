# 永久情报引擎已禁用

原 `build_v1_rss_intelligence.py` 已改名为
`build_v1_rss_intelligence.py.DISABLED_HARDCODED`。

每周分析应由执行 Agent 按 Skill references 规则写入
`runtime/runs/<run-id>/` 分层 JSON，不得恢复写死结论引擎。

正式发布：`pipeline/publish/publish_report.py`
验收：`pipeline/validate/`
PNG 由正式发布阶段统一渲染。
