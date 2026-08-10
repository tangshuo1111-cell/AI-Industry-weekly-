"""Acceptance checks for the Phase 1 agent contract."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "agents": ROOT / "AGENTS.md",
    "workflow": ROOT / "workflow/weekly-report.md",
    "skill": ROOT / ".agents/skills/ai-industry-weekly/SKILL.md",
    "contract": (
        ROOT / ".agents/skills/ai-industry-weekly/references/data-contract.md"
    ),
}
STAGES = [
    "COLLECT",
    "PREPARE",
    "BUILD_EVENTS",
    "ANALYZE",
    "PUBLISH",
    "VALIDATE",
]
LEGACY_OUTPUTS = [
    "normalized_news.json",
    "event_understanding.json",
    "insights.json",
    "weekly_signals.json",
    "business_analysis.json",
    "competitor_scan.json",
    "actions.json",
]


def main() -> int:
    errors: list[str] = []
    texts = {
        name: path.read_text(encoding="utf-8") for name, path in FILES.items()
    }
    for name in ("agents", "workflow", "skill"):
        missing = [stage for stage in STAGES if stage not in texts[name]]
        if missing:
            errors.append(f"{name} missing stages: {missing}")
        if "python pipeline/weekly.py" not in texts[name]:
            errors.append(f"{name} missing unique entry")

    prompt_root = (
        ROOT / ".agents/skills/ai-industry-weekly/references/prompts"
    )
    active = sorted(
        path.name
        for path in prompt_root.iterdir()
        if path.is_dir() and any(item.is_file() for item in path.rglob("*"))
    )
    if active != ["current"]:
        errors.append(f"active prompt entries={active}, expected=['current']")

    contract = texts["contract"]
    for legacy in LEGACY_OUTPUTS:
        if f"`{legacy}` |" in contract:
            errors.append(f"legacy output remains formal: {legacy}")

    result = {
        "phase": "phase-1",
        "status": "failed" if errors else "passed",
        "unique_entry": "python pipeline/weekly.py",
        "workflow": STAGES,
        "active_prompt_entries": active,
        "errors": errors,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
