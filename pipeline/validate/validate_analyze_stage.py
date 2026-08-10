from __future__ import annotations

import json
from pathlib import Path


BANNED = ("赋能", "重塑", "演进", "底座", "范式", "生态", "闭环", "标志着", "正在走向")


def validate(run_dir: Path) -> dict:
    data = json.loads((run_dir / "analysis.json").read_text(encoding="utf-8"))
    event_ids = {
        item["id"]
        for item in json.loads((run_dir / "events.json").read_text(encoding="utf-8"))["events"]
    }
    text = json.dumps(
        {
            "core": data["core_conclusions"],
            "insights": data["insights"],
            "signals": data["signals"],
            "trends": data["trends"],
            "business": data["business_analysis"],
            "actions": data["actions"],
        },
        ensure_ascii=False,
    )
    checks = {
        "no_banned_style": not any(word in text for word in BANNED),
        "scores_recomputed": all(
            item["importance_score"] == sum(item["score_parts"].values())
            for item in data["insights"]
        ),
        "top_gate": all(
            item["tier"] != "top"
            or (item["importance_score"] >= 75 and item["confidence"] >= 70)
            for item in data["insights"]
        ),
        "lineage_complete": all(
            item["input_ids"] and item["evidence_ids"]
            for section in ("insights", "signals", "trends", "actions")
            for item in data[section]
        ),
        "events_resolve": all(
            set(item.get("event_ids", [])) <= event_ids
            for section in ("core_conclusions", "insights", "signals", "trends", "business_analysis", "actions")
            for item in data[section]
        ),
        "business_fixed": [
            item["direction"] for item in data["business_analysis"]
        ] == ["AI Agent", "云手机", "C 端 AI 产品"],
        "competitors_fixed": [
            item["name"] for item in data["competitor_analysis"]
        ] == ["ChatGPT Agent", "OpenClaw", "WorkBuddy", "Manus"],
        "actions_testable": all(
            item.get("method") and item.get("success_criteria") and item.get("deliverable")
            for item in data["actions"]
        ),
        "trend_has_history": not data["trends"] or bool(data["meta"]["history_weeks"]),
    }
    return {
        "status": "passed" if all(checks.values()) else "failed",
        "stage": "ANALYZE",
        "checks": checks,
    }
