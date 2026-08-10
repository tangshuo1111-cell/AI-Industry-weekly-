"""Deterministic PREPARE stage for a frozen COLLECT artifact.

The program filters, canonicalizes, exactly deduplicates, validates agent
judgments and recomputes scores. It never invents semantic scores.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


SCORE_LIMITS = {
    "business_relevance": 35,
    "event_substance": 20,
    "subject_importance": 15,
    "freshness": 10,
    "potential_impact": 10,
    "source_quality": 10,
}
TRACKING_KEYS = {
    "fbclid", "gclid", "mc_cid", "mc_eid", "ref", "source",
}


def canonicalize_url(value: str) -> str:
    parts = urlsplit(value.strip())
    query = [
        (key, val)
        for key, val in parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in TRACKING_KEYS
    ]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), path, urlencode(query), "")
    )


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(run_dir: Path, judgments_path: Path) -> dict:
    raw_path = run_dir / "raw_news.json"
    config_path = run_dir / "run-config.json"
    output_path = run_dir / "candidates.json"
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    config = json.loads(config_path.read_text(encoding="utf-8"))
    judgments_doc = json.loads(judgments_path.read_text(encoding="utf-8"))
    profiles = judgments_doc.get("profiles", {})
    judgments = {}
    for item in judgments_doc["items"]:
        expanded = dict(item)
        if item.get("profile"):
            profile = profiles[item["profile"]]
            expanded["score_parts"] = profile["score_parts"]
            expanded["score_reasons"] = profile["score_reasons"]
        judgments[item["raw_id"]] = expanded
    generated_at = datetime.now(timezone.utc).isoformat()
    start = parse_time(config["window"]["start"])
    end = parse_time(config["window"]["end"])

    exclusions: list[dict] = []
    canonical: dict[str, dict] = {}
    for item in raw["items"]:
        raw_id = item["id"]
        required = ("source_url", "published_at", "source_name")
        if any(not item.get(field) for field in required):
            exclusions.append({"input_ids": [raw_id], "reason": "missing_required_metadata"})
            continue
        published = parse_time(item["published_at"])
        if not start <= published <= end:
            exclusions.append({"input_ids": [raw_id], "reason": "outside_time_window"})
            continue
        url = canonicalize_url(item["source_url"])
        if url in canonical:
            canonical[url]["input_ids"].append(raw_id)
            exclusions.append(
                {
                    "input_ids": [raw_id],
                    "canonical_input_id": canonical[url]["id"],
                    "reason": "exact_url_duplicate",
                }
            )
            continue
        copy = dict(item)
        copy["source_url"] = url
        copy["input_ids"] = [raw_id]
        canonical[url] = copy

    eligible_ids = {item["id"] for item in canonical.values()}
    extra = sorted(set(judgments) - eligible_ids)
    missing = sorted(eligible_ids - set(judgments))
    default_archive = judgments_doc.get("default_archive")
    if missing and default_archive:
        for raw_id in missing:
            judgments[raw_id] = {
                "raw_id": raw_id,
                "score_parts": default_archive["score_parts"],
                "score_reasons": default_archive["score_reasons"],
                "archive_reason": default_archive["archive_reason"],
                "factual_restatement": "",
            }
        missing = []
    if extra or missing:
        raise ValueError(
            f"agent judgment coverage mismatch: missing={missing}, extra={extra}"
        )

    candidates = []
    for raw_item in canonical.values():
        judgment = judgments[raw_item["id"]]
        parts = judgment["score_parts"]
        if set(parts) != set(SCORE_LIMITS):
            raise ValueError(f"invalid score dimensions: {raw_item['id']}")
        for name, maximum in SCORE_LIMITS.items():
            value = parts[name]
            if not isinstance(value, int) or not 0 <= value <= maximum:
                raise ValueError(f"score out of range: {raw_item['id']} {name}")
        if set(judgment["score_reasons"]) != set(SCORE_LIMITS):
            raise ValueError(f"missing score reasons: {raw_item['id']}")
        if not all(judgment["score_reasons"].values()):
            raise ValueError(f"blank score reason: {raw_item['id']}")
        score = sum(parts.values())
        if score < 45:
            exclusions.append(
                {
                    "input_ids": raw_item["input_ids"],
                    "reason": "agent_score_below_45",
                    "provisional_score": score,
                    "archive_reason": judgment["archive_reason"],
                }
            )
            continue
        disposition = "fetch_evidence" if score >= 60 else "observe"
        candidates.append(
            {
                "id": "CAND_" + hashlib.sha1(
                    raw_item["source_url"].encode("utf-8")
                ).hexdigest()[:20],
                "title": raw_item["title"],
                "source_name": raw_item["source_name"],
                "source_type": raw_item["source_type"],
                "source_url": raw_item["source_url"],
                "published_at": raw_item["published_at"],
                "content_type": raw_item["content_type"],
                "source_summary_text": raw_item.get("source_summary_text"),
                "factual_restatement": judgment["factual_restatement"],
                "score_parts": parts,
                "score_reasons": judgment["score_reasons"],
                "provisional_score": score,
                "disposition": disposition,
                "content_limitations": judgment.get("content_limitations", []),
                "input_ids": raw_item["input_ids"],
                "evidence_ids": raw_item["input_ids"],
                "prompt_version": config["prompt_version"],
                "generated_at": generated_at,
            }
        )
    candidates.sort(key=lambda item: (-item["provisional_score"], item["published_at"]))
    counts = {
        "raw": len(raw["items"]),
        "in_window_unique": len(canonical),
        "candidates": len(candidates),
        "fetch_evidence": sum(i["disposition"] == "fetch_evidence" for i in candidates),
        "observe": sum(i["disposition"] == "observe" for i in candidates),
        "archived_below_45": sum(
            e["reason"] == "agent_score_below_45" for e in exclusions
        ),
        "outside_window": sum(e["reason"] == "outside_time_window" for e in exclusions),
        "exact_duplicates": sum(e["reason"] == "exact_url_duplicate" for e in exclusions),
    }
    result = {
        "meta": {
            "schema_version": "candidates.prepare.v1",
            "stage": "PREPARE",
            "generated_at": generated_at,
            "prompt_version": config["prompt_version"],
            "input_file": "raw_news.json",
            "input_sha256": sha256(raw_path),
            "window": config["window"],
            "thresholds": {"fetch_evidence": 60, "observe": 45},
            "counts": counts,
            "immutable": True,
        },
        "items": candidates,
        "exclusions": exclusions,
    }
    output_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result
