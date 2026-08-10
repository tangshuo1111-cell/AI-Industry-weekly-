import json
import os
import urllib.parse
import urllib.request
from pathlib import Path


def load_local_env(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def main() -> None:
    load_local_env(Path(".env.local"))
    key = os.environ.get("BESTBLOGS_API_KEY")
    if not key:
        raise SystemExit("BESTBLOGS_API_KEY is missing")

    params = urllib.parse.urlencode({
        "type": "article",
        "language": "all",
        "time": "1w",
        "score": "80+",
        "limit": 100,
        "page": 1,
    })
    url = f"https://api.bestblogs.dev/openapi/v2/resources?{params}"
    request = urllib.request.Request(
        url,
        headers={"X-API-KEY": key, "User-Agent": "AI-Industry-Weekly/1.0"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not payload.get("success"):
        raise SystemExit(payload.get("message") or "BestBlogs API request failed")

    output = Path("runtime/history/runs/2026-W30/bestblogs_openapi.json")
    output.write_text(json.dumps({
        "meta": {
            "collected_via": "BestBlogs OpenAPI v2",
            "endpoint": "/resources",
            "query": dict(urllib.parse.parse_qsl(params)),
        },
        "data": payload.get("data", []),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    data = payload.get("data", [])
    if isinstance(data, list):
        count = len(data)
    elif isinstance(data, dict):
        count = len(data.get("dataList", []))
    else:
        count = 0
    print(json.dumps({"output": str(output), "count": count}, ensure_ascii=False))


if __name__ == "__main__":
    main()
