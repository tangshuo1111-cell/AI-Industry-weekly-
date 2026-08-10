# 历史插件与数据源迁移说明

## 背景

项目早期为了快速验证 AI 行业信息采集能力，曾试验多个外部插件、上游项目和
数据接口。随着产品边界逐步明确，正式版本已经改为维护自己的固定来源清单，
不再把外部插件或 API Key 作为运行条件。

本文用于帮助后续开发区分“历史试验方案”和“当前正式方案”，避免误恢复旧依赖。

## 历史试验项

| 名称 | 当时的用途 | 历史依赖 | 当前状态 |
|---|---|---|---|
| Cloudflare AI Insight Daily | 参考早期 AI 日报采集与生成方式 | Cloudflare 项目代码及其数据源实现 | 已退出；不进入正式运行 |
| PrismFlowAgent | 试验 RSS Adapter、GitHub Trending Adapter 和插件组织方式 | 完整上游仓库、Node.js 依赖 | 已退出；正式采集器已自行实现所需能力 |
| BestBlogs OpenAPI | 补充高质量文章候选 | `BESTBLOGS_API_KEY` | 已退出；相关脚本和密钥配置已从交付仓库删除 |

这些试验帮助项目验证了来源接入和 Adapter 思路，但也带来了外部仓库体积大、
依赖复杂、入口混乱和密钥管理等问题，因此不再作为正式架构的一部分。

## 当前正式方案

当前信息采集只读取：

```text
config/sources.registry.json
```

正式采集程序和统一入口分别为：

```text
pipeline/collect/collect_all_sources.py
python pipeline/weekly.py <command>
```

当前正式流程：

- 不调用 Cloudflare AI Insight Daily；
- 不加载 PrismFlowAgent；
- 不调用 BestBlogs OpenAPI；
- 不需要 `BESTBLOGS_API_KEY`；
- 不需要外部 LLM API Key；
- 由当前 Coding Agent 读取 Skill 并完成语义判断；
- 由本项目 Python 程序完成采集、校验、算分和发布。

## 后续原则

如需重新引入第三方插件或 API，必须先明确：

1. 它解决固定来源无法解决的什么问题；
2. 是否进入正式六阶段工作流；
3. 是否需要密钥、账户或付费服务；
4. 失败时是否存在降级方案；
5. 数据来源和许可是否允许用于周报；
6. 是否能通过配置关闭，而不影响基础流程。

未经评审，不应将历史插件、旧仓库或 API Key 重新加入正式运行路径。
