# 六阶段验收清单

完整周报全部通过才算完成；建设期间只验收当前阶段，后续阶段保持阻塞。

## 入口

- [ ] 任意 Agent 只读 AGENTS、Workflow、Skill 即可找到唯一入口
- [ ] 正式规则只读取 prompts/current
- [ ] 历史脚本不能进入正式执行
- [ ] 未实现阶段会明确阻塞，不伪完成

## COLLECT

- [ ] 新闻来自真实采集
- [ ] 摘要、正文、网页片段类型明确
- [ ] 来源原始内容不被覆盖

## PREPARE

- [ ] 时间、URL、去重规则固定
- [ ] 事情复述不增加事实
- [ ] 候选评分可复算且只决定是否补证

## BUILD_EVENTS

- [ ] 高分候选按需补证
- [ ] Event 非主题捆包
- [ ] 事实与判断分离
- [ ] 内容限制和血缘完整

## ANALYZE

- [ ] Insight 不复述标题、不跨不相关事件
- [ ] Signal 与 Trend 两级正确
- [ ] 业务仅三个方向
- [ ] 四竞品有专项巡检记录
- [ ] Action 有方法、成功标准和输出物
- [ ] 最终重要性与置信度分开且可复算

## PUBLISH / VALIDATE

- [ ] 固定八章节
- [ ] MD、HTML、PNG、sources 齐全
- [ ] PNG 视觉合格
- [ ] 全链路回溯 raw_news
- [ ] manifest 为 passed 或带停点 failed
