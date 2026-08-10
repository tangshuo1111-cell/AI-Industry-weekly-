"""Build analysis.json from Agent judgments; recompute all final scores."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


LIMITS = {
    "product_relevance": 25,
    "industry_impact": 20,
    "product_impact": 20,
    "event_certainty": 15,
    "competitive_impact": 10,
    "evidence_quality": 10,
}
BANNED = ("赋能", "重塑", "演进", "底座", "范式", "生态", "闭环", "标志着", "正在走向")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(run_dir: Path, judgments_path: Path) -> dict:
    events_path = run_dir / "events.json"
    events_doc = json.loads(events_path.read_text(encoding="utf-8"))
    config = json.loads((run_dir / "run-config.json").read_text(encoding="utf-8"))
    doc = json.loads(judgments_path.read_text(encoding="utf-8"))
    event_map = {item["id"]: item for item in events_doc["events"]}
    evidence_ids = {item["id"] for item in events_doc["evidence_catalog"]}
    generated_at = datetime.now(timezone.utc).isoformat()

    def lineage(item: dict) -> tuple[list[str], list[str]]:
        event_ids = item.get("event_ids", [])
        unknown = set(event_ids) - set(event_map)
        if unknown:
            raise ValueError(f"unknown events: {sorted(unknown)}")
        ev_ids = sorted(
            {
                evidence_id
                for event_id in event_ids
                for evidence_id in event_map[event_id]["evidence_ids"]
            }
        )
        supplied = item.get("evidence_ids") or ev_ids
        if event_ids and not set(supplied) <= evidence_ids:
            raise ValueError(f"unknown evidence in {item.get('id')}")
        input_ids = sorted(
            {
                raw_id
                for event_id in event_ids
                for raw_id in event_map[event_id]["input_ids"]
            }
        )
        return input_ids, supplied

    insights = []
    for insight in doc["insights"]:
        text = json.dumps(insight, ensure_ascii=False)
        hit = [word for word in BANNED if word in text]
        if hit:
            raise ValueError(f"banned words in insight {insight['id']}: {hit}")
        parts = insight["score_parts"]
        if set(parts) != set(LIMITS):
            raise ValueError(f"invalid score dimensions: {insight['id']}")
        if set(insight["score_reasons"]) != set(LIMITS):
            raise ValueError(f"missing score reasons: {insight['id']}")
        for key, maximum in LIMITS.items():
            if not isinstance(parts[key], int) or not 0 <= parts[key] <= maximum:
                raise ValueError(f"score out of range: {insight['id']} {key}")
        input_ids, derived_evidence = lineage(insight)
        score = sum(parts.values())
        confidence = insight["confidence"]
        tier = (
            "top"
            if score >= 75 and confidence >= 70
            else "standard"
            if score >= 60
            else "event_library"
            if score >= 45
            else "archive"
        )
        insights.append(
            {
                **insight,
                "importance_score": score,
                "tier": tier,
                "input_ids": input_ids,
                "evidence_ids": derived_evidence,
                "prompt_version": config["prompt_version"],
                "generated_at": generated_at,
            }
        )
    insights.sort(key=lambda item: (-item["importance_score"], -item["confidence"]))

    def enrich(items: list[dict]) -> list[dict]:
        output = []
        for item in items:
            input_ids, derived_evidence = lineage(item)
            output.append(
                {
                    **item,
                    "input_ids": input_ids,
                    "evidence_ids": derived_evidence,
                    "prompt_version": config["prompt_version"],
                    "generated_at": generated_at,
                }
            )
        return output

    business = enrich(doc["business_analysis"])
    if [item["direction"] for item in business] != [
        "AI Agent", "云手机", "C 端 AI 产品"
    ]:
        raise ValueError("business directions must be fixed and ordered")
    competitors = []
    for item in doc["competitor_analysis"]:
        input_ids, derived_evidence = lineage(item)
        supplied_evidence = item.get("evidence_ids", derived_evidence)
        competitors.append(
            {
                **item,
                "input_ids": input_ids or supplied_evidence,
                "evidence_ids": supplied_evidence,
                "scan_only": not bool(item.get("event_ids")),
                "prompt_version": config["prompt_version"],
                "generated_at": generated_at,
            }
        )
    result = {
        "meta": {
            "schema_version": "analysis.analyze.v1",
            "stage": "ANALYZE",
            "generated_at": generated_at,
            "prompt_version": config["prompt_version"],
            "input_file": "events.json",
            "input_sha256": sha256(events_path),
            "history_weeks": doc["history_weeks"],
            "counts": {
                "insights": len(insights),
                "top_insights": sum(item["tier"] == "top" for item in insights),
                "signals": len(doc["signals"]),
                "trends": len(doc["trends"]),
                "actions": len(doc["actions"]),
            },
            "immutable": True,
        },
        "core_conclusions": enrich(doc["core_conclusions"]),
        "insights": insights,
        "signals": enrich(doc["signals"]),
        "trends": enrich(doc["trends"]),
        "business_analysis": business,
        "competitor_analysis": competitors,
        "actions": enrich(doc["actions"]),
    }
    (run_dir / "analysis.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result
