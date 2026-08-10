"""Check that legacy variants cannot silently re-enter the formal V1 path."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROMPT_ROOT = ROOT / ".agents/skills/ai-industry-weekly/references/prompts"
SCRIPT_ROOT = ROOT / "pipeline"
CONFIG_ROOT = ROOT / "config"

EXPECTED_PROMPT_VERSIONS = {"current"}
EXPECTED_CONFIGS = {
    "competitors.registry.json",
    "intelligence-policy.v1.json",
    "sources.registry.json",
    "weekly-report.defaults.json",
}
FORBIDDEN_ACTIVE_SCRIPTS = {
    "_enrich_competitors08.py",
    "_fix_attempt08.py",
    "analyze_prismflow_week.py",
    "build_attempt07_analysis.py",
    "build_attempt08_analysis.py",
    "build_v1_intelligence.py",
    "build_v1_rss_intelligence.py",
    "build_v1_rss_intelligence.py.DISABLED_HARDCODED",
    "generate_v1_report.py",
    "generate_weekly_report.py",
    "prepare_attempt07.py",
    "validate_v1_pipeline.py",
}


def main() -> int:
    errors: list[str] = []
    prompt_versions = {
        path.name
        for path in PROMPT_ROOT.iterdir()
        if path.is_dir() and any(child.is_file() for child in path.rglob("*"))
    }
    if prompt_versions != EXPECTED_PROMPT_VERSIONS:
        errors.append(
            f"active prompt versions={sorted(prompt_versions)}, "
            f"expected={sorted(EXPECTED_PROMPT_VERSIONS)}"
        )

    configs = {path.name for path in CONFIG_ROOT.iterdir() if path.is_file()}
    if configs != EXPECTED_CONFIGS:
        errors.append(
            f"active configs={sorted(configs)}, "
            f"expected={sorted(EXPECTED_CONFIGS)}"
        )

    active_scripts = {
        path.name for path in SCRIPT_ROOT.iterdir() if path.is_file()
    }
    leaked = sorted(active_scripts & FORBIDDEN_ACTIVE_SCRIPTS)
    if leaked:
        errors.append(f"legacy scripts in formal path={leaked}")

    # Formal contracts are allowed to mention archive/legacy in prohibition text.
    # Executable leakage is covered by the active-script filename check above.

    result = {
        "phase": "phase-0",
        "status": "failed" if errors else "passed",
        "prompt_versions": sorted(prompt_versions),
        "configs": sorted(configs),
        "legacy_script_leaks": leaked,
        "errors": errors,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
