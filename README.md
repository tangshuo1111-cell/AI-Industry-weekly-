# AI Industry Weekly

面向 AI 产品团队的行业情报周报 Skill。项目由 Coding Agent 驱动：Agent 读取规则、完成语义判断，Python 流水线负责采集、清洗、校验、算分和生成 Markdown、HTML、PNG 报告。

> 当前状态：分阶段流水线可用，最终 `VALIDATE` 和统一 `run` 编排仍在建设。请由 Agent 按阶段执行，不要将 `SKILL.md` 当作独立程序运行。

## 工作方式

```text
用户提出“生成本周 AI 行业周报”
  → Agent 读取 AGENTS.md、Workflow 和 Skill
  → COLLECT：程序采集真实来源
  → Agent 生成 candidate-judgments.json
  → PREPARE：程序清洗、去重并复算候选分
  → Agent 补证并生成 event-judgments.json
  → BUILD_EVENTS：程序构建事实事件
  → Agent 生成 analysis-judgments.json
  → ANALYZE：程序复算重要性并建立证据链
  → PUBLISH：生成 MD、HTML、PNG 和来源表
  → VALIDATE：执行最终验收（尚在建设）
```

Skill 负责约束 Agent 的判断方法，不负责自行运行。正式程序入口统一为 `pipeline/weekly.py`。

## 开发环境

- Python 3.11 或 3.12
- Windows、macOS 或 Linux
- Chromium（由 Playwright 安装，用于生成 PNG）
- 可联网访问配置中的 RSS 和网页来源

## 安装

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install chromium
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install chromium
```

当前正式流程不需要 API Key。信息采集来自
`config/sources.registry.json` 中维护的固定 RSS 和网页地址。

早期版本曾试验 PrismFlowAgent、Cloudflare AI Insight Daily 和 BestBlogs
OpenAPI，目前均已退出正式运行。迁移背景见
[`docs/PLUGIN_MIGRATION.md`](docs/PLUGIN_MIGRATION.md)。

## Agent 必读顺序

1. `AGENTS.md`
2. `workflow/weekly-report.md`
3. `.agents/skills/ai-industry-weekly/SKILL.md`
4. `.agents/skills/ai-industry-weekly/references/`
5. `.agents/skills/ai-industry-weekly/references/prompts/current/`
6. 本次运行目录中的 `run-config.json`

## 快速检查

```bash
python pipeline/weekly.py preflight
python -m unittest discover -s tests -p "test_*.py"
```

`preflight` 通过表示项目契约及必要文件完整，不代表所有阶段已经完成最终验收。阶段状态以 `workflow/implementation-status.json` 为准。

## Agent 分阶段执行

创建唯一的运行 ID，例如 `2026-W32-dev`：

```bash
python pipeline/weekly.py collect --run-id 2026-W32-dev
```

Agent 根据当前 Prompt 和 `raw_news.json` 生成：

```text
runtime/runs/2026-W32-dev/candidate-judgments.json
```

然后依次执行：

```bash
python pipeline/weekly.py prepare --run-id 2026-W32-dev
python pipeline/weekly.py build-events --run-id 2026-W32-dev
python pipeline/weekly.py analyze --run-id 2026-W32-dev
python pipeline/weekly.py publish --run-id 2026-W32-dev
```

其中 `build-events` 和 `analyze` 前，Agent 还需要分别生成：

```text
event-judgments.json
analysis-judgments.json
```

不得手写新闻代替采集，也不得执行 `archive/legacy/` 中的旧脚本。

## 正式目录

| 目录 | 职责 |
|---|---|
| `.agents/skills/ai-industry-weekly/` | Agent Skill、判断规则和 Prompt |
| `workflow/` | 六阶段工作流和实现状态 |
| `pipeline/` | 正式执行代码 |
| `config/` | 来源、竞品、业务策略和运行默认配置 |
| `schemas/` | 各阶段 JSON 契约 |
| `tests/` | 分阶段测试 |
| `tools/` | 补证、巡检、审计和维护工具 |
| `runtime/runs/` | 本地运行中间产物，不提交 Git |
| `output/` | 本地报告产物，不提交 Git |

## 正式产物

```text
runtime/runs/<run-id>/
  run-config.json
  run-manifest.json
  raw_news.json
  source_health.json
  candidate-judgments.json
  candidates.json
  event-judgments.json
  events.json
  analysis-judgments.json
  analysis.json
  validation-report.json

output/official/<week>/<run-id>/
  weekly_report.md
  weekly_report.html
  weekly_report.png
  sources.json
```

## 当前开发重点

1. 完成最终 `VALIDATE` 阶段。
2. 统一 Agent 分阶段驱动契约，消除 `run` 命令与实际执行方式的歧义。
3. 将关键词主动搜索接入正式采集链路。
4. 将竞品巡检接入正式分析链路，并扩展竞品分层。
5. 补充产品发现、手机平台和用户反馈来源。

详细规则见 `AGENTS.md`，验收要求见 `ACCEPTANCE.md`。
