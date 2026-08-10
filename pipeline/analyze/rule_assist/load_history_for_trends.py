"""读取 runtime/history/weeks 供趋势判断。W31 起有跨周数据才可输出行业趋势。"""
from __future__ import annotations

import json
from pathlib import Path


def list_weeks(history_root="runtime/history/weeks"):
    index = Path(history_root) / "index.json"
    if not index.exists():
        return []
    return json.loads(index.read_text(encoding="utf-8")).get("weeks", [])


def load_week(week: str, history_root="runtime/history/weeks"):
    base = Path(history_root) / week
    out = {"week": week}
    for name in ["events.json", "insights.json", "weekly_signals.json", "trends.json"]:
        p = base / name
        if p.exists():
            out[name] = json.loads(p.read_text(encoding="utf-8"))
    return out


def trend_eligible(current_week: str, history_root="runtime/history/weeks") -> dict:
    weeks = list_weeks(history_root)
    prior = [w for w in weeks if w.get("week") and w["week"] < current_week]
    return {
        "eligible": len(prior) >= 1,
        "prior_weeks": [w["week"] for w in prior],
        "rule": "行业趋势需要至少 1 个历史周 + 本周多事件同方向；否则只输出本周信号。",
        "trend_eligibility_from": "2026-W31",
    }
