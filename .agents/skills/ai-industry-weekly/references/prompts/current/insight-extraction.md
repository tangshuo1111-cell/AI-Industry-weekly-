# Insight Extraction Prompt v1.2

依据 `events.json` 的事实理解写入 `analysis.json.insights`。先事实后判断；
一条洞察只对应真正相关事件，禁止跨独立厂商硬凑。大白话，禁用
“赋能/重塑/演进/底座/范式/生态/闭环/标志着”。输出 Event ID、
Evidence ID、置信度及 `scoring-rule.md` 规定的最终评分分项、理由和证据。
