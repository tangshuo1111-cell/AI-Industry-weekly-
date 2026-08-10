# AI Industry Weekly V1 Final 总验收

## 入口与契约

- [ ] 唯一入口为 `python pipeline/weekly.py`
- [ ] 任意 Agent 只读正式规则即可找到六阶段顺序
- [ ] 正式 Prompt 只从 `prompts/current/` 读取
- [ ] 历史脚本不能进入正式执行

## 六阶段

- [ ] COLLECT：真实采集且明确摘要/全文/网页片段
- [ ] PREPARE：摘要级复述不增事实，候选评分只决定补证
- [ ] BUILD_EVENTS：按需补证、正确归并、事实可回溯
- [ ] ANALYZE：洞察、信号/趋势、业务、竞品、行动有证据
- [ ] PUBLISH：固定八章节和固定视觉模板
- [ ] VALIDATE：Schema、血缘、评分、内容与 PNG 全部通过

## 最终质量

- [ ] 重要性与置信度分开且程序可复算
- [ ] 不手写新闻、不预置结论、不倒推证据
- [ ] 无证据不下结论，不为凑数量降质
- [ ] 一页回答发生了什么、为何重要、产品关系和下一步
- [ ] MD、HTML、PNG、sources 完整且旧产物不被覆盖
- [ ] 同一冻结输入在不同 Agent 下结构、范围、排序和视觉基本一致
