"""
将完成周的关键 JSON 归档到 runtime/history/weeks/<week>/，
供后续「行业趋势」跨周读取。从 W31 起正式启用。
"""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

KEEP = [
    "events.json",
    "event_understanding.json",
    "insights.json",
    "weekly_signals.json",
    "trends.json",
    "business_analysis.json",
    "competitor_scan.json",
    "actions.json",
    "core_brief.json",
    "run-config.json",
    "run-manifest.json",
    "source_health.json",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", required=True, help="YYYY-Www")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--history-root", default="runtime/history/weeks")
    args = ap.parse_args()
    run = Path(args.run_dir)
    dest = Path(args.history_root) / args.week
    dest.mkdir(parents=True, exist_ok=True)
    copied = []
    for name in KEEP:
        src = run / name
        if src.exists():
            shutil.copy2(src, dest / name)
            copied.append(name)
    index_path = Path(args.history_root) / "index.json"
    index = {"weeks": [], "updated_at": None}
    if index_path.exists():
        index = json.loads(index_path.read_text(encoding="utf-8"))
    weeks = index.get("weeks", [])
    entry = {"week": args.week, "path": str(dest).replace("\\", "/"), "files": copied, "archived_at": datetime.now(timezone.utc).isoformat()}
    weeks = [w for w in weeks if w.get("week") != args.week] + [entry]
    weeks.sort(key=lambda x: x["week"])
    index = {"weeks": weeks, "updated_at": entry["archived_at"], "trend_eligibility_from": "2026-W31"}
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"archived": args.week, "files": copied, "history_index": str(index_path)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
