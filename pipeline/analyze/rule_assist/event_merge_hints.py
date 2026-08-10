"""
根据主体关键词与时间窗，给出「可能同一事件」的候选组提示。
不自动生成最终事件标题/洞察——那是 Agent 的判断职责。
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timezone


SUBJECT_PATTERNS = [
    ("OpenAI", r"openai|chatgpt"),
    ("Google", r"google|android|gemini|deepmind"),
    ("GitHub", r"github|copilot"),
    ("Anthropic", r"anthropic|claude"),
    ("Tencent", r"腾讯|tencent|workbuddy|miora|octop"),
    ("Baidu", r"百度|baidu|文心"),
    ("MCP", r"\bmcp\b|model context protocol"),
    ("Hugging Face", r"hugging\s*face|huggingface"),
]


def _dt(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None


def suggest_groups(news_rows, window_hours=72):
    buckets = defaultdict(list)
    for row in news_rows:
        blob = f"{row.get('title','')} {row.get('content','')}".lower()
        subject = "Other"
        for name, pat in SUBJECT_PATTERNS:
            if re.search(pat, blob, re.I):
                subject = name
                break
        buckets[subject].append(row)

    suggestions = []
    for subject, rows in buckets.items():
        rows = sorted(rows, key=lambda x: x.get("published_at") or "")
        used = set()
        for i, a in enumerate(rows):
            if a["id"] in used:
                continue
            group = [a]
            ta = _dt(a.get("published_at"))
            for b in rows[i + 1 :]:
                if b["id"] in used:
                    continue
                tb = _dt(b.get("published_at"))
                if ta and tb and abs((tb - ta).total_seconds()) <= window_hours * 3600:
                    # crude title overlap
                    wa = set(re.findall(r"[a-zA-Z\u4e00-\u9fff]{3,}", a.get("title", "").lower()))
                    wb = set(re.findall(r"[a-zA-Z\u4e00-\u9fff]{3,}", b.get("title", "").lower()))
                    if wa & wb:
                        group.append(b)
            if len(group) >= 2:
                for g in group:
                    used.add(g["id"])
                suggestions.append(
                    {
                        "subject_hint": subject,
                        "news_ids": [g["id"] for g in group],
                        "titles": [g.get("title") for g in group],
                        "note": "仅提示可能相关；是否合并须人工/Agent 按 event-merge 规则判断，禁止主题捆包。",
                    }
                )
    return suggestions
