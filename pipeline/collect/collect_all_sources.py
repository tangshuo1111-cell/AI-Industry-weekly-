"""COLLECT stage: preserve source-provided RSS content and web discovery facts."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import feedparser
import httpx
from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[2]
CONTENT_TYPES = {
    "rss_full_text",
    "rss_summary",
    "title_only",
    "web_full_text",
    "web_excerpt",
}
CONTENT_ORIGINS = {"source_provided", "page_extracted", "agent_generated"}
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/126 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def stable_id(source_name: str, source_url: str) -> str:
    value = f"{source_name}\n{source_url}".encode("utf-8")
    return "RAW_" + hashlib.sha256(value).hexdigest()[:20]


def parse_date(value) -> str | None:
    if not value:
        return None
    try:
        if hasattr(value, "tm_year"):
            return datetime(*value[:6], tzinfo=timezone.utc).isoformat()
        parsed = parsedate_to_datetime(str(value))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat()
    except Exception:
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc).isoformat()
        except Exception:
            normalized = str(value).strip()
            for pattern in (
                "%b %d, %Y",
                "%B %d, %Y",
                "%Y/%m/%d",
                "%Y/%m/%d %H:%M",
                "%Y-%m-%d %H:%M",
            ):
                try:
                    return datetime.strptime(
                        normalized, pattern
                    ).replace(tzinfo=timezone.utc).isoformat()
                except ValueError:
                    continue
            return None


def html_to_text(value: str | None) -> str | None:
    if not value:
        return None
    return BeautifulSoup(value, "lxml").get_text(" ", strip=True) or None


def read_fixture(url: str) -> bytes:
    relative = url.removeprefix("fixture://")
    path = (ROOT / relative).resolve()
    fixture_root = (ROOT / "tests/fixtures").resolve()
    if fixture_root not in path.parents:
        raise ValueError("fixture URL escapes tests/fixtures")
    return path.read_bytes()


def fetch_bytes(client: httpx.Client, url: str, timeout: float = 25.0) -> bytes:
    if url.startswith("fixture://"):
        return read_fixture(url)
    response = client.get(url, follow_redirects=True, timeout=timeout)
    response.raise_for_status()
    return response.content


def fetch_text(client: httpx.Client, url: str, timeout: float = 25.0) -> tuple[str, str]:
    if url.startswith("fixture://"):
        return read_fixture(url).decode("utf-8"), url
    response = client.get(url, follow_redirects=True, timeout=timeout)
    response.raise_for_status()
    content_type = response.headers.get("content-type", "")
    if "html" not in content_type and not response.text.lstrip().startswith("<"):
        raise ValueError(f"not HTML: {content_type}")
    return response.text, str(response.url)


def entry_content(entry) -> tuple[str, str, dict]:
    summary_raw = entry.get("summary") or entry.get("description") or None
    content_values = entry.get("content") or []
    full_raw = None
    if content_values:
        full_raw = content_values[0].get("value") or None

    summary_text = html_to_text(summary_raw)
    full_text = html_to_text(full_raw)
    if full_text and (
        not summary_text
        or len(full_text) >= max(500, int(len(summary_text) * 1.25))
    ):
        content_type = "rss_full_text"
        basis = "feed content field materially longer than summary"
    elif summary_text or full_text:
        content_type = "rss_summary"
        basis = "feed provides description/summary but no confirmed full text"
        if not summary_raw and full_raw:
            summary_raw = full_raw
            summary_text = full_text
        full_raw = None
        full_text = None
    else:
        content_type = "title_only"
        basis = "feed provides title/link only"

    return content_type, "source_provided", {
        "source_summary_raw": summary_raw,
        "source_summary_text": summary_text,
        "full_text_raw": full_raw,
        "full_text_text": full_text,
        "web_excerpt": None,
        "content_type_basis": basis,
    }


def base_item(source: dict, source_url: str, title: str) -> dict:
    return {
        "id": stable_id(source["name"], source_url),
        "title": title.strip(),
        "source_name": source["name"],
        "source_home_url": source.get("url"),
        "source_url": source_url,
        "published_at": None,
        "source_type": source.get("type", "media"),
        "source_weight": source.get("weight"),
        "language": "unknown",
        "collection_method": None,
        "content_type": None,
        "content_origin": None,
        "source_summary_raw": None,
        "source_summary_text": None,
        "full_text_raw": None,
        "full_text_text": None,
        "web_excerpt": None,
        "content_type_basis": None,
        "collected_at": now_iso(),
    }


def collect_rss(client: httpx.Client, source: dict, max_items: int) -> list[dict]:
    feed_url = source.get("feed_url")
    if not feed_url:
        raise ValueError("feed_url missing")
    parsed = feedparser.parse(fetch_bytes(client, feed_url))
    if getattr(parsed, "bozo", False) and not parsed.entries:
        raise ValueError(f"RSS parse failed: {parsed.bozo_exception}")

    items: list[dict] = []
    for entry in parsed.entries[:max_items]:
        link = (entry.get("link") or entry.get("id") or "").strip()
        title = html_to_text(entry.get("title")) or ""
        if not link or not title:
            continue
        item = base_item(source, link, title)
        content_type, origin, content = entry_content(entry)
        item.update(content)
        item.update(
            {
                "published_at": parse_date(
                    entry.get("published_parsed")
                    or entry.get("updated_parsed")
                    or entry.get("published")
                    or entry.get("updated")
                ),
                "collection_method": "rss",
                "content_type": content_type,
                "content_origin": origin,
                "feed_url": feed_url,
            }
        )
        items.append(item)
    if not items:
        raise ValueError("RSS returned no valid entries")
    return items


def discover_web_items(
    source: dict, html: str, base_url: str, max_items: int
) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    candidates: list[tuple[int, str, str]] = []
    seen: set[str] = set()
    base_host = urlparse(base_url).netloc.split(":")[0]
    allowed_host_suffixes = source.get("allowed_host_suffixes", [])
    configured_patterns = [
        re.compile(pattern, re.IGNORECASE)
        for pattern in source.get("article_path_patterns", [])
    ]
    required_patterns = [
        re.compile(pattern, re.IGNORECASE)
        for pattern in source.get("required_article_path_patterns", [])
    ]
    for anchor in soup.find_all("a", href=True):
        title = anchor.get_text(" ", strip=True)
        full = urljoin(base_url, anchor["href"].strip())
        parsed = urlparse(full)
        if not title or not 12 <= len(title) <= 240:
            continue
        candidate_host = parsed.netloc.split(":")[0]
        if candidate_host != base_host and not any(
            candidate_host == suffix.lstrip(".")
            or candidate_host.endswith(suffix)
            for suffix in allowed_host_suffixes
        ):
            continue
        normalized = full.split("#")[0]
        if normalized in seen:
            continue
        seen.add(normalized)
        path = parsed.path.lower()
        if any(token in path for token in ["/login", "/signup", "/search", "/tag/"]):
            continue
        if required_patterns and not any(
            pattern.search(parsed.path) for pattern in required_patterns
        ):
            continue
        score = 0
        if re.search(r"/20\d{2}/", path):
            score += 3
        if any(token in path for token in ["blog", "news", "article", "post", "release"]):
            score += 2
        if any(pattern.search(parsed.path) for pattern in configured_patterns):
            score += 4
        if any("\u4e00" <= char <= "\u9fff" for char in title) or title.count(" ") >= 3:
            score += 1
        if score:
            candidates.append((score, title, normalized))

    candidates.sort(key=lambda row: (-row[0], -len(row[1]), row[2]))
    items: list[dict] = []
    for score, title, link in candidates[:max_items]:
        item = base_item(source, link, title)
        item.update(
            {
                "collection_method": "web_discovery",
                "content_type": "title_only",
                "content_origin": "page_extracted",
                "content_type_basis": "article link and anchor title discovered on source page",
                "discovery_page_url": base_url,
                "discovery_score": score,
            }
        )
        items.append(item)
    return items


def enrich_article_metadata(
    client: httpx.Client, source: dict, item: dict
) -> dict:
    html, final_url = fetch_text(client, item["source_url"])
    soup = BeautifulSoup(html, "lxml")

    def meta_value(*keys: str) -> str | None:
        for key in keys:
            tag = soup.find(
                "meta", attrs={"property": key}
            ) or soup.find("meta", attrs={"name": key})
            if tag and tag.get("content"):
                return tag["content"].strip()
        return None

    page_title = meta_value("og:title", "twitter:title")
    description = meta_value(
        "og:description", "description", "twitter:description"
    )
    published = meta_value(
        "article:published_time", "pubdate", "date", "datePublished"
    )

    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            stack = [json.loads(tag.string or tag.get_text())]
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        while stack:
            value = stack.pop()
            if isinstance(value, list):
                stack.extend(value)
                continue
            if not isinstance(value, dict):
                continue
            stack.extend(value.values())
            article_type = value.get("@type")
            if article_type not in ("Article", "NewsArticle", "BlogPosting"):
                continue
            page_title = page_title or value.get("headline")
            description = description or value.get("description")
            published = published or value.get("datePublished")

    parsed_published = parse_date(published)

    if not parsed_published:
        for pattern in source.get("published_date_regexes", []):
            date_match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
            if date_match:
                parsed_published = parse_date(date_match.group(1).strip())
                if parsed_published:
                    break

    if not parsed_published:
        date_match = re.search(
            r"<li[^>]*>\s*(20\d{2}-\d{2}-\d{2})\s*<",
            html,
            re.IGNORECASE,
        )
        parsed_published = (
            parse_date(date_match.group(1)) if date_match else None
        )

    if page_title:
        item["title"] = html_to_text(page_title) or item["title"]
    if description:
        item["web_excerpt"] = html_to_text(description)
        item["content_type"] = "web_excerpt"
    item["published_at"] = parsed_published
    item["source_url"] = final_url
    item["metadata_enriched"] = True
    item["content_type_basis"] = (
        "article page public metadata only; body not stored"
    )
    return item


def collect_sitemap(
    client: httpx.Client, source: dict, max_items: int
) -> list[dict]:
    sitemap_url = source["sitemap_url"]
    xml = fetch_bytes(client, sitemap_url).decode("utf-8", errors="replace")
    soup = BeautifulSoup(xml, "xml")
    path_patterns = [
        re.compile(pattern, re.IGNORECASE)
        for pattern in source.get("sitemap_url_patterns", [])
    ]
    rows: list[tuple[str, str]] = []
    for node in soup.find_all("url"):
        loc = node.find("loc")
        if not loc or not loc.get_text(strip=True):
            continue
        link = loc.get_text(strip=True)
        if path_patterns and not any(
            pattern.search(link) for pattern in path_patterns
        ):
            continue
        lastmod = node.find("lastmod")
        rows.append(
            (
                lastmod.get_text(strip=True) if lastmod else "",
                link,
            )
        )
    rows.sort(key=lambda row: (row[0], row[1]), reverse=True)
    items: list[dict] = []
    for _, link in rows:
        placeholder = f"Official update {urlparse(link).path.rsplit('/', 1)[-1]}"
        item = base_item(source, link, placeholder)
        item.update(
            {
                "collection_method": "sitemap_discovery",
                "content_type": "title_only",
                "content_origin": "page_extracted",
                "content_type_basis": (
                    "URL discovered in official sitemap; article page "
                    "public metadata only; body not stored"
                ),
                "discovery_page_url": sitemap_url,
            }
        )
        try:
            enrich_article_metadata(client, source, item)
        except Exception as exc:
            item["metadata_enriched"] = False
            item["metadata_enrichment_error"] = str(exc)
        if item["title"] != placeholder:
            items.append(item)
        if len(items) >= max_items:
            break
    return items


def collect_web(client: httpx.Client, source: dict, max_items: int) -> list[dict]:
    urls = [source.get("url"), *(source.get("alt_urls") or [])]
    errors: list[str] = []
    for url in (item for item in urls if item):
        try:
            html, final_url = fetch_text(client, url)
            items = discover_web_items(source, html, final_url, max_items)
            if items or not source.get("render_js"):
                if source.get("enrich_article_metadata"):
                    for item in items:
                        try:
                            enrich_article_metadata(client, source, item)
                        except Exception as exc:
                            item["metadata_enriched"] = False
                            item["metadata_enrichment_error"] = str(exc)
                return items
            from playwright.sync_api import sync_playwright

            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(url, wait_until="networkidle", timeout=45000)
                rendered_html = page.content()
                rendered_url = page.url
                browser.close()
            items = discover_web_items(
                source, rendered_html, rendered_url, max_items
            )
            if source.get("enrich_article_metadata"):
                for item in items:
                    try:
                        enrich_article_metadata(client, source, item)
                    except Exception as exc:
                        item["metadata_enriched"] = False
                        item["metadata_enrichment_error"] = str(exc)
            return items
        except Exception as exc:
            errors.append(f"{url}: {exc}")
    raise RuntimeError("; ".join(errors) or "source URL missing")


def validate_item(item: dict) -> None:
    if item["content_type"] not in CONTENT_TYPES:
        raise ValueError(f"invalid content_type: {item['content_type']}")
    if item["content_origin"] not in CONTENT_ORIGINS:
        raise ValueError(f"invalid content_origin: {item['content_origin']}")
    if item["content_type"] == "rss_full_text" and not item["full_text_text"]:
        raise ValueError("rss_full_text without full_text_text")
    if item["content_type"] == "rss_summary" and not item["source_summary_text"]:
        raise ValueError("rss_summary without source_summary_text")
    if item["content_type"] == "title_only" and any(
        item.get(field) for field in ("full_text_text", "web_excerpt")
    ):
        raise ValueError("title_only item contains body text")


def write_json(path: Path, value, overwrite: bool) -> None:
    if path.exists() and not overwrite:
        raise FileExistsError(f"immutable output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def collect(
    registry_path: Path,
    out_dir: Path,
    include_disabled: bool = False,
    max_items_per_source: int = 40,
    overwrite: bool = False,
) -> dict:
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    sources = registry["sources"]
    collected_at = now_iso()
    items: list[dict] = []
    health: list[dict] = []

    with httpx.Client(headers=HEADERS, http2=False) as client:
        for source in sources:
            started = time.perf_counter()
            row = {
                "source_name": source["name"],
                "source_type": source.get("type"),
                "enabled": source.get("enabled", True),
                "configured_access": source.get("access"),
                "status": "pending",
                "method": None,
                "item_count": 0,
                "content_type_counts": {},
                "error": None,
                "remediation": None,
                "duration_ms": 0,
            }
            if not row["enabled"] and not include_disabled:
                row["status"] = "skipped_disabled"
                row["remediation"] = (
                    "保持禁用；只有配置可靠采集方式后才能重新启用。"
                )
                health.append(row)
                continue
            if source.get("collection_strategy") == "repost_monitor":
                row["status"] = "skipped_repost_monitor"
                row["error"] = "discovered through configured monitor_via sources"
                row["remediation"] = (
                    "通过配置的 monitor_via 来源发现转载线索，不直连补采。"
                )
                health.append(row)
                continue
            try:
                if source.get("sitemap_url"):
                    got = collect_sitemap(
                        client, source, max_items_per_source
                    )
                    row["method"] = "sitemap_discovery"
                    row["status"] = "success" if got else "success_no_items"
                elif source.get("feed_url"):
                    try:
                        got = collect_rss(
                            client, source, max_items_per_source
                        )
                        row["method"] = "rss"
                        row["status"] = "success"
                    except Exception as rss_error:
                        got = collect_web(
                            client, source, max_items_per_source
                        )
                        row["method"] = "web_fallback"
                        row["status"] = "success_degraded"
                        row["error"] = f"RSS failed: {rss_error}"
                        row["remediation"] = (
                            "已降级为网页标题发现；需要修复 Feed 或新增定向适配器。"
                        )
                else:
                    got = collect_web(client, source, max_items_per_source)
                    row["method"] = "web_discovery"
                    row["status"] = "success" if got else "success_no_items"
                if not got:
                    row["status"] = (
                        "success_no_items_degraded"
                        if row["method"] == "web_fallback"
                        else "success_no_items"
                    )
                    row["remediation"] = (
                        "页面可访问但没有抽取到文章链接；需要可靠 RSS 或定向列表适配器。"
                    )
                for item in got:
                    validate_item(item)
                items.extend(got)
                row["item_count"] = len(got)
                for item in got:
                    kind = item["content_type"]
                    row["content_type_counts"][kind] = (
                        row["content_type_counts"].get(kind, 0) + 1
                    )
            except Exception as exc:
                row["status"] = "failed"
                row["error"] = str(exc)
                row["remediation"] = (
                    "检查备用 Feed/官方栏目；仍被拦截时使用独立浏览器采集器，"
                    "但不得回写已冻结 raw_news.json。"
                )
            row["duration_ms"] = int(
                (time.perf_counter() - started) * 1000
            )
            health.append(row)

    seen: set[str] = set()
    unique_items: list[dict] = []
    for item in items:
        if item["id"] in seen:
            continue
        seen.add(item["id"])
        unique_items.append(item)

    type_counts: dict[str, int] = {}
    for item in unique_items:
        type_counts[item["content_type"]] = (
            type_counts.get(item["content_type"], 0) + 1
        )
    source_counts = {
        "total": len(sources),
        "success": sum(
            1 for row in health if row["status"].startswith("success")
        ),
        "productive": sum(
            1
            for row in health
            if row["status"].startswith("success") and row["item_count"] > 0
        ),
        "reachable_no_items": sum(
            1
            for row in health
            if row["status"].startswith("success") and row["item_count"] == 0
        ),
        "failed": sum(1 for row in health if row["status"] == "failed"),
        "skipped": sum(
            1 for row in health if row["status"].startswith("skipped")
        ),
    }
    raw = {
        "meta": {
            "schema_version": "collect.v1",
            "stage": "COLLECT",
            "generated_at": collected_at,
            "source_registry": str(registry_path).replace("\\", "/"),
            "source_counts": source_counts,
            "item_count": len(unique_items),
            "content_type_counts": type_counts,
            "immutable": True,
        },
        "items": unique_items,
    }
    health_doc = {
        "meta": {
            "schema_version": "source-health.v1",
            "stage": "COLLECT",
            "generated_at": collected_at,
            "source_counts": source_counts,
        },
        "sources": health,
    }
    write_json(out_dir / "raw_news.json", raw, overwrite)
    write_json(out_dir / "source_health.json", health_doc, overwrite)
    return {
        "status": "passed",
        "stage": "COLLECT",
        "out_dir": str(out_dir),
        "source_counts": source_counts,
        "item_count": len(unique_items),
        "content_type_counts": type_counts,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--registry", default="config/sources.registry.json"
    )
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--include-disabled", action="store_true")
    parser.add_argument("--max-items-per-source", type=int, default=40)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    result = collect(
        Path(args.registry),
        Path(args.out_dir),
        include_disabled=args.include_disabled,
        max_items_per_source=args.max_items_per_source,
        overwrite=args.overwrite,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
