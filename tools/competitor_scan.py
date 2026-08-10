"""
四竞品专项巡检适配器：读取 config/competitors.registry.json，
巡检官网/发布页/GitHub Releases/Changelog，输出 competitor_scan.json。
"""
from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

UA = "AI-Industry-Weekly-CompetitorScan/1.0"
HEADERS = {"User-Agent": UA, "Accept": "application/json, text/html, */*"}


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def fetch_text(client, url, timeout=25.0):
    r = client.get(url, follow_redirects=True, timeout=timeout)
    r.raise_for_status()
    return r


def scan_github_api(client, url):
    r = fetch_text(client, url)
    data = r.json()
    cands = []
    for rel in data[:8]:
        cands.append(
            {
                "title": rel.get("name") or rel.get("tag_name"),
                "url": rel.get("html_url"),
                "published_at": rel.get("published_at") or rel.get("created_at"),
                "snippet": (rel.get("body") or "")[:400],
                "channel": "github_releases_api",
            }
        )
    return cands


def scan_web(client, url, keywords):
    r = fetch_text(client, url)
    soup = BeautifulSoup(r.text, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text("\n", strip=True)
    page_date = extract_date_from_text(text[:2500])
    cands = []
    # headings + nearby
    for h in soup.find_all(re.compile(r"^h[1-4]$")):
        title = h.get_text(" ", strip=True)
        if not title or len(title) < 6:
            continue
        blob = title.lower()
        if keywords and not any(k.lower() in blob or k.lower() in text[:2000].lower() for k in keywords):
            # still keep changelog-like headings with dates/versions
            if not re.search(r"20\d{2}|v?\d+\.\d+", title):
                continue
        link = url
        a = h.find("a", href=True) or h.find_parent("a", href=True)
        if a:
            from urllib.parse import urljoin

            link = urljoin(url, a["href"])
        local_date = extract_date_from_text(title) or page_date
        cands.append({"title": title[:240], "url": link, "published_at": local_date, "snippet": title, "channel": "web"})
        if len(cands) >= 12:
            break
    if not cands:
        # page snapshot
        title = soup.title.get_text(strip=True) if soup.title else url
        hit = any(k.lower() in text.lower() for k in keywords) if keywords else True
        cands.append(
            {
                "title": title,
                "url": url,
                "published_at": page_date,
                "snippet": text[:500],
                "channel": "web_snapshot",
                "keyword_hit": hit,
            }
        )
    elif page_date and url.rstrip("/").count("/") >= 3:
        # article page: ensure at least one cand carries page date
        if not any(c.get("published_at") for c in cands):
            cands[0]["published_at"] = page_date
    return cands


def extract_date_from_text(text: str) -> str | None:
    if not text:
        return None
    # 2026-07-17 / 2026/07/17 / July 22, 2026 / 2026年7月17日
    m = re.search(r"(20\d{2})[-/年](\d{1,2})[-/月](\d{1,2})", text)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return datetime(y, mo, d, tzinfo=timezone.utc).isoformat()
    months = {
        "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
        "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    }
    m = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2}),?\s+(20\d{2})", text, re.I)
    if m:
        mo = months[m.group(1).lower()]
        return datetime(int(m.group(3)), mo, int(m.group(2)), tzinfo=timezone.utc).isoformat()
    return None


