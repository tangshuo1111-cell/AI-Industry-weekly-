"""Skill V1 唯一验收脚本。"""
import argparse
import json
import re
from pathlib import Path

from PIL import Image

BANNED = ["赋能", "重塑", "演进", "底座", "范式", "生态", "闭环", "标志着", "正在走向"]
JUDGMENT_WORDS = ["标志着", "说明行业", "正在演进", "未来将会", "值得关注", "意味着"]


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("output_dir")
    a = ap.parse_args()
    run, out = Path(a.run_dir), Path(a.output_dir)
    errors = []

    required_run = [
        "raw_news.json",
        "normalized_news.json",
        "events.json",
        "event_understanding.json",
        "insights.json",
        "weekly_signals.json",
        "trends.json",
        "business_analysis.json",
        "competitor_scan.json",
        "actions.json",
        "run-config.json",
        "run-manifest.json",
        "core_brief.json",
    ]
    for name in required_run:
        if not (run / name).exists():
            errors.append(f"missing run file: {name}")
    for name in ["weekly_report.md", "weekly_report.html", "weekly_report.png", "sources.json"]:
        if not (out / name).exists():
            errors.append(f"missing output: {name}")
    if errors:
        raise SystemExit("\n".join(errors))

    news = {x["id"]: x for x in load(run / "normalized_news.json")}
    events = load(run / "events.json")["events"]
    understandings = load(run / "event_understanding.json")["items"]
    insights = load(run / "insights.json")["insights"]
    business = load(run / "business_analysis.json")
    comps = load(run / "competitor_scan.json")["competitors"]
    actions = load(run / "actions.json")["actions"]
    trends = load(run / "trends.json").get("trends", [])
    signals = load(run / "weekly_signals.json").get("signals", [])
    core = load(run / "core_brief.json")

    for e in events:
        if not e.get("news_ids") or not set(e["news_ids"]).issubset(news):
            errors.append(f"event news trace failed: {e.get('id')}")
        if not e.get("merge_basis"):
            errors.append(f"merge_basis missing: {e.get('id')}")

    u_ids = {x["event_id"] for x in understandings}
    e_ids = {x["id"] for x in events}
    if u_ids != e_ids:
        errors.append(f"understanding/event mismatch: missing={e_ids-u_ids} extra={u_ids-e_ids}")
    for u in understandings:
        blob = json.dumps(u, ensure_ascii=False)
        for w in JUDGMENT_WORDS:
            if w in blob:
                errors.append(f"understanding has judgment word '{w}': {u['event_id']}")

    if not 5 <= len(insights) <= 7:
        errors.append(f"insight count not in 5-7: {len(insights)}")
    for x in insights:
        if not set(x["event_ids"]).issubset(e_ids):
            errors.append(f"insight event trace failed: {x['id']}")
        if not 100 <= len(x["text"]) <= 150:
            errors.append(f"insight length failed: {x['id']} len={len(x['text'])}")
        if len(x["event_ids"]) > 1:
            # allow only if same subject family; soft warn via note — hard fail if >2 unrelated
            if len(x["event_ids"]) > 2:
                errors.append(f"insight spans too many events: {x['id']}")
        for w in BANNED:
            if w in x["title"] or w in x["text"]:
                errors.append(f"banned word '{w}' in insight {x['id']}")

    for key in ["ai_agent", "cloud_phone", "consumer_ai"]:
        if key not in business:
            errors.append(f"business direction missing: {key}")
    if "agent_runtime" in business:
        errors.append("legacy agent_runtime business card still present")

    names = [c["name"] for c in comps]
    if names != ["ChatGPT Agent", "OpenClaw", "WorkBuddy", "Manus"]:
        errors.append(f"competitor scope failed: {names}")
    for c in comps:
        if not c.get("sources_checked") or not c.get("keywords") or not c.get("time_range"):
            errors.append(f"competitor scan record incomplete: {c.get('name')}")

    action_fields = ["priority", "target", "why", "questions_to_verify", "method", "success_criteria", "deliverable", "effort"]
    for act in actions:
        for f in action_fields:
            if not act.get(f):
                errors.append(f"action missing {f}: {act.get('id')}")

    for k in ["what_happened", "why_care", "product_relevance", "next_step"]:
        if not core.get(k):
            errors.append(f"core brief missing {k}")

    # hardcoded engine must be disabled
    disabled = Path("archive/legacy/scripts/hardcoded/build_v1_rss_intelligence.py.DISABLED_HARDCODED")
    active = Path("pipeline/build_v1_rss_intelligence.py")
    if active.exists():
        errors.append("hardcoded intelligence script still active")
    if not disabled.exists():
        errors.append("disabled hardcoded script marker missing")

    if trends and not Path(run / ".." / ".." ).exists():
        pass  # trends allowed only with history; this run expects empty
    # For this skill version: if trends non-empty without history_note, warn
    manifest = load(run / "run-manifest.json")
    if trends and manifest.get("stages", {}).get("trend", {}).get("status") != "passed_with_history":
        errors.append("trends present without history qualification")

    md = (out / "weekly_report.md").read_text(encoding="utf-8")
    for heading in ["本周核心结论", "TOP 行业洞察", "本周信号", "行业趋势", "业务影响", "重点竞品", "建议行动", "来源"]:
        if heading not in md:
            errors.append(f"md heading missing: {heading}")
    if re.search(r"^#{2,3}\s*Agent\s*执行环境", md, re.M) or re.search(r"^#{2,3}\s*执行环境\s*$", md, re.M):
        errors.append("legacy execution-environment section still in markdown")

    im = Image.open(out / "weekly_report.png")
    if im.width != 1240 or im.height < 3000:
        errors.append(f"png size failed: {im.size}")

    if errors:
        raise SystemExit("\n".join(errors))
    print(
        json.dumps(
            {
                "status": "passed",
                "events": len(events),
                "insights": len(insights),
                "signals": len(signals),
                "trends": len(trends),
                "actions": len(actions),
                "png": list(im.size),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
