"""One-off product-direction comparison image.

This is deliberately outside the formal six-stage artifacts. It reads the
frozen events/analysis and does not mutate Skill, config, schemas or reports.
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


def e(value) -> str:
    return html.escape(str(value))


def event(events: dict, event_id: str) -> dict:
    return next(item for item in events["events"] if item["id"] == event_id)


def render(run_id: str) -> dict:
    run_dir = ROOT / "runtime/runs" / run_id
    events = json.loads((run_dir / "events.json").read_text(encoding="utf-8"))
    analysis = json.loads((run_dir / "analysis.json").read_text(encoding="utf-8"))
    out_dir = ROOT / "output/experiments/2026-W31/cloud-product-focus-v1"
    out_dir.mkdir(parents=True, exist_ok=True)
    html_path = out_dir / "cloud-product-focus-v1.html"
    png_path = out_dir / "cloud-product-focus-v1.png"
    if png_path.exists():
        raise FileExistsError(f"refusing to overwrite experiment: {png_path}")

    chatgpt = event(events, "EVT_2026W31_CHATGPT_WORK_CODEX")
    jiuwen = event(events, "EVT_2026W31_JIUWENSWARM")
    sandbox = event(events, "EVT_2026W31_OPENSANDBOX")
    pinecone = event(events, "EVT_2026W31_PINECONE_NEXUS")
    competitor = {item["name"]: item for item in analysis["competitor_analysis"]}

    directions = [
        {
            "num": "01",
            "name": "云应用",
            "coverage": "中",
            "coverage_class": "mid",
            "verdict": "现有材料能支持“应用在云端持续运行、跨设备继续任务”的产品假设，但没有覆盖云应用市场、流化交付、兼容性和商业模式。",
            "facts": [
                f"{chatgpt['title']}：跨文档、表格、幻灯片和其他工具完成任务。",
                f"{jiuwen['title']}：手机端可触发远端 PC 的多 Agent 任务。",
                f"{sandbox['title']}：提供命令、文件、网络和服务访问的统一执行契约。",
                f"{pinecone['title']}：把企业资料整理成 Agent 可复用的云端上下文。",
            ],
            "ideas": [
                "把云应用定义成“持续运行的个人工作空间”，而不只是远程打开一个 App。",
                "用户从手机发起任务，云端持续执行，换设备后继续查看进度和产物。",
                "云端环境需要保留文件、账号授权、任务状态和失败恢复记录。",
            ],
            "missing": "缺：云应用直接竞品、应用供给数量、打开速度、流化体验、兼容率、付费方式。",
            "event_ids": [chatgpt["id"], jiuwen["id"], sandbox["id"], pinecone["id"]],
        },
        {
            "num": "02",
            "name": "云手机",
            "coverage": "不足",
            "coverage_class": "low",
            "verdict": "本周没有一条事件直接回答云智手机 App 应该新增什么功能。JiuwenSwarm 只是“手机触发远端 PC”的相邻线索，不能当成云手机动态。",
            "facts": [
                f"{jiuwen['title']}：展示手机触发远端 PC 任务，但运行对象不是云手机。",
                "当前 18 个核实事件中，没有运营商云手机发布、套餐、性能、应用兼容或用户增长数据。",
            ],
            "ideas": [
                "本轮不能据此决定云智手机功能优先级。",
                "下一轮必须单独采集运营商云手机、云终端、云应用和手机助手信息。",
                "重点比较登录入口、开机速度、常驻任务、应用兼容、跨端接续、资费和留存场景。",
            ],
            "missing": "缺：移动/联通/电信同类产品、手机厂商云服务、云游戏/云应用、资费、性能与真实用户反馈。",
            "event_ids": [jiuwen["id"]],
        },
        {
            "num": "03",
            "name": "个人 AI 助手",
            "coverage": "较强",
            "coverage_class": "high",
            "verdict": "这个方向比“泛 AI Agent”更容易转成产品设计：用户如何交任务、何时确认、任务在哪里运行、怎样跨设备继续、最终拿到什么。",
            "facts": [
                f"{chatgpt['title']}：把 Agent 扩展到通用知识工作，并使用持久环境、记忆和产物。",
                f"{jiuwen['title']}：支持人加入多 Agent 团队、修改分工并验收结果。",
                f"WorkBuddy：{competitor['WorkBuddy']['verdict']}",
                f"Manus：Plan Mode 在执行前生成计划并等待确认，但发布时间不在本周窗口。",
            ],
            "ideas": [
                "入口从“问一句”改成“交一个目标”，先展示计划再执行。",
                "高风险步骤必须确认；普通步骤允许后台持续运行。",
                "手机只展示计划、进度、关键确认和最终产物，复杂执行放在云端。",
                "个人记忆、账号授权和历史产物需要跟随用户跨设备保留。",
            ],
            "missing": "仍缺：个人生活场景使用频率、用户授权意愿、通知打扰、付费意愿和长期留存数据。",
            "event_ids": [chatgpt["id"], jiuwen["id"]],
        },
    ]

    cards = ""
    for item in directions:
        facts = "".join(f"<li>{e(x)}</li>" for x in item["facts"])
        ideas = "".join(f"<li>{e(x)}</li>" for x in item["ideas"])
        ids = " · ".join(item["event_ids"])
        cards += f"""
        <section class="direction">
          <div class="direction-head">
            <div class="number">{item["num"]}</div>
            <div><div class="tag">方向验证</div><h2>{e(item["name"])}</h2></div>
            <div class="coverage {item["coverage_class"]}">信息覆盖：{e(item["coverage"])}</div>
          </div>
          <div class="verdict">{e(item["verdict"])}</div>
          <div class="cols">
            <div class="box evidence"><h3>本轮有什么真实证据</h3><ul>{facts}</ul></div>
            <div class="box ideas"><h3>能转成什么产品建议</h3><ul>{ideas}</ul></div>
          </div>
          <div class="missing"><b>当前缺口</b>{e(item["missing"])}</div>
          <div class="ids">证据事件：{e(ids)}</div>
        </section>"""

    css = """
    *{box-sizing:border-box}body{margin:0;background:#eaf0f5;color:#152438;font-family:"Microsoft YaHei","PingFang SC",Arial,sans-serif}.page{width:1080px;margin:0 auto;background:#f7f9fc}
    header{padding:72px 70px 58px;background:linear-gradient(135deg,#102742,#155b72);color:#fff;position:relative;overflow:hidden}header:after{content:"";position:absolute;width:400px;height:400px;border-radius:50%;border:1px solid #fff2;right:-130px;top:-190px;box-shadow:0 0 0 70px #fff1,0 0 0 140px #fff1}.kicker{font-size:15px;letter-spacing:3px;color:#83d6e4;font-weight:800}h1{font-size:48px;margin:18px 0 18px;line-height:1.2}header p{width:760px;font-size:20px;line-height:1.75;color:#dce9ef;margin:0}.meta{display:flex;gap:28px;margin-top:28px;color:#9fc5d1;font-size:14px}
    main{padding:34px 46px 70px}.summary{background:#fff;border:1px solid #dfe8ef;border-radius:18px;padding:30px 32px;margin-bottom:22px;box-shadow:0 8px 28px #12304b0b}.summary h2{font-size:28px;margin:0 0 14px}.summary p{font-size:18px;line-height:1.8;color:#3d4c60;margin:0}.summary strong{color:#c94d3c}
    .direction{background:#fff;border:1px solid #dfe8ef;border-radius:18px;padding:30px 30px 27px;margin-top:22px;box-shadow:0 8px 28px #12304b0b}.direction-head{display:grid;grid-template-columns:58px 1fr auto;gap:16px;align-items:center}.number{width:52px;height:52px;background:#123557;color:#79d7e5;border-radius:13px;display:flex;align-items:center;justify-content:center;font-weight:900}.tag{font-size:12px;color:#14809a;font-weight:800}.direction h2{font-size:31px;margin:3px 0 0}.coverage{border-radius:20px;padding:7px 13px;font-size:13px;font-weight:800}.coverage.high{background:#dcf4eb;color:#167255}.coverage.mid{background:#fff1d8;color:#9b6100}.coverage.low{background:#ffe1dc;color:#b33e31}
    .verdict{margin:22px 0 17px;padding:18px 20px;background:#edf5f8;border-left:5px solid #18829c;border-radius:10px;font-size:18px;line-height:1.7;font-weight:700}.cols{display:grid;grid-template-columns:1fr 1fr;gap:15px}.box{border:1px solid #e2e9ef;border-radius:13px;padding:20px}.box h3{font-size:18px;margin:0 0 12px}.box ul{margin:0;padding-left:20px}.box li{font-size:15px;line-height:1.72;margin:7px 0;color:#435166}.ideas{background:#f2f8f6}.missing{margin-top:16px;padding:14px 16px;border-radius:10px;background:#fff7eb;color:#745325;font-size:15px;line-height:1.65}.missing b{margin-right:12px;color:#ad6500}.ids{margin-top:12px;color:#8a97a6;font-size:11px}
    .compare{margin-top:22px;background:#112f50;color:white;border-radius:18px;padding:31px}.compare h2{font-size:28px;margin:0 0 20px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}.compare article{border:1px solid #ffffff20;border-radius:13px;padding:20px}.compare h3{font-size:19px;margin:0 0 10px;color:#76d4e3}.compare p{font-size:16px;line-height:1.75;color:#d6e1eb;margin:0}.final{margin-top:22px;background:#fff;border-radius:18px;padding:30px;border:1px solid #dfe8ef}.final h2{font-size:28px;margin:0 0 13px}.final p{font-size:18px;line-height:1.8;color:#3d4c60}.final .answer{font-size:22px;font-weight:800;color:#173f66}.footer{text-align:center;padding:30px;color:#8693a2;font-size:12px}
    """
    page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><style>{css}</style></head><body><div class="page">
    <header><div class="kicker">CLOUD INTELLIGENCE · DIRECTION TEST</div><h1>云智手机产品情报<br>方向验证稿</h1><p>不修改现有周报，只把同一批真实事件重新放进“云应用、云手机、个人 AI 助手”三个方向，看它能不能更接近产品设计。</p><div class="meta"><span>2026 W31</span><span>同一批 18 个核实事件</span><span>非正式实验输出</span></div></header>
    <main><section class="summary"><h2>先看结论</h2><p>换方向以后，<strong>个人 AI 助手</strong>明显更容易产出交互和功能建议；<strong>云应用</strong>能形成一些产品假设；<strong>云手机</strong>仍然几乎没有直接证据。这说明你的判断只对了一半：主题确实需要调整，但信息源也必须一起调整。</p></section>
    {cards}
    <section class="compare"><h2>为什么原周报给不到产品建议</h2><div class="grid"><article><h3>原来的问题</h3><p>“AI Agent”范围太大，信息容易集中在模型、MCP、Skills、安全和沙箱，最后得到的是技术架构建议。</p></article><article><h3>三个新方向的价值</h3><p>它们会迫使每条情报回答：用户在云智手机里能新增什么能力、从哪里进入、任务在哪里运行、为何使用或付费。</p></article><article><h3>仅改栏目仍不够</h3><p>现有来源没有系统覆盖运营商云手机、云应用、套餐、性能、应用兼容和用户反馈，所以云手机栏依然会空。</p></article><article><h3>真正需要验证的产品问题</h3><p>手机如何发起云端任务、怎样查看进度和确认风险步骤、如何跨设备继续、最终产物如何返回，以及哪些场景值得长期付费。</p></article></div></section>
    <section class="final"><h2>这次验证回答了什么？</h2><p class="answer">是的，原主题与云智手机产品对象存在错位。</p><p>“云应用＋云手机＋个人 AI 助手”更接近产品经理的决策语言。但如果来源池不增加运营商、云终端、云应用与真实用户场景，换完主题后仍会出现“个人助手有建议、云手机没证据”的情况。</p></section>
    </main><div class="footer">基于冻结 events.json 与 analysis.json 的方向实验 · 不属于正式周报产物</div></div></body></html>"""
    html_path.write_text(page, encoding="utf-8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        tab = browser.new_page(viewport={"width": 1080, "height": 1000})
        tab.goto(html_path.resolve().as_uri(), wait_until="networkidle")
        tab.screenshot(path=str(png_path), full_page=True)
        browser.close()
    return {"html": str(html_path), "png": str(png_path)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    print(json.dumps(render(args.run_id), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
