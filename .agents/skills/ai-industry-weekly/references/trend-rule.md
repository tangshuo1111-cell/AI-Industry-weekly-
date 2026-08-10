# 本周信号与行业趋势（两级）

## 本周信号（一等公民）

条件：本周时间窗内 + **多事件** + **多主体** + **同方向**。  
输出到 `analysis.json.signals`，标题前缀“本周信号：”。

## 行业趋势

条件：多周连续 + 读取历史周数据验证 + 多事件 + 多来源 + 同方向。  
输出到 `analysis.json.trends`。无历史周数据 → **不得输出行业趋势**，
只输出本周信号。

历史周归档目录：`runtime/history/weeks/<YYYY-Www>/`（由 `tools/archive_week_history.py` 写入）。  
索引：`runtime/history/weeks/index.json`。  
**从 2026-W31 起**具备跨周资格；可用 `rule_assist/load_history_for_trends.py` 检查 `trend_eligible`。

## 红线

- 单个事件既不能叫信号也不能叫趋势。
- 同一事件多家转载只算一个证据。
- 不足时明确不输出，或只保留本周信号。
