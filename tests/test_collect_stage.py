"""Offline acceptance test for COLLECT content classification and immutability."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runtime/tmp/phase2-collect-fixture"


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    command = [
        sys.executable,
        str(ROOT / "pipeline/collect/collect_all_sources.py"),
        "--registry",
        str(ROOT / "tests/fixtures/collect/registry.json"),
        "--out-dir",
        str(OUT),
    ]
    subprocess.run(command, check=True, cwd=ROOT)
    raw = json.loads((OUT / "raw_news.json").read_text(encoding="utf-8"))
    health = json.loads(
        (OUT / "source_health.json").read_text(encoding="utf-8")
    )
    counts = raw["meta"]["content_type_counts"]
    assert counts == {
        "rss_summary": 1,
        "rss_full_text": 1,
        "title_only": 2,
    }, counts
    items = {item["source_url"]: item for item in raw["items"]}
    summary = items["https://fixture.example/summary"]
    assert summary["source_summary_raw"]
    assert summary["source_summary_text"] == "This is the source-provided summary."
    assert summary["full_text_text"] is None

    full = items["https://fixture.example/full"]
    assert full["content_type"] == "rss_full_text"
    assert full["source_summary_raw"]
    assert full["full_text_raw"]
    assert len(full["full_text_text"]) > 500

    web = next(
        item for item in raw["items"] if item["source_name"] == "Fixture Web"
    )
    assert web["content_type"] == "title_only"
    assert web["published_at"] is None
    assert web["source_summary_text"] is None
    assert web["full_text_text"] is None
    assert web["web_excerpt"] is None
    assert "page body" not in json.dumps(web)

    assert health["meta"]["source_counts"] == {
        "total": 3,
        "success": 2,
        "productive": 2,
        "reachable_no_items": 0,
        "failed": 0,
        "skipped": 1,
    }

    immutable = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    assert immutable.returncode != 0
    assert "immutable output already exists" in (
        immutable.stdout + immutable.stderr
    )
    print(
        json.dumps(
            {
                "phase": "phase-2",
                "status": "passed",
                "fixture_items": len(raw["items"]),
                "content_type_counts": counts,
                "immutable_output": "passed",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
