# 目录迁移矩阵

本轮只移动和归档，不删除用户数据。

| 原位置 | 目标位置 | 分类 | 规则 |
|---|---|---|---|
| `workspace/scripts/weekly.py` | `pipeline/weekly.py` | 正式入口 | 唯一入口 |
| 正式分层脚本 | `pipeline/<stage>/` | 正式代码 | 仅由入口调用 |
| 正式校验脚本 | `pipeline/validate/` | 正式代码 | 与阶段一一对应 |
| 分析规则辅助模块 | `pipeline/analyze/rule_assist/` | 正式代码 | 禁止写死结论 |
| 一次性审计和转换脚本 | `tools/` | 维护工具 | 不得作为正式入口 |
| `workspace/upstream/prismflow-agent/` | `vendor/prismflow-agent/` | 上游仓库 | 当前不直接参与正式运行 |
| Cloudflare 旧仓库 | `vendor/cloudflare-ai-insight-daily-legacy/` | 上游归档 | 禁止正式运行 |
| 当前正式 run | `runtime/runs/<run-id>/` | 当前运行 | 保持内容哈希 |
| 旧 run 和修复尝试 | `runtime/history/runs/` | 历史证据 | 只读回溯 |
| `workspace/history/` | `runtime/history/weeks/` | 跨周历史 | 趋势分析读取 |
| 本地 Python 和包 | `runtime/dependencies/` | 运行依赖 | 不进入交付 |
| pnpm store、缓存 | `runtime/cache/` | 可再生成 | 不进入交付 |
| 临时审阅和解包文件 | `runtime/tmp/` | 临时资料 | 不进入正式流程 |
| 正式交付 | `output/official/<week>/<run-id>/` | 正式产物 | 不覆盖 |
| 方向实验稿 | `output/experiments/<week>/<experiment-id>/` | 实验产物 | 不进入正式验收 |
| `archive/legacy/` | 原位保留 | 历史代码 | 禁止执行 |