def parse_any_date(published_at: str | None):
    if not published_at:
        return None
    s = str(published_at).strip()
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        pass
    try:
        from email.utils import parsedate_to_datetime

        dt = parsedate_to_datetime(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        pass
    guessed = extract_date_from_text(s)
    if guessed:
        return datetime.fromisoformat(guessed)
    return None


def in_window(published_at: str | None, start: str, end: str) -> bool | None:
    dt = parse_any_date(published_at)
    if not dt:
        return None
    try:
        s = datetime.fromisoformat(start.replace("Z", "+00:00"))
        e = datetime.fromisoformat(end.replace("Z", "+00:00"))
        if s.tzinfo is None:
            s = s.replace(tzinfo=timezone.utc)
        if e.tzinfo is None:
            e = e.replace(tzinfo=timezone.utc)
        return s <= dt <= e
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default="config/competitors.registry.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--start", default="2026-07-17T00:00:00+08:00")
    ap.add_argument("--end", default="2026-07-23T23:59:59+08:00")
    args = ap.parse_args()
    reg = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    results = []
    with httpx.Client(headers=HEADERS) as client:
        for comp in reg["competitors"]:
            pages_checked = []
            candidates = []
            errors = []
            for page in comp.get("watch_pages", []):
                url = page["url"]
                method = page.get("method", "web")
                pages_checked.append({"role": page.get("role"), "url": url, "method": method})
                try:
                    if method == "github_api":
                        candidates.extend(scan_github_api(client, url))
                    elif method == "rss":
                        import feedparser

                        r = fetch_text(client, url)
                        parsed = feedparser.parse(r.content)
                        for e in parsed.entries[:15]:
                            title = (e.get("title") or "").strip()
                            link = e.get("link") or ""
                            if not title:
                                continue
                            if any(k.lower() in title.lower() for k in comp["keywords"]) or "chatgpt" in title.lower() or "agent" in title.lower() or "work" in title.lower():
                                candidates.append(
                                    {
                                        "title": title,
                                        "url": link,
                                        "published_at": e.get("published"),
                                        "snippet": BeautifulSoup(e.get("summary") or "", "lxml").get_text(" ", strip=True)[:300],
                                        "channel": "rss",
                                    }
                                )
                    else:
                        candidates.extend(scan_web(client, url, comp.get("keywords", [])))
                except Exception as e:
                    errors.append({"url": url, "error": str(e)})
                time.sleep(0.2)

            # fill missing dates from title/snippet; dedupe
            dedup = {}
            for c in candidates:
                if not c.get("published_at"):
                    c["published_at"] = extract_date_from_text((c.get("title") or "") + " " + (c.get("snippet") or ""))
                dedup[c.get("url") or c.get("title")] = c
            candidates = list(dedup.values())

            in_range = [c for c in candidates if in_window(c.get("published_at"), args.start, args.end) is True]
            maybe = [c for c in candidates if in_window(c.get("published_at"), args.start, args.end) is None]

            if in_range:
                verdict = f"本周窗口内发现 {len(in_range)} 条可确认时间的更新候选（见 candidates）。"
                status = "update_found"
            elif candidates and not errors:
                verdict = f"巡检到达官网/发布页，抓到 {len(candidates)} 条候选，但发布时间未能全部解析到本周窗口；需人工核对 maybe_in_window。"
                status = "candidates_need_date_check"
            elif errors and not candidates:
                verdict = "专项巡检失败：发布页不可达或被拦截。不能仅因 RSS 无文下结论。"
                status = "scan_failed"
            else:
                verdict = "已完成官网/发布页专项巡检，本周窗口内未发现可确认的重大产品更新。"
                status = "no_clear_update"

            results.append(
                {
                    "name": comp["name"],
                    "aliases": comp.get("aliases", []),
                    "keywords": comp.get("keywords", []),
                    "time_range": f"{args.start} — {args.end}",
                    "primary_update_channels": comp.get("primary_update_channels", []),
                    "sources_checked": pages_checked,
                    "candidates": candidates[:20],
                    "in_window_candidates": in_range[:20],
                    "maybe_in_window": maybe[:20],
                    "errors": errors,
                    "status": status,
                    "verdict": verdict,
                    "impact_note": "以官网/发布页为准；媒体转载仅作线索。",
                    "evidence_ids": [c.get("url") for c in (in_range or candidates)[:5] if c.get("url")],
                    "prompt_version": "v1.2",
                    "generated_at": now_iso(),
                }
            )

    out = {
        "meta": {"prompt_version": "v1.2", "generated_at": now_iso(), "adapter": "competitor_scan.py", "registry": args.registry},
        "competitors": results,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"competitors": len(results), "out": args.out, "statuses": {r["name"]: r["status"] for r in results}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
