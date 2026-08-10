"""Build the formal events.json from Agent-authored merge/fact judgments."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(run_dir: Path, judgments_path: Path) -> dict:
    candidates_path = run_dir / "candidates.json"
    cache_path = run_dir / "_working/event-evidence-cache.json"
    config = json.loads((run_dir / "run-config.json").read_text(encoding="utf-8"))
    candidates_doc = json.loads(candidates_path.read_text(encoding="utf-8"))
    cache = json.loads(cache_path.read_text(encoding="utf-8"))
    judgments = json.loads(judgments_path.read_text(encoding="utf-8"))
    candidates = {
        item["id"]: item
        for item in candidates_doc["items"]
        if item["disposition"] == "fetch_evidence"
    }
    evidence = {item["candidate_id"]: item for item in cache["records"]}
    generated_at = datetime.now(timezone.utc).isoformat()

    used = []
    events = []
    evidence_catalog = {}
    forbidden = ("标志着", "说明行业", "正在演进", "未来将会", "对我们有价值", "值得关注", "意味着", "竞争重点正在转向")
    for judgment in judgments["events"]:
        candidate_ids = judgment["candidate_ids"]
        if not candidate_ids or any(cid not in candidates for cid in candidate_ids):
            raise ValueError(f"unknown candidate in event: {judgment['id']}")
        if any(cid in used for cid in candidate_ids):
            raise ValueError(f"candidate reused across events: {judgment['id']}")
        used.extend(candidate_ids)
        fact_text = json.dumps(judgment["facts"], ensure_ascii=False)
        hit = [term for term in forbidden if term in fact_text]
        if hit:
            raise ValueError(f"judgment words in facts: {judgment['id']} {hit}")
        input_ids = []
        source_names = []
        limitations = list(judgment.get("content_limitations", []))
        for cid in candidate_ids:
            candidate = candidates[cid]
            record = evidence[cid]
            input_ids.extend(candidate["input_ids"])
            source_names.append(candidate["source_name"])
            if record.get("limitation"):
                limitations.append(record["limitation"])
            evidence_catalog[cid] = {
                "id": cid,
                "source_name": record["source_name"],
                "source_url": record["source_url"],
                "published_at": record["published_at"],
                "retrieved_at": record["retrieved_at"],
                "status": record["status"],
                "evidence_type": record["evidence_type"],
                "content_sha256": record["text_sha256"],
                "limitation": record["limitation"],
                "input_ids": record["input_ids"],
            }
        events.append(
            {
                **judgment,
                "news_ids": input_ids,
                "source_names": sorted(set(source_names)),
                "content_limitations": sorted(set(limitations)),
                "input_ids": input_ids,
                "evidence_ids": candidate_ids,
                "prompt_version": config["prompt_version"],
                "generated_at": generated_at,
            }
        )
    excluded = judgments["excluded_candidates"]
    excluded_ids = [item["candidate_id"] for item in excluded]
    coverage = set(used) | set(excluded_ids)
    if coverage != set(candidates):
        raise ValueError(
            f"candidate coverage mismatch missing={sorted(set(candidates)-coverage)} "
            f"extra={sorted(coverage-set(candidates))}"
        )
    result = {
        "meta": {
            "schema_version": "events.build.v1",
            "stage": "BUILD_EVENTS",
            "generated_at": generated_at,
            "prompt_version": config["prompt_version"],
            "input_file": "candidates.json",
            "input_sha256": sha256(candidates_path),
            "evidence_cache_sha256": sha256(cache_path),
            "counts": {
                "fetch_candidates": len(candidates),
                "events": len(events),
                "excluded_candidates": len(excluded),
                "full_evidence": sum(
                    item["status"] == "available" for item in evidence.values()
                ),
                "fallback_evidence": sum(
                    item["status"] == "fallback" for item in evidence.values()
                ),
            },
            "immutable": True,
        },
        "evidence_catalog": list(evidence_catalog.values()),
        "events": events,
        "excluded_candidates": excluded,
    }
    (run_dir / "events.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result
