from __future__ import annotations

import json
from pathlib import Path


FORBIDDEN = (
    "标志着", "说明行业", "正在演进", "未来将会", "对我们有价值",
    "值得关注", "意味着", "竞争重点正在转向",
)


def validate(run_dir: Path) -> dict:
    data = json.loads((run_dir / "events.json").read_text(encoding="utf-8"))
    ids = [event["id"] for event in data["events"]]
    evidence_ids = {item["id"] for item in data["evidence_catalog"]}
    checks = {
        "unique_event_ids": len(ids) == len(set(ids)),
        "facts_are_factual": all(
            not any(term in json.dumps(event["facts"], ensure_ascii=False) for term in FORBIDDEN)
            for event in data["events"]
        ),
        "lineage_complete": all(
            event["input_ids"] and event["evidence_ids"] and event["prompt_version"]
            for event in data["events"]
        ),
        "evidence_resolves": all(
            set(event["evidence_ids"]) <= evidence_ids for event in data["events"]
        ),
        "merge_basis_present": all(event["merge_basis"] for event in data["events"]),
        "limitations_typed": all(
            isinstance(event["content_limitations"], list) for event in data["events"]
        ),
    }
    return {
        "status": "passed" if all(checks.values()) else "failed",
        "stage": "BUILD_EVENTS",
        "checks": checks,
    }
