---
name: ai-industry-weekly
description: Generate a Chinese AI industry intelligence weekly and PNG long image through a fixed six-stage, evidence-traceable workflow. Use for AI weekly reports, industry signals/trends, AI Agent, cloud-phone, consumer AI, fixed competitor analysis, and product actions. Any coding agent can execute it without an external LLM API key.
---

# AI Industry Weekly Skill

## 产品定位

本 Skill 不是新闻聚合器。它把真实来源转化为：

```text
事件 → 理解 → 洞察 → 本周信号/趋势 → 决策
```

目标是降低 AI 产品经理理解行业变化和作出产品决策的成本。主交付为
`weekly_report.png`，同时保留 MD、HTML、来源和完整证据链。

## 触发后的唯一入口

不得直接运行某个采集或分析脚本。先按根目录 `AGENTS.md` 读取规则，然后：

```text
python pipeline/weekly.py preflight
python pipeline/weekly.py run
```

如果 `run` 报告某阶段尚未实现或未通过，必须停止，不得用旧脚本绕过。

## 固定范围

业务方向仅 AI Agent、云手机、C 端 AI 产品。竞品仅 ChatGPT Agent、
OpenClaw、WorkBuddy、Manus。无证据不填充，无关系不硬关联。

## 六阶段

| 阶段 | 目的 | 正式输出 |
|---|---|---|
| COLLECT | 保存来源原始信息和内容类型 | `raw_news.json` |
| PREPARE | 摘要级复述、去重、候选评分 | `candidates.json` |
| BUILD_EVENTS | 原文补证、事件归并、事实理解 | `events.json` |
| ANALYZE | 洞察、信号/趋势、业务、竞品、行动、最终评分 | `analysis.json` |
| PUBLISH | 固定模板生成 MD/HTML/PNG | 最终四件套 |
| VALIDATE | Schema、血缘、内容和视觉验收 | `validation-report.json` |

完整顺序和门禁只以 `workflow/weekly-report.md` 为准。

## 摘要与全文

- RSS 全文：直接作为来源正文；
- RSS 摘要：原样保存，必要时翻译或压缩，不伪造“全文摘要”；
- 标题或摘要不足：候选达到门槛后才访问原文补证；
- 原文不可得：记录限制、降低置信度，不添加摘要之外的事实。

获取全文的目的不是重新总结所有文章，而是核实进入重要结论所需的事实。

## Agent 输出约束

Agent 必须读取指定上游 JSON，只写当前阶段 Schema，并为语义评分给出理由和
Evidence ID。公共血缘字段为 `input_ids`、`evidence_ids`、
`prompt_version`、`generated_at`。

事实写在 Event，判断写在 Analysis。Prompt 只允许读取
`references/prompts/current/`。程序负责总分、排序、过滤、Schema、渲染和
校验。

## 正式输入

- `config/sources.registry.json`
- `config/intelligence-policy.v1.json`
- `config/weekly-report.defaults.json`
- `config/competitors.registry.json`
- `references/*.md`
- `references/prompts/current/`
- 本次 `run-config.json`

## 正式产物

```text
runtime/runs/<run-id>/
  run-config.json
  run-manifest.json
  raw_news.json
  source_health.json
  candidates.json
  events.json
  analysis.json
  validation-report.json

output/official/<week>/<run-id>/
  weekly_report.md
  weekly_report.html
  weekly_report.png
  sources.json
```

## 用户阅读验收

一页必须回答：发生了什么、为什么值得关注、跟产品什么关系、下一步做什么。
使用大白话，禁止用抽象术语掩盖证据不足。

## 禁止

- 读取或执行 `archive/legacy/`；
- 自行选择旧脚本；
- 写死某周结论或手工补新闻；
- 用网页截断伪装摘要，或把摘要当全文；
- 修改固定范围、阶段、Schema、报告章节或视觉模板；
- 把外部 LLM API Key 作为运行前置条件。

## 建设状态

阶段是否可运行，以唯一入口 `preflight` 输出为准。未完成阶段必须明确阻塞，
不得用旧实现制造“已跑通”的假象。
