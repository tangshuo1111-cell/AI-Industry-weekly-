"""PUBLISH stage: render fixed eight-section MD/HTML/PNG from frozen JSON."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SECTIONS = [
    "本周核心判断",
    "重点事件与事件理解",
    "行业洞察",
    "本周信号 / 趋势",
    "业务决策",
    "竞品判断",
    "行动建议",
    "证据来源",
]


def esc(value) -> str:
    return html.escape(str(value or ""))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def select_focus_events(events: dict, analysis: dict, limit: int = 7) -> list[dict]:
    by_id = {event["id"]: event for event in events["events"]}
    seen = set()
    selected = []
    for insight in analysis["insights"]:
        if insight["tier"] != "top":
            continue
        for event_id in insight["event_ids"]:
            if event_id not in seen and event_id in by_id:
                selected.append(by_id[event_id])
                seen.add(event_id)
                if len(selected) == limit:
                    return selected
    return selected


def source_records(events: dict, analysis: dict) -> list[dict]:
    records = []
    seen = set()
    for item in events["evidence_catalog"]:
        key = item["source_url"]
        if key in seen:
            continue
        seen.add(key)
        records.append(
            {
                "source_name": item["source_name"],
                "url": item["source_url"],
                "published_at": item["published_at"],
                "evidence_type": item["evidence_type"],
                "status": item["status"],
                "evidence_id": item["id"],
            }
        )
    for competitor in analysis["competitor_analysis"]:
        if not competitor.get("scan_only"):
            continue
        for url in competitor["evidence_ids"]:
            if not str(url).startswith("http") or url in seen:
                continue
            seen.add(url)
            records.append(
                {
                    "source_name": f"{competitor['name']} 专项巡检",
                    "url": url,
                    "published_at": None,
                    "evidence_type": "competitor_scan",
                    "status": "available",
                    "evidence_id": url,
                }
            )
    return records


def render_markdown(events: dict, analysis: dict, focus: list[dict], sources: list[dict]) -> str:
    lines = [
        "# AI 行业动态周报",
        "",
        "**2026-W31｜事件 → 理解 → 洞察 → 决策**",
        "",
        "## 1. 本周核心判断",
        "",
    ]
    for item in analysis["core_conclusions"]:
        lines += [f"### {item['title']}", "", item["summary"], ""]
    lines += ["## 2. 重点事件与事件理解", ""]
    for index, event in enumerate(focus, 1):
        facts = event["facts"]
        lines += [
            f"### {index}. {event['title']}",
            "",
            f"- **发生了什么：** {facts['what_changed']}",
            f"- **怎么使用：** {facts['how_to_use']}",
            f"- **直接结果：** {facts['direct_result']}",
            f"- **限制：** {'；'.join(facts['limitations']) or '暂无'}",
            f"- **证据：** {', '.join(event['evidence_ids'])}",
            "",
        ]
    lines += ["## 3. 行业洞察", ""]
    for item in analysis["insights"]:
        lines += [
            f"### {item['title']}",
            "",
            item["analysis"],
            "",
            f"重要性 **{item['importance_score']}**｜置信度 **{item['confidence']}%**",
            "",
        ]
    lines += ["## 4. 本周信号 / 趋势", ""]
    for item in analysis["signals"]:
        lines += [f"### {item['title']}", "", item["summary"], ""]
    for item in analysis["trends"]:
        lines += [f"### {item['title']}", "", item["summary"], ""]
    lines += ["## 5. 业务决策", ""]
    for item in analysis["business_analysis"]:
        lines += [
            f"### {item['direction']}｜{item['impact_level']}",
            "",
            item["analysis"],
            "",
        ]
    lines += ["## 6. 竞品判断", ""]
    lines += ["| 竞品 | 本周判断 |", "|---|---|"]
    for item in analysis["competitor_analysis"]:
        lines.append(f"| {item['name']} | {item['verdict']} |")
    lines += ["", "## 7. 行动建议", ""]
    for item in analysis["actions"]:
        lines += [
            f"### {item['priority']}｜{item['target']}",
            "",
            f"- **为什么做：** {item['why']}",
            f"- **怎么验证：** {item['method']}",
            f"- **成功标准：** {'；'.join(item['success_criteria'])}",
            f"- **交付物：** {item['deliverable']}（{item['effort']}）",
            "",
        ]
    lines += ["## 8. 证据来源", ""]
    for index, item in enumerate(sources, 1):
        lines.append(
            f"{index}. [{item['source_name']}]({item['url']})"
            f"｜{item['evidence_type']}｜{item['status']}"
        )
    lines += [
        "",
        "---",
        "",
        f"生成时间：{analysis['meta']['generated_at']}｜Prompt：{analysis['meta']['prompt_version']}",
    ]
    return "\n".join(lines)


def render_html(events: dict, analysis: dict, focus: list[dict], sources: list[dict]) -> str:
    core = "".join(
        f'<article class="core-card"><h3>{esc(x["title"])}</h3><p>{esc(x["summary"])}</p></article>'
        for x in analysis["core_conclusions"]
    )
    event_cards = ""
    for index, event in enumerate(focus, 1):
        f = event["facts"]
        caps = "".join(f"<li>{esc(x)}</li>" for x in f["new_capabilities"][:3])
        limits = "；".join(f["limitations"][:2]) or "暂无"
        event_cards += f"""
        <article class="event-card">
          <div class="event-index">{index:02d}</div>
          <div><div class="eyebrow">{esc(event["subject"])} · {esc(event["occurred_at"])}</div>
          <h3>{esc(event["title"])}</h3>
          <p><b>发生了什么</b>　{esc(f["what_changed"])}</p>
          <ul>{caps}</ul>
          <p class="muted"><b>限制</b>　{esc(limits)}</p></div>
        </article>"""
    insight_cards = "".join(
        f"""<article class="insight-card">
        <div class="score"><strong>{x["importance_score"]}</strong><span>重要性</span></div>
        <div><h3>{esc(x["title"])}</h3><p>{esc(x["analysis"])}</p>
        <div class="confidence">置信度 {x["confidence"]}%</div></div></article>"""
        for x in analysis["insights"]
    )
    signal_cards = "".join(
        f'<article class="signal"><span>本周信号</span><h3>{esc(x["title"].replace("本周信号：", ""))}</h3><p>{esc(x["summary"])}</p></article>'
        for x in analysis["signals"]
    )
    trend_cards = "".join(
        f'<article class="trend"><span>跨周趋势</span><h3>{esc(x["title"].replace("行业趋势：", ""))}</h3><p>{esc(x["summary"])}</p></article>'
        for x in analysis["trends"]
    )
    business = "".join(
        f'<article class="biz"><div><span>{esc(x["impact_level"])}</span><h3>{esc(x["direction"])}</h3></div><p>{esc(x["analysis"])}</p></article>'
        for x in analysis["business_analysis"]
    )
    competitors = "".join(
        f'<tr><th>{esc(x["name"])}</th><td>{esc(x["verdict"])}</td></tr>'
        for x in analysis["competitor_analysis"]
    )
    actions = "".join(
        f"""<article class="action"><div class="priority">{esc(x["priority"])}</div>
        <div><h3>{esc(x["deliverable"])}</h3><p>{esc(x["why"])}</p>
        <dl><dt>验证方法</dt><dd>{esc(x["method"])}</dd>
        <dt>成功标准</dt><dd>{esc("；".join(x["success_criteria"]))}</dd>
        <dt>投入</dt><dd>{esc(x["effort"])}</dd></dl></div></article>"""
        for x in analysis["actions"]
    )
    source_rows = "".join(
        f'<li><span>{i:02d}</span><div><b>{esc(x["source_name"])}</b><small>{esc(x["evidence_type"])} · {esc(x["status"])}</small></div></li>'
        for i, x in enumerate(sources, 1)
    )
    css = """
    @page{margin:0}*{box-sizing:border-box}body{margin:0;background:#e9eef5;color:#182133;font-family:"Microsoft YaHei","PingFang SC",Arial,sans-serif}
    .page{width:1080px;margin:0 auto;background:#f8fafc}.hero{padding:74px 76px 62px;background:linear-gradient(135deg,#10233f,#153d69 62%,#176b87);color:white;position:relative;overflow:hidden}
    .hero:after{content:"";position:absolute;width:420px;height:420px;border:1px solid #ffffff22;border-radius:50%;right:-130px;top:-170px;box-shadow:0 0 0 62px #ffffff08,0 0 0 126px #ffffff06}
    .kicker{font-size:17px;letter-spacing:3px;color:#9ed8e6;font-weight:700}.hero h1{font-size:58px;line-height:1.12;margin:18px 0 20px;letter-spacing:-2px}.hero p{font-size:22px;color:#d8e5ef;margin:0;max-width:720px;line-height:1.7}.hero-meta{display:flex;gap:28px;margin-top:38px;font-size:15px;color:#afd0df}
    main{padding:28px 52px 76px}.section{margin-top:30px;background:white;border-radius:18px;padding:38px 36px;box-shadow:0 8px 30px #17314d0c;border:1px solid #e3eaf1}
    .section-title{display:flex;align-items:center;gap:14px;margin:0 0 26px}.section-title i{font-style:normal;color:#0e7490;font-weight:800;font-size:14px;background:#e3f5f8;border-radius:20px;padding:7px 11px}.section-title h2{font-size:30px;margin:0;letter-spacing:-.5px}
    h3{margin:0 0 10px;font-size:22px;line-height:1.45}p{font-size:17px;line-height:1.82;margin:6px 0;color:#354258}b{color:#17243a}.core-grid{display:grid;grid-template-columns:1fr;gap:14px}.core-card{padding:22px 24px;background:#f0f7fa;border-left:5px solid #1684a2;border-radius:12px}.core-card p{margin:0}
    .event-list{display:grid;gap:16px}.event-card{display:grid;grid-template-columns:54px 1fr;gap:20px;padding:23px;border:1px solid #e3e9f0;border-radius:14px}.event-index{width:46px;height:46px;border-radius:12px;background:#132e4f;color:#a9e5ee;display:flex;align-items:center;justify-content:center;font-weight:800}.eyebrow{font-size:13px;color:#1684a2;font-weight:700;margin-bottom:7px}.event-card ul{padding-left:20px;color:#354258;font-size:16px;line-height:1.7}.muted{font-size:14px;color:#728095}
    .insight-list{display:grid;gap:16px}.insight-card{display:grid;grid-template-columns:92px 1fr;gap:22px;padding:25px;background:#102e50;color:white;border-radius:15px}.insight-card h3{color:white}.insight-card p{color:#d6e1ec}.score{display:flex;flex-direction:column;align-items:center;justify-content:center;border-right:1px solid #ffffff26}.score strong{font-size:38px;color:#7ed6e8}.score span,.confidence{font-size:13px;color:#9bb7ca}.confidence{margin-top:10px}
    .signals{display:grid;grid-template-columns:1fr 1fr;gap:16px}.signal,.trend{padding:24px;border-radius:14px;background:#f4f7fb}.signal span,.trend span{display:inline-block;font-size:13px;font-weight:800;color:#176b87;margin-bottom:8px}.trend{grid-column:1/-1;background:#fff5e6;border:1px solid #f1d6a6}.trend span{color:#a86100}
    .biz-grid{display:grid;gap:14px}.biz{padding:21px;border:1px solid #e2e9f0;border-radius:13px}.biz>div{display:flex;gap:12px;align-items:center}.biz span{font-size:13px;background:#dff3ee;color:#14745e;padding:5px 10px;border-radius:20px;font-weight:800}.biz h3{margin:0}.biz p{margin-bottom:0}
    table{width:100%;border-collapse:collapse}th,td{text-align:left;vertical-align:top;padding:18px 15px;border-bottom:1px solid #e4eaf0;font-size:16px;line-height:1.7}th{width:160px;color:#153d69}
    .action-list{display:grid;gap:16px}.action{display:grid;grid-template-columns:58px 1fr;gap:18px;padding:23px;border-radius:14px;background:#f7f9fc}.priority{height:42px;border-radius:10px;background:#e25241;color:white;display:flex;align-items:center;justify-content:center;font-weight:800}.action p{margin:0}.action dl{display:grid;grid-template-columns:86px 1fr;gap:8px 12px;font-size:15px;line-height:1.65}.action dt{font-weight:800;color:#546176}.action dd{margin:0;color:#354258}
    .source-list{display:grid;grid-template-columns:1fr 1fr;gap:9px 18px;padding:0;list-style:none}.source-list li{display:flex;gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid #edf1f5}.source-list li>span{font-size:12px;color:#8c99a8}.source-list b{display:block;font-size:14px}.source-list small{color:#8390a0}.footer{text-align:center;color:#7e8b9b;font-size:13px;padding:30px}
    """
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=1080"><style>{css}</style></head>
    <body><div class="page"><header class="hero"><div class="kicker">AI INDUSTRY WEEKLY · 2026 W31</div><h1>AI 行业动态周报</h1><p>不是新闻堆叠。用真实事件解释本周变化，并给出产品判断与下一步行动。</p><div class="hero-meta"><span>07.23—07.30</span><span>18 个核实事件</span><span>5 条 TOP 洞察</span><span>Prompt v1.2</span></div></header><main>
    <section class="section"><div class="section-title"><i>01</i><h2>本周核心判断</h2></div><div class="core-grid">{core}</div></section>
    <section class="section"><div class="section-title"><i>02</i><h2>重点事件与事件理解</h2></div><div class="event-list">{event_cards}</div></section>
    <section class="section"><div class="section-title"><i>03</i><h2>行业洞察</h2></div><div class="insight-list">{insight_cards}</div></section>
    <section class="section"><div class="section-title"><i>04</i><h2>本周信号 / 趋势</h2></div><div class="signals">{signal_cards}{trend_cards}</div></section>
    <section class="section"><div class="section-title"><i>05</i><h2>业务决策</h2></div><div class="biz-grid">{business}</div></section>
    <section class="section"><div class="section-title"><i>06</i><h2>竞品判断</h2></div><table>{competitors}</table></section>
    <section class="section"><div class="section-title"><i>07</i><h2>行动建议</h2></div><div class="action-list">{actions}</div></section>
    <section class="section"><div class="section-title"><i>08</i><h2>证据来源</h2></div><ol class="source-list">{source_rows}</ol></section>
    </main><div class="footer">AI Industry Weekly · 仅依据冻结 events.json 与 analysis.json 生成</div></div></body></html>"""


def publish(run_dir: Path, out_dir: Path) -> dict:
    if out_dir.exists() and any(out_dir.iterdir()):
        existing = {path.name for path in out_dir.iterdir()}
        resumable = existing <= {
            "weekly_report.md", "weekly_report.html", "sources.json"
        } and "weekly_report.png" not in existing
        if not resumable:
            raise FileExistsError(f"refusing to overwrite existing output: {out_dir}")
    events_path = run_dir / "events.json"
    analysis_path = run_dir / "analysis.json"
    events = json.loads(events_path.read_text(encoding="utf-8"))
    analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    focus = select_focus_events(events, analysis)
    sources = source_records(events, analysis)
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / "weekly_report.md"
    html_path = out_dir / "weekly_report.html"
    png_path = out_dir / "weekly_report.png"
    sources_path = out_dir / "sources.json"
    md_path.write_text(render_markdown(events, analysis, focus, sources), encoding="utf-8")
    html_path.write_text(render_html(events, analysis, focus, sources), encoding="utf-8")
    sources_path.write_text(
        json.dumps(
            {
                "meta": {
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "events_sha256": sha256(events_path),
                    "analysis_sha256": sha256(analysis_path),
                    "count": len(sources),
                },
                "sources": sources,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1200}, device_scale_factor=1)
        page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
        page.screenshot(path=str(png_path), full_page=True)
        browser.close()
    return {
        "status": "passed",
        "stage": "PUBLISH",
        "output_dir": str(out_dir),
        "focus_events": len(focus),
        "sources": len(sources),
        "files": {
            path.name: {"sha256": sha256(path), "bytes": path.stat().st_size}
            for path in (md_path, html_path, png_path, sources_path)
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    run_dir = ROOT / "runtime/runs" / args.run_id
    week = json.loads((run_dir / "run-config.json").read_text(encoding="utf-8"))["week"]
    result = publish(run_dir, ROOT / "output/official" / week / args.run_id)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
