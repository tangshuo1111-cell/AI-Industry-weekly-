# 项目目录治理总报告

完成时间：2026-07-30

## 结果

目录治理已完成。正式代码、运行数据、正式输出、实验输出、上游插件、维护工具和历史文件已经分层。

本轮没有删除实际业务文件；仅删除了迁移后确认不含文件的空目录。

## 阶段验收

| 阶段 | 状态 | 结果 |
|---|---|---|
| 0. 冻结基线 | 通过 | 入口、8项测试及5个核心文件哈希已记录 |
| 1. 迁移矩阵 | 通过 | 所有一级目录和重点文件已分类 |
| 2. 目标骨架 | 通过 | 建立 `pipeline/runtime/vendor/tools/output` 分层 |
| 3. Pipeline 收敛 | 通过 | 唯一入口改为 `pipeline/weekly.py`，六阶段脚本分目录 |
| 4. 插件治理 | 通过 | PrismFlowAgent 与 Cloudflare 旧仓库统一进入 `vendor/` |
| 5. 运行数据治理 | 通过 | 当前 run 与11组历史尝试分离 |
| 6. 输出治理 | 通过 | 正式交付与两张实验图分离 |
| 7. 依赖和缓存 | 通过 | Python、pnpm 缓存、临时文件进入 `runtime/` |
| 8. README | 通过 | 根目录及 Pipeline、Runtime、Vendor、Output、Archive、Tools 均有说明 |
| 9. 回归 | 通过（保留一项旧数据说明） | 入口、测试、编译、冻结哈希、PREPARE/EVENTS/ANALYZE/PUBLISH 校验通过 |

## 回归证据

- `pipeline/weekly.py preflight`：通过。
- Python `unittest`：8/8 通过。
- 离线 COLLECT fixture：通过，且验证不可覆盖。
- Python compileall：通过。
- PREPARE 校验：通过。
- BUILD_EVENTS 校验：通过。
- ANALYZE 校验：通过。
- PUBLISH 校验：通过。
- 正式 PNG：1080 × 8837，视觉产物原哈希不变。
- `raw_news.json`、`candidates.json`、`events.json`、`analysis.json`：治理前后哈希完全一致。

## 旧数据说明

当前正式 run 是治理前逐层人工建设形成的旧 manifest 格式，不是今天 `COLLECT` 入口产生的新式 `stages.COLLECT.outputs` 格式。因此直接拿当前 COLLECT 校验器验证旧 manifest 会失败；失败项包括旧 manifest 结构和旧网页日期策略，不是目录迁移造成的文件丢失或路径错误。

为避免改写事实数据，本轮没有重写 `raw_news.json` 或伪造 COLLECT 验收记录。新的 COLLECT 离线 fixture 已单独通过。后续新 run 应由唯一入口生成新 manifest。

## 数据保护确认

- 两张方向实验图只在 `output/experiments/`。
- 实验图没有改写正式 `raw_news.json`、候选、事件或分析。
- 两张实验 PNG 均保留原文件内容。
- 正式 W31 PNG 和四层核心 JSON 哈希保持不变。

## 插件使用状态

| 插件/项目 | 本地位置 | 正式运行是否直接调用 |
|---|---|---|
| PrismFlowAgent | `vendor/prismflow-agent/` | 否；当前为上游参考和工具级 Adapter 审计 |
| Cloudflare AI Insight Daily | `vendor/cloudflare-ai-insight-daily-legacy/` | 否；旧项目保留追溯 |
| BestBlogs | 历史外部 API 试验；相关工具已从交付仓库删除 | 否；当前正式流程不调用 |

正式流水线使用本项目 `pipeline/collect/collect_all_sources.py` 完成 RSS 和网页采集。
