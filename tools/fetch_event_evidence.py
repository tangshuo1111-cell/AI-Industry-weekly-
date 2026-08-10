"""Fetch evidence only for PREPARE candidates marked fetch_evidence.

The cache is a non-formal working artifact. BUILD_EVENTS copies only cited,
typed evidence into events.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import httpx
from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/126 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
}


def clean_page(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(
        ["script", "style", "noscript", "svg", "nav", "footer", "header", "form"]
    ):
        tag.decompose()
    root = soup.find("article") or soup.find("main") or soup.body or soup
    paragraphs = []
    for node in root.find_all(["h1", "h2", "h3", "p", "li"]):
        text = re.sub(r"\s+", " ", node.get_text(" ", strip=True)).strip()
        if len(text) >= 35 and text not in paragraphs:
            paragraphs.append(text)
    return "\n".join(paragraphs)


def fetch(run_dir: Path) -> dict:
    candidates = json.loads((run_dir / "candidates.json").read_text(encoding="utf-8"))
    raw = json.loads((run_dir / "raw_news.json").read_text(encoding="utf-8"))
    raw_by_id = {item["id"]: item for item in raw["items"]}
    selected = [
        item for item in candidates["items"] if item["disposition"] == "fetch_evidence"
    ]
    work_dir = run_dir / "_working"
    work_dir.mkdir(exist_ok=True)
    output = work_dir / "event-evidence-cache.json"
    records = []
    with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=30.0) as client:
        for candidate in selected:
            source = raw_by_id[candidate["input_ids"][0]]
            base = {
                "candidate_id": candidate["id"],
                "input_ids": candidate["input_ids"],
                "source_name": candidate["source_name"],
                "source_url": candidate["source_url"],
                "published_at": candidate["published_at"],
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            }
            if source.get("full_text_text"):
                text = source["full_text_text"]
                records.append(
                    {
                        **base,
                        "status": "available",
                        "evidence_type": "rss_full_text",
                        "text": text,
                        "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                        "limitation": None,
                    }
                )
                continue
            try:
                response = client.get(candidate["source_url"])
                response.raise_for_status()
                content_type = response.headers.get("content-type", "")
                if "html" not in content_type:
                    raise ValueError(f"non-html response: {content_type}")
                text = clean_page(response.text)
                if len(text) < 300:
                    raise ValueError(f"insufficient article text: {len(text)} chars")
                records.append(
                    {
                        **base,
                        "source_url": str(response.url),
                        "status": "available",
                        "evidence_type": "web_full_text",
                        "text": text,
                        "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                        "limitation": None,
                    }
                )
            except Exception as exc:
                fallback = (
                    source.get("source_summary_text")
                    or source.get("web_excerpt")
                    or candidate["factual_restatement"]
                )
                records.append(
                    {
                        **base,
                        "status": "fallback",
                        "evidence_type": source["content_type"],
                        "text": fallback,
                        "text_sha256": hashlib.sha256(
                            (fallback or "").encode()
                        ).hexdigest(),
                        "limitation": f"原文获取失败，仅保留采集阶段内容：{exc}",
                    }
                )
    result = {
        "meta": {
            "schema_version": "event-evidence-cache.v1",
            "formal_artifact": False,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "candidate_count": len(selected),
            "available_count": sum(r["status"] == "available" for r in records),
            "fallback_count": sum(r["status"] == "fallback" for r in records),
        },
        "records": records,
    }
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    result = fetch(ROOT / "runtime/runs" / args.run_id)
    print(json.dumps(result["meta"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
