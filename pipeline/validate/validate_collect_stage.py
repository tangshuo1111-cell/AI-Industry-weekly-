"""Deterministic acceptance validator for a frozen COLLECT run."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


CONTENT_TYPES = {
    "rss_full_text",
    "rss_summary",
    "title_only",
    "web_full_text",
    "web_excerpt",
}
CONTENT_ORIGINS = {"source_provided", "page_extracted", "agent_generated"}
REQUIRED_ITEM_FIELDS = {
    "id",
    "title",
    "source_name",
    "source_url",
    "published_at",
    "source_type",
    "collection_method",
    "content_type",
    "content_origin",
    "source_summary_raw",
    "source_summary_text",
    "full_text_raw",
    "full_text_text",
    "web_excerpt",
    "content_type_basis",
    "collected_at",
}


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir")
    args = parser.parse_args()
    run = Path(args.run_dir)
    errors: list[str] = []
    required = [
        run / "run-config.json",
        run / "run-manifest.json",
        run / "raw_news.json",
        run / "source_health.json",
    ]
    for path in required:
        if not path.is_file():
            errors.append(f"missing {path.name}")
    if errors:
        print(json.dumps({"status": "failed", "errors": errors}, indent=2))
        return 1

    raw = json.loads((run / "raw_news.json").read_text(encoding="utf-8"))
    health = json.loads(
        (run / "source_health.json").read_text(encoding="utf-8")
    )
    manifest = json.loads(
        (run / "run-manifest.json").read_text(encoding="utf-8")
    )
    items = raw.get("items", [])
    if raw.get("meta", {}).get("schema_version") != "collect.v1":
        errors.append("raw schema_version must be collect.v1")
    if raw.get("meta", {}).get("immutable") is not True:
        errors.append("raw_news must be marked immutable")
    if "data" in raw:
        errors.append("legacy raw_news.data container is forbidden")

    ids: set[str] = set()
    types: Counter[str] = Counter()
    for index, item in enumerate(items):
        missing = sorted(REQUIRED_ITEM_FIELDS - set(item))
        if missing:
            errors.append(f"item[{index}] missing fields={missing}")
            continue
        if item["id"] in ids:
            errors.append(f"duplicate id={item['id']}")
        ids.add(item["id"])
        if item["content_type"] not in CONTENT_TYPES:
            errors.append(f"{item['id']} invalid content_type")
        if item["content_origin"] not in CONTENT_ORIGINS:
            errors.append(f"{item['id']} invalid content_origin")
        if "content" in item:
            errors.append(f"{item['id']} ambiguous legacy content field")
        if item["content_type"] == "rss_full_text":
            if not item["full_text_raw"] or not item["full_text_text"]:
                errors.append(f"{item['id']} full text missing")
        if item["content_type"] == "rss_summary":
            if not item["source_summary_raw"] or not item["source_summary_text"]:
                errors.append(f"{item['id']} source summary missing")
            if item["full_text_text"]:
                errors.append(f"{item['id']} summary mislabeled as full text")
        if item["content_type"] == "title_only":
            if any(
                item.get(field)
                for field in (
                    "source_summary_text",
                    "full_text_text",
                    "web_excerpt",
                )
            ):
                errors.append(f"{item['id']} title-only contains body text")
            if item["collection_method"].startswith("web") and item["published_at"]:
                errors.append(
                    f"{item['id']} web discovery must not invent published_at"
                )
        types[item["content_type"]] += 1

    if raw["meta"].get("item_count") != len(items):
        errors.append("raw item_count mismatch")
    if raw["meta"].get("content_type_counts") != dict(types):
        errors.append("raw content_type_counts mismatch")
    if health.get("meta", {}).get("stage") != "COLLECT":
        errors.append("source health stage mismatch")

    stage = manifest.get("stages", {}).get("COLLECT", {})
    if stage.get("status") != "passed":
        errors.append("manifest COLLECT is not passed")
    expected_hashes = stage.get("outputs", {})
    for name in ("raw_news.json", "source_health.json"):
        if expected_hashes.get(name) != file_hash(run / name):
            errors.append(f"manifest hash mismatch: {name}")

    result = {
        "phase": "phase-2",
        "stage": "COLLECT",
        "status": "failed" if errors else "passed",
        "item_count": len(items),
        "content_type_counts": dict(types),
        "source_counts": raw.get("meta", {}).get("source_counts"),
        "errors": errors,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
