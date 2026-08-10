# Candidate Preparation Prompt v1.2

依据 `raw_news.json` 的标题、来源摘要和元数据生成不增加事实的事情复述，
并按 `scoring-rule.md` 给出候选评分分项、理由和 Evidence ID。保留原始摘要；
中文复述写入独立字段。候选评分只决定是否补证，不得决定最终 TOP。
