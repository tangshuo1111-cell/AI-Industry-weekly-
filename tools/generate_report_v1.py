"""Skill V1 报告渲染：决策向长图，不堆新闻清单。"""
import argparse
import html
import json
from pathlib import Path


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("output_dir")
    a = ap.parse_args()
    run, out = Path(a.run_dir), Path(a.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    cfg = load(run / "run-config.json")
    news = {x["id"]: x for x in load(run / "normalized_news.json")}
    events = load(run / "events.json")["events"]
    understandings = {x["event_id"]: x for x in load(run / "event_understanding.json")["items"]}
    insights = sorted(load(run / "insights.json")["insights"], key=lambda x: x["importance"]["total"], reverse=True)
    signals = load(run / "weekly_signals.json").get("signals", [])
    trends = load(run / "trends.json").get("trends", [])
    business = load(run / "business_analysis.json")
    comps = load(run / "competitor_scan.json")["competitors"]
    actions = load(run / "actions.json")["actions"]
    core = load(run / "core_brief.json")

    used = []
    for obj in insights + signals + trends:
        for eid in obj.get("evidence_ids", []):
            if eid in news and eid not in used:
                used.append(eid)
    # also pull event evidence for sources list
    for ev in events:
        for eid in ev.get("evidence_ids") or ev.get("news_ids") or []:
            if eid in news and eid not in used:
                used.append(eid)
    source_no = {eid: i + 1 for i, eid in enumerate(used)}

    def refs(ids):
        return " ".join(f"[{source_no[i]}]" for i in ids if i in source_no)

    def ref_links(ids):
        return " ".join(f"[{source_no[i]}]({news[i]['source_url']})" for i in ids if i in source_no)

    start, end = cfg["window"]["start"][:10], cfg["window"]["end"][:10]
    md = [
        f"# AI Industry Weekly · {cfg['week']}",
        "",
        f"AI 行业情报周报｜{start}—{end}",
        "",
        "> 只看三块业务：AI Agent / 云手机 / C 端 AI",
        "",
        "## 本周核心结论",
        "",
        "### 发生了什么",
        "",
        core["what_happened"],
        "",
        "### 为什么值得关注",
        "",
        core["why_care"],
        "",
        "### 跟产品什么关系",
        "",
        core["product_relevance"],
        "",
        "### 下一步做什么",
        "",
        core["next_step"],
        "",
        "## TOP 行业洞察",
        "",
    ]
    for i, x in enumerate(insights, 1):
        md += [
            f"### {i}. {x['title']}",
            "",
            x["text"],
            "",
            f"重要性：{x['importance']['total']}｜置信度：{x['confidence']['level']}（{x['confidence']['score']}）｜证据：{ref_links(x['evidence_ids'])}",
            "",
        ]
    md += ["## 本周信号", ""]
    if not signals:
        md += ["本周未形成可独立列出的多主体同方向信号。", ""]
    for x in signals:
        md += [f"### 本周信号：{x['name']}", "", x["summary"], "", f"证据：{ref_links(x['evidence_ids'])}", ""]
    md += ["## 行业趋势", ""]
    if not trends:
        md += ["本周无跨周历史验证，不输出行业趋势。", ""]
    for x in trends:
        md += [f"### {x['name']}", "", x["summary"], ""]
    md += ["## 业务影响", ""]
    for label, key in [("AI Agent", "ai_agent"), ("云手机", "cloud_phone"), ("C 端 AI 产品", "consumer_ai")]:
        x = business[key]
        md += [f"### {label}", "", f"影响：{x['impact']}｜周期：{x['horizon']}", "", x["analysis"], ""]
    md += ["## 重点竞品", ""]
    for x in comps:
        md += [
            f"### {x['name']}",
            "",
            x.get("verdict") or x.get("update_summary") or "本周未发现高可信重大动态",
            "",
        ]
        if x.get("update_summary") and x.get("update_summary") != x.get("verdict"):
            md += [f"**更新要点：** {x['update_summary']}", ""]
        for h in x.get("highlights") or []:
            md.append(f"- {h}")
        if x.get("highlights"):
            md.append("")
        md += [f"**跟产品关系：** {x.get('impact_note') or '—'}", ""]
    md += ["## 建议行动", ""]
    for x in actions:
        md += [
            f"### {x['priority']}｜{x['target']}",
            "",
            f"**做什么：** {x['method']}",
            "",
            f"**为什么：** {x['why']}",
            "",
            f"**验证问题：** {x['questions_to_verify']}",
            "",
            f"**成功标准：** {x['success_criteria']}",
            "",
            f"**输出物：** {x['deliverable']}｜工作量：{x['effort']}",
            "",
        ]
    md += ["## 来源", ""]
    sources = []
    for eid in used:
        x = news[eid]
        sources.append(
            {
                "number": source_no[eid],
                "id": eid,
                "title": x["title"],
                "source_name": x["source_name"],
                "source_url": x["source_url"],
                "published_at": x["published_at"],
            }
        )
        md.append(f"{source_no[eid]}. {x['source_name']} · {x['published_at'][:10]} · [{x['title']}]({x['source_url']})")
    (out / "weekly_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (out / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding="utf-8")

    def esc(s):
        return html.escape(str(s))

    insight_html = "".join(
        f'<article class="insight"><div class="rank">{i:02d}</div><div><h3>{esc(x["title"])}</h3><p>{esc(x["text"])}</p>'
        f'<div class="meta"><span class="score">重要性 {x["importance"]["total"]}</span>'
        f'<span>置信度 {esc(x["confidence"]["level"])} · {x["confidence"]["score"]}</span>'
        f'<span>证据 {esc(refs(x["evidence_ids"]))}</span></div></div></article>'
        for i, x in enumerate(insights, 1)
    )
    signal_html = (
        "".join(
            f'<article class="signal"><h3>本周信号：{esc(x["name"])}</h3><p>{esc(x["summary"])}</p>'
            f'<div class="evidence">{esc(refs(x["evidence_ids"]))}</div></article>'
            for x in signals
        )
        or "<p>本周未形成可独立列出的多主体同方向信号。</p>"
    )
    trend_html = (
        "".join(f'<article class="trend"><h3>{esc(x["name"])}</h3><p>{esc(x["summary"])}</p></article>' for x in trends)
        or "<p>本周无跨周历史验证，不输出行业趋势。</p>"
    )
    biz_html = "".join(
        f'<article class="biz"><div class="biz-label">{label}</div><div class="impact">{business[key]["impact"]}</div>'
        f'<p>{esc(business[key]["analysis"])}</p><div class="horizon">{esc(business[key]["horizon"])}</div></article>'
        for label, key in [("AI Agent", "ai_agent"), ("云手机", "cloud_phone"), ("C 端 AI 产品", "consumer_ai")]
    )
    competitor_html = "".join(
        f'<article class="comp"><div class="comp-name">{esc(x["name"])}</div>'
        f'<p class="comp-verdict">{esc(x.get("verdict") or x.get("update_summary") or "本周未发现高可信重大动态")}</p>'
        f'<p class="comp-update"><b>更新要点：</b>{esc(x.get("update_summary") or "—")}</p>'
        f'<ul>{"".join(f"<li>{esc(h)}</li>" for h in (x.get("highlights") or []))}</ul>'
        f'<p class="comp-impact"><b>跟产品关系：</b>{esc(x.get("impact_note") or "—")}</p></article>'
        for x in comps
    )
    action_html = "".join(
        f'<article class="action"><span>{esc(x["priority"])}</span><div><h3>{esc(x["target"])}</h3>'
        f'<p>{esc(x["method"])}</p><p class="why">{esc(x["why"])} · 成功标准：{esc(x["success_criteria"])} · 输出物：{esc(x["deliverable"])}</p></div></article>'
        for x in actions
    )
    source_html = "".join(
        f'<li><b>{x["number"]:02d}</b><div><strong>{esc(x["source_name"])}</strong><span>{esc(x["title"])}</span></div></li>' for x in sources
    )
    core_html = "".join(
        f'<article><span>{esc(label)}</span><p>{esc(text)}</p></article>'
        for label, text in [
            ("发生了什么", core["what_happened"]),
            ("为什么值得关注", core["why_care"]),
            ("跟产品关系", core["product_relevance"]),
            ("下一步", core["next_step"]),
        ]
    )
    css = """
    @page{size:1240px 1754px;margin:0}*{box-sizing:border-box}body{margin:0;background:#f4f5f7;color:#17191c;font-family:'Microsoft YaHei','Segoe UI',sans-serif;font-size:16px;line-height:1.72}
    .page{width:1240px;padding:72px 120px 90px}.hero{padding:0 0 40px;border-bottom:1px solid #dfe2e6}
    .eyebrow{font-size:13px;letter-spacing:2px;color:#777f89}.hero h1{font-size:40px;line-height:1.2;margin:14px 0}
    .hero .lead{font-size:18px;color:#4d545d;margin:0}.hero-meta{display:flex;gap:20px;margin-top:22px;color:#68717c;font-size:13px}
    .value-chain{margin-top:24px;padding:14px 18px;border-left:3px solid #e26d5a;background:#fff;font-weight:600}
    .section{margin-top:48px}.section-title{display:flex;justify-content:space-between;margin-bottom:20px}
    .section-title h2{font-size:24px;margin:0}.section-title span{font-size:13px;color:#7a828c}
    .core{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}.core article{background:#fff;border-radius:14px;padding:20px}
    .core span,.biz-label{font-size:13px;color:#17706e;font-weight:700}.core p{margin:10px 0 0;font-size:15px}
    .insight{display:grid;grid-template-columns:52px 1fr;gap:16px;padding:24px 0;border-top:1px solid #dfe2e6}
    .rank{font-size:15px;color:#9a715e;font-weight:700}.insight h3,.signal h3,.trend h3,.action h3{font-size:18px;margin:0}
    .insight p,.signal p,.trend p{margin:10px 0;color:#3f454d}.meta{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
    .meta span{font-size:12px;padding:5px 9px;border-radius:999px;background:#e9ecef;color:#56606b}.meta .score{background:#e2f0ed;color:#14635f}
    .signal,.trend{background:#192a2a;color:#fff;border-radius:16px;padding:22px 24px;margin:12px 0}.signal p,.trend p{color:#d7e0de}
    .evidence{font-size:12px;color:#9fb3af}.business{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
    .biz{background:#fff;border-radius:14px;padding:20px;position:relative}.biz p{margin:12px 0 6px}
    .impact{position:absolute;right:16px;top:16px;font-size:12px;padding:4px 8px;border-radius:999px;background:#e5f1ee;color:#17655e}
    .horizon{font-size:12px;color:#858c95}    .comp{background:#fff;border-radius:14px;padding:20px 22px;margin:12px 0;border:1px solid #e6e8eb}
    .comp-name{font-size:16px;font-weight:700;color:#17706e;margin-bottom:8px}
    .comp-verdict{margin:0 0 10px;font-size:15px}.comp-update,.comp-impact{margin:8px 0;font-size:14px;color:#3f454d}
    .comp ul{margin:8px 0 0;padding-left:18px;color:#3f454d}.comp li{margin:4px 0}
    .action{display:grid;grid-template-columns:48px 1fr;gap:14px;padding:16px 0;border-top:1px solid #dfe2e6}
    .action>span{font-size:12px;color:#fff;background:#e26d5a;border-radius:6px;height:26px;display:grid;place-items:center}
    .action .why{color:#68717c;font-size:14px}.sources{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:8px 20px}
    .sources li{display:grid;grid-template-columns:32px 1fr;gap:8px;font-size:12px;padding:8px 0;border-top:1px solid #e0e3e6}
    .sources b{color:#9a715e}.sources strong,.sources span{display:block}.sources span{color:#737b85;margin-top:2px}
    .footer{margin-top:48px;padding-top:16px;border-top:1px solid #dfe2e6;font-size:12px;color:#858c95;display:flex;justify-content:space-between}
    """
    document = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><style>{css}</style></head><body><main class="page">
<header class="hero"><div class="eyebrow">AI Industry Intelligence · Weekly</div>
<h1>从新闻到决策，<br>本周真正发生了什么？</h1>
<p class="lead">只看三块：AI Agent · 云手机 · C 端 AI｜{start}—{end}</p>
<div class="hero-meta"><span>{len(events)} 个事件</span><span>{len(insights)} 条洞察</span><span>{len(signals)} 个信号</span><span>{len(sources)} 条证据</span></div>
<div class="value-chain">事件 → 理解 → 洞察 → 信号/趋势 → 三业务决策</div></header>
<section class="section"><div class="section-title"><h2>本周核心结论</h2><span>用户四问</span></div><div class="core">{core_html}</div></section>
<section class="section"><div class="section-title"><h2>TOP 行业洞察</h2><span>仅三业务相关</span></div>{insight_html}</section>
<section class="section"><div class="section-title"><h2>本周信号</h2><span>多事件·多主体·同方向</span></div>{signal_html}</section>
<section class="section"><div class="section-title"><h2>行业趋势</h2><span>需跨周历史验证</span></div>{trend_html}</section>
<section class="section"><div class="section-title"><h2>业务影响</h2><span>仅 AI Agent / 云手机 / C 端 AI</span></div><div class="business">{biz_html}</div></section>
<section class="section"><div class="section-title"><h2>重点竞品</h2><span>更新要点已写出，不必再翻官网</span></div>
{competitor_html}</section>
<section class="section"><div class="section-title"><h2>建议行动</h2><span>可验证</span></div>{action_html}</section>
<section class="section"><div class="section-title"><h2>证据来源</h2><span>完整链接见 Markdown</span></div><ol class="sources">{source_html}</ol></section>
<footer class="footer"><span>AI Industry Weekly · Skill V1</span><span>{cfg['week']} · {cfg.get('prompt_version','v1.2')}</span></footer>
</main></body></html>"""
    (out / "weekly_report.html").write_text(document, encoding="utf-8")
    print(json.dumps({"insights": len(insights), "events": len(events), "sources": len(sources), "output": str(out)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
