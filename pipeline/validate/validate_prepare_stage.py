from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def validate(run_dir: Path) -> dict:
    data = json.loads((run_dir / "candidates.json").read_text(encoding="utf-8"))
    required_root = {"meta", "items", "exclusions"}
    required_item = {
        "id", "title", "source_name", "source_url", "published_at",
        "content_type", "source_summary_text", "factual_restatement",
        "score_parts", "score_reasons", "provisional_score", "disposition",
        "input_ids", "evidence_ids", "prompt_version", "generated_at",
    }
    required_parts = {
        "business_relevance", "event_substance", "subject_importance",
        "freshness", "potential_impact", "source_quality",
    }
    schema_errors = []
    missing_root = required_root - set(data)
    if missing_root:
        schema_errors.append(f"missing root fields: {sorted(missing_root)}")
    for index, item in enumerate(data.get("items", [])):
        missing_item = required_item - set(item)
        if missing_item:
            schema_errors.append(
                f"items[{index}] missing fields: {sorted(missing_item)}"
            )
        if set(item.get("score_parts", {})) != required_parts:
            schema_errors.append(f"items[{index}] invalid score_parts")
        if set(item.get("score_reasons", {})) != required_parts:
            schema_errors.append(f"items[{index}] invalid score_reasons")
    checks = {
        "schema": not schema_errors,
        "scores_recomputed": all(
            item["provisional_score"] == sum(item["score_parts"].values())
            for item in data["items"]
        ),
        "thresholds_respected": all(
            (item["provisional_score"] >= 60 and item["disposition"] == "fetch_evidence")
            or (45 <= item["provisional_score"] < 60 and item["disposition"] == "observe")
            for item in data["items"]
        ),
        "lineage_complete": all(
            item["input_ids"] and item["evidence_ids"] and item["prompt_version"]
            for item in data["items"]
        ),
        "required_source_fields": all(
            item["source_url"] and item["published_at"] and item["source_name"]
            for item in data["items"]
        ),
    }
    return {
        "status": "passed" if all(checks.values()) else "failed",
        "stage": "PREPARE",
        "checks": checks,
        "schema_errors": schema_errors,
    }
