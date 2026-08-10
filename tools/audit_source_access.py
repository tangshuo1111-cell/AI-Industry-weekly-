import argparse
import concurrent.futures
import json
import ssl
import urllib.error
import urllib.request
from pathlib import Path


def inspect(source):
    request = urllib.request.Request(
        source["url"],
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/138 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=20, context=ssl.create_default_context()) as response:
            body = response.read(1_000_000)
            text = body.decode(response.headers.get_content_charset() or "utf-8", errors="ignore").lower()
            signals = []
            for signal in ["captcha", "cloudflare", "access denied", "sign in", "subscribe to continue", "enable javascript"]:
                if signal in text:
                    signals.append(signal)
            if response.status == 200 and len(body) >= 5000:
                status = "accessible_with_restriction" if any(x in signals for x in ["captcha", "access denied", "subscribe to continue"]) else "accessible"
            else:
                status = "failed"
            return {
                "name": source["name"],
                "type": source["type"],
                "url": source["url"],
                "http_status": response.status,
                "bytes_sampled": len(body),
                "content_type": response.headers.get("Content-Type", ""),
                "final_url": response.geturl(),
                "signals": signals,
                "status": status,
            }
    except urllib.error.HTTPError as error:
        return {"name": source["name"], "type": source["type"], "url": source["url"], "http_status": error.code, "status": "blocked", "error": str(error.reason)}
    except Exception as error:
        return {"name": source["name"], "type": source["type"], "url": source["url"], "http_status": None, "status": "failed", "error": f"{type(error).__name__}: {error}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("catalog")
    args = ap.parse_args()
    sources = json.loads(Path(args.catalog).read_text(encoding="utf-8"))["sources"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        rows = list(pool.map(inspect, sources))
    rows.sort(key=lambda x: sources.index(next(s for s in sources if s["name"] == x["name"])))
    summary = {}
    for row in rows:
        summary[row["status"]] = summary.get(row["status"], 0) + 1
    print(json.dumps({"summary": summary, "sources": rows}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
