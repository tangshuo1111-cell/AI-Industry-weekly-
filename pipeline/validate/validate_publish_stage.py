from __future__ import annotations

import json
from pathlib import Path

from PIL import Image


SECTIONS = [
    "本周核心判断", "重点事件与事件理解", "行业洞察", "本周信号 / 趋势",
    "业务决策", "竞品判断", "行动建议", "证据来源",
]


def validate(out_dir: Path) -> dict:
    paths = {
        name: out_dir / name
        for name in ("weekly_report.md", "weekly_report.html", "weekly_report.png", "sources.json")
    }
    md = paths["weekly_report.md"].read_text(encoding="utf-8")
    html = paths["weekly_report.html"].read_text(encoding="utf-8")
    sources = json.loads(paths["sources.json"].read_text(encoding="utf-8"))
    with Image.open(paths["weekly_report.png"]) as image:
        width, height = image.size
    checks = {
        "files_present": all(path.is_file() and path.stat().st_size > 0 for path in paths.values()),
        "eight_sections_md": all(section in md for section in SECTIONS),
        "eight_sections_html": all(section in html for section in SECTIONS),
        "sources_present": sources["meta"]["count"] > 0,
        "png_width": width == 1080,
        "png_long_image": height > 3000,
    }
    return {
        "status": "passed" if all(checks.values()) else "failed",
        "stage": "PUBLISH",
        "checks": checks,
        "png": {"width": width, "height": height},
    }
