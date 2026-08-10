"""Single command entry for AI Industry Weekly.

Phase 1 intentionally exposes only a contract preflight. The full run remains
blocked until each downstream stage passes its own acceptance gate.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATUS_PATH = ROOT / "workflow/implementation-status.json"
REQUIRED_FILES = [
    ROOT / "AGENTS.md",
    ROOT / "workflow/weekly-report.md",
    ROOT / ".agents/skills/ai-industry-weekly/SKILL.md",
    ROOT / ".agents/skills/ai-industry-weekly/references/prompts/current/VERSION",
    ROOT / "config/sources.registry.json",
    ROOT / "config/intelligence-policy.v1.json",
    ROOT / "config/weekly-report.defaults.json",
    ROOT / "config/competitors.registry.json",
]
STAGES = [
    "COLLECT",
    "PREPARE",
    "BUILD_EVENTS",
    "ANALYZE",
    "PUBLISH",
    "VALIDATE",
]


def load_status() -> dict:
    return json.loads(STATUS_PATH.read_text(encoding="utf-8"))


def preflight() -> int:
    missing = [
        str(path.relative_to(ROOT)) for path in REQUIRED_FILES if not path.is_file()
    ]
    status = load_status() if STATUS_PATH.is_file() else {}
    stage_status = status.get("stages", {})
    unknown_stages = [stage for stage in STAGES if stage not in stage_status]
    active_prompts = [
        path
        for path in (
            ROOT / ".agents/skills/ai-industry-weekly/references/prompts"
        ).iterdir()
        if path.is_dir() and any(item.is_file() for item in path.rglob("*"))
    ]
    errors: list[str] = []
    if missing:
        errors.append(f"missing required files: {missing}")
    if unknown_stages:
        errors.append(f"stage status missing: {unknown_stages}")
    if [path.name for path in active_prompts] != ["current"]:
        errors.append(
            "formal prompt entry must be exactly references/prompts/current"
        )

    result = {
        "status": "failed" if errors else "passed",
        "contract_version": status.get("contract_version"),
        "entry": "python pipeline/weekly.py",
        "prompt_version": (
            (
                ROOT
                / ".agents/skills/ai-industry-weekly/references/prompts/current/VERSION"
            )
            .read_text(encoding="utf-8")
            .strip()
            if not missing
            else None
        ),
        "workflow": STAGES,
        "implementation": stage_status,
        "errors": errors,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if errors else 0


def run() -> int:
    result = preflight()
    if result:
        return result
    status = load_status()
    blocked = {
        stage: value
        for stage, value in status["stages"].items()
        if value != "ready"
    }
    if blocked:
        print(
            json.dumps(
                {
                    "status": "blocked",
                    "stopped_at": next(iter(blocked)),
                    "reason": "stage implementation has not passed its acceptance gate",
                    "blocked_stages": blocked,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    raise NotImplementedError("all stages marked ready but orchestration is missing")


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect_stage(args) -> int:
    collector_path = ROOT / "pipeline/collect/collect_all_sources.py"
    spec = importlib.util.spec_from_file_location(
        "weekly_collect_all_sources", collector_path
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load collector: {collector_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    collect = module.collect

    defaults_path = ROOT / "config/weekly-report.defaults.json"
    defaults = json.loads(defaults_path.read_text(encoding="utf-8"))
    timezone_name = defaults["timezone"]
    if timezone_name != "Asia/Shanghai":
        raise ValueError(f"unsupported project timezone: {timezone_name}")
    project_timezone = timezone(timedelta(hours=8), name=timezone_name)
    now = datetime.now(project_timezone)
    window_end = now
    window_start = now - timedelta(days=defaults["window_days"])
    run_id = args.run_id
    run_dir = ROOT / "runtime/runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    run_config_path = run_dir / "run-config.json"
    manifest_path = run_dir / "run-manifest.json"
    if (run_config_path.exists() or manifest_path.exists()) and not args.overwrite:
        raise FileExistsError(f"run already exists: {run_dir}")

    registry = Path(
        args.registry
        or defaults["collection"]["source_registry"]
    )
    if not registry.is_absolute():
        registry = ROOT / registry
    run_config = {
        "schema_version": "v1-final",
        "run_id": run_id,
        "week": now.strftime("%G-W%V"),
        "window": {
            "start": window_start.isoformat(),
            "end": window_end.isoformat(),
            "timezone": timezone_name,
        },
        "prompt_version": (
            ROOT
            / ".agents/skills/ai-industry-weekly/references/prompts/current/VERSION"
        ).read_text(encoding="utf-8").strip(),
        "source_registry": str(registry.relative_to(ROOT)).replace("\\", "/"),
        "business_directions": defaults["business_directions"],
        "competitors": defaults["competitors"],
        "stage": "COLLECT",
    }
    run_config_path.write_text(
        json.dumps(run_config, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    manifest = {
        "schema_version": "v1-final",
        "run_id": run_id,
        "status": "in_progress",
        "current_stage": "COLLECT",
        "started_at": now.isoformat(),
        "stages": {
            stage: {
                "status": "in_progress" if stage == "COLLECT" else "blocked"
            }
            for stage in STAGES
        },
        "errors": [],
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    try:
        result = collect(
            registry,
            run_dir,
            include_disabled=(
                args.include_disabled
                or defaults["collection"]["include_disabled"]
            ),
            max_items_per_source=defaults["collection"][
                "max_items_per_source"
            ],
            overwrite=args.overwrite,
        )
        manifest["stages"]["COLLECT"] = {
            "status": "passed",
            "item_count": result["item_count"],
            "source_counts": result["source_counts"],
            "content_type_counts": result["content_type_counts"],
            "outputs": {
                "raw_news.json": file_hash(run_dir / "raw_news.json"),
                "source_health.json": file_hash(
                    run_dir / "source_health.json"
                ),
            },
        }
        manifest["current_stage"] = "PREPARE"
        manifest["stages"]["PREPARE"] = {
            "status": "blocked_phase_3"
        }
        manifest["updated_at"] = datetime.now(project_timezone).isoformat()
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(
            json.dumps(
                {
                    **result,
                    "run_id": run_id,
                    "run_manifest": str(manifest_path.relative_to(ROOT)),
                    "next_stage": "blocked_phase_3",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    except Exception as exc:
        manifest["status"] = "failed"
        manifest["stages"]["COLLECT"] = {
            "status": "failed",
            "error": str(exc),
        }
        manifest["errors"].append(
            {
                "stage": "COLLECT",
                "error": str(exc),
                "stopped_at": datetime.now(project_timezone).isoformat(),
            }
        )
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        raise


def prepare_stage(args) -> int:
    if not args.run_id:
        raise ValueError("prepare requires --run-id")
    run_dir = ROOT / "runtime/runs" / args.run_id
    judgments = Path(args.judgments) if args.judgments else run_dir / "candidate-judgments.json"
    if not judgments.is_absolute():
        judgments = ROOT / judgments
    module_path = ROOT / "pipeline/prepare/prepare_candidates.py"
    spec = importlib.util.spec_from_file_location("weekly_prepare_candidates", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load prepare stage: {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.prepare(run_dir, judgments)

    validator_path = ROOT / "pipeline/validate/validate_prepare_stage.py"
    validator_spec = importlib.util.spec_from_file_location(
        "weekly_validate_prepare", validator_path
    )
    validator = importlib.util.module_from_spec(validator_spec)
    validator_spec.loader.exec_module(validator)
    report = validator.validate(run_dir)
    if report["status"] != "passed":
        raise ValueError(json.dumps(report, ensure_ascii=False))
    print(json.dumps({"status": "passed", **result["meta"]}, ensure_ascii=False, indent=2))
    return 0


def build_events_stage(args) -> int:
    if not args.run_id:
        raise ValueError("build-events requires --run-id")
    run_dir = ROOT / "runtime/runs" / args.run_id
    judgments = (
        Path(args.judgments)
        if args.judgments
        else run_dir / "event-judgments.json"
    )
    if not judgments.is_absolute():
        judgments = ROOT / judgments
    module_path = ROOT / "pipeline/events/build_events.py"
    spec = importlib.util.spec_from_file_location("weekly_build_events", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load build events stage: {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.build(run_dir, judgments)

    validator_path = ROOT / "pipeline/validate/validate_build_events_stage.py"
    validator_spec = importlib.util.spec_from_file_location(
        "weekly_validate_build_events", validator_path
    )
    validator = importlib.util.module_from_spec(validator_spec)
    validator_spec.loader.exec_module(validator)
    report = validator.validate(run_dir)
    if report["status"] != "passed":
        raise ValueError(json.dumps(report, ensure_ascii=False))
    print(json.dumps({"status": "passed", **result["meta"]}, ensure_ascii=False, indent=2))
    return 0


def analyze_stage(args) -> int:
    if not args.run_id:
        raise ValueError("analyze requires --run-id")
    run_dir = ROOT / "runtime/runs" / args.run_id
    judgments = (
        Path(args.judgments)
        if args.judgments
        else run_dir / "analysis-judgments.json"
    )
    if not judgments.is_absolute():
        judgments = ROOT / judgments
    module_path = ROOT / "pipeline/analyze/build_analysis.py"
    spec = importlib.util.spec_from_file_location("weekly_build_analysis", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load analyze stage: {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.build(run_dir, judgments)

    validator_path = ROOT / "pipeline/validate/validate_analyze_stage.py"
    validator_spec = importlib.util.spec_from_file_location(
        "weekly_validate_analyze", validator_path
    )
    validator = importlib.util.module_from_spec(validator_spec)
    validator_spec.loader.exec_module(validator)
    report = validator.validate(run_dir)
    if report["status"] != "passed":
        raise ValueError(json.dumps(report, ensure_ascii=False))
    print(json.dumps({"status": "passed", **result["meta"]}, ensure_ascii=False, indent=2))
    return 0


def publish_stage(args) -> int:
    if not args.run_id:
        raise ValueError("publish requires --run-id")
    run_dir = ROOT / "runtime/runs" / args.run_id
    week = json.loads((run_dir / "run-config.json").read_text(encoding="utf-8"))["week"]
    out_dir = ROOT / "output/official" / week / args.run_id
    module_path = ROOT / "pipeline/publish/publish_report.py"
    spec = importlib.util.spec_from_file_location("weekly_publish_report", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load publish stage: {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.publish(run_dir, out_dir)
    validator_path = ROOT / "pipeline/validate/validate_publish_stage.py"
    validator_spec = importlib.util.spec_from_file_location(
        "weekly_validate_publish", validator_path
    )
    validator = importlib.util.module_from_spec(validator_spec)
    validator_spec.loader.exec_module(validator)
    report = validator.validate(out_dir)
    if report["status"] != "passed":
        raise ValueError(json.dumps(report, ensure_ascii=False))
    print(json.dumps({**result, "validation": report}, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="AI Industry Weekly single entry")
    parser.add_argument(
        "command",
        choices=[
            "preflight", "collect", "prepare", "build-events", "analyze",
            "publish", "run"
        ],
    )
    parser.add_argument("--run-id")
    parser.add_argument("--registry")
    parser.add_argument("--judgments")
    parser.add_argument("--include-disabled", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if args.command == "preflight":
        return preflight()
    if args.command == "collect":
        if not args.run_id:
            parser.error("collect requires --run-id")
        return collect_stage(args)
    if args.command == "prepare":
        return prepare_stage(args)
    if args.command == "build-events":
        return build_events_stage(args)
    if args.command == "analyze":
        return analyze_stage(args)
    if args.command == "publish":
        return publish_stage(args)
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
