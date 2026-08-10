# 文件治理规则

1. 正式入口只有 `pipeline/weekly.py`。
2. Workflow 只有 `workflow/weekly-report.md`。
3. Skill 只有 `.agents/skills/ai-industry-weekly/SKILL.md`。
4. 当前 Prompt 只放在 `references/prompts/current/`；版本写入 `VERSION`。
5. 重复版本、单次脚本和旧文档统一放入 `archive/legacy/`，不得执行。
6. 来源、策略、运行默认和竞品各只有一份配置真源。
7. 上游项目只放在 `vendor/`，正式代码只拆取所需能力。
8. 运行中间数据只写入 `runtime/runs/<run-id>/`。
9. 正式交付只写入 `output/official/<week>/<run-id>/`；实验稿只写入 `output/experiments/`，均不得覆盖旧产物。
10. 阶段通过后记录校验值并冻结；下游不得回写上游。
11. 修改冻结层时，必须重跑本层和全部下游回归验收。
12. 密钥只进被忽略的本地环境文件，不进入 Prompt、日志或产物。
13. 缓存、临时文件、依赖包和上游 `.git` 不进入最终交付目录。
