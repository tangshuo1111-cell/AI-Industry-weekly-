# -*- coding: utf-8 -*-
"""标准化：时间窗 + 必须命中三业务方向之一（AI Agent / 云手机 / C 端 AI）。"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SKIP_SOURCES = {"腾讯研究院", "极客公园"}  # 不采 / 不当地唯一证据源


def parse_dt(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def evaluate(row, policy):
    text = f"{row.get('title','')} {row.get('content','')}".lower()
    directions = {}
    for name, rule in policy["business_relevance"].items():
        hits = [t for t in rule["terms"] if t.lower() in text]
        directions[name] = {"hits": hits, "score": rule["weight"] * min(len(hits), 3)}
    noise = policy.get("noise_penalties", {})
    noise_hits = [t for t in noise.get("terms", []) if t.lower() in text]
    role = row.get("source_type") or "media"
    source_score = policy.get("source_role_weights", {}).get(role, 2)
    total = (
        source_score
        + sum(x["score"] for x in directions.values())
        + noise.get("weight", 0) * len(noise_hits)
    )
    return {
        "total": total,
        "directions": directions,
        "noise_hits": noise_hits,
        "hit_any": any(x["hits"] for x in directions.values()),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--policy", default="config/intelligence-policy.v1.json")
    ap.add_argument("--max-items", type=int, default=60)
    ap.add_argument("--max-per-publisher", type=int, default=5)
    args = ap.parse_args()
    run = Path(args.run_dir)
    cfg = json.loads((run / "run-config.json").read_text(encoding="utf-8"))
    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    raw = json.loads((run / "raw_news.json").read_text(encoding="utf-8"))
    items = raw.get("data", {}).get("all") or raw.get("items") or (raw if isinstance(raw, list) else [])
    start = parse_dt(cfg["window"]["start"])
    end = parse_dt(cfg["window"]["end"])

    scored = []
    rejected = Counter()
    for row in items:
        src = row.get("source_name") or row.get("source") or ""
        if src in SKIP_SOURCES:
            rejected["skip_source"] += 1
            continue
        url = (row.get("source_url") or row.get("url") or "").split("?")[0].rstrip("/")
        title = (row.get("title") or "").strip()
        pub = parse_dt(row.get("published_at"))
        if not url or not title or not pub:
            rejected["missing_fields"] += 1
            continue
        if pub < start or pub > end:
            rejected["out_of_window"] += 1
            continue
        # 极客公园原文 URL 不当唯一证据；若经其他源转载则保留其他源
        if "geekpark.net" in url:
            rejected["geekpark_url"] += 1
            continue
        ass = evaluate(row, policy)
        if not ass["hit_any"]:
            rejected["no_business_hit"] += 1
            continue
        if ass["noise_hits"] and ass["total"] < 10:
            rejected["noise"] += 1
            continue
        scored.append({**row, "id": url, "source_url": url, "collection_score": ass["total"], "relevance": ass})

    scored.sort(key=lambda x: (x["collection_score"], x.get("published_at") or ""), reverse=True)
    selected, seen, counts = [], set(), Counter()
    for row in scored:
        src = row.get("source_name") or "?"
        if row["id"] in seen or counts[src] >= args.max_per_publisher:
            continue
        seen.add(row["id"])
        counts[src] += 1
        selected.append(
            {
                "id": row["id"],
                "title": row["title"],
                "source_name": src,
                "source_url": row["source_url"],
                "published_at": row["published_at"],
                "language": row.get("language") or "unknown",
                "content": re.sub(r"\s+", " ", (row.get("content") or "")).strip()[:4000],
                "source_type": row.get("source_type") or "media",
                "collection_method": row.get("collection_method"),
                "collection_score": row["collection_score"],
                "business_hits": {
                    k: v["hits"] for k, v in row["relevance"]["directions"].items() if v["hits"]
                },
            }
        )
        if len(selected) >= args.max_items:
            break

    (run / "normalized_news.json").write_text(json.dumps(selected, ensure_ascii=False, indent=2), encoding="utf-8")
    stats = {
        "raw": len(items),
        "selected": len(selected),
        "publishers": dict(counts),
        "rejected": dict(rejected),
        "directions": ["ai_agent", "cloud_phone", "consumer_ai"],
        "note": "仅保留命中三业务方向之一的候选；腾讯研究院/极客公园直链排除",
    }
    (run / "normalize_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
