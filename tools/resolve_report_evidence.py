import argparse, json
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("analyzed")
    ap.add_argument("blueprint")
    ap.add_argument("output")
    args = ap.parse_args()
    analyzed = json.loads(Path(args.analyzed).read_text(encoding="utf-8"))
    by_url = {row["source_url"]: row["id"] for row in analyzed}
    data = json.loads(Path(args.blueprint).read_text(encoding="utf-8"))

    def resolve(value):
        if isinstance(value, dict):
            out = {key: resolve(item) for key, item in value.items() if key != "evidence_urls"}
            if "evidence_urls" in value:
                missing = [url for url in value["evidence_urls"] if url not in by_url]
                if missing: raise SystemExit("unknown evidence URL: " + ", ".join(missing))
                out["evidence_ids"] = [by_url[url] for url in value["evidence_urls"]]
            return out
        if isinstance(value, list): return [resolve(item) for item in value]
        return value

    result = resolve(data)
    result["source_ids"] = [row["id"] for row in analyzed if row.get("selected")]
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"trends": len(result["trends"]), "top_events": len(result["top_events"]), "sources": len(result["source_ids"])}, ensure_ascii=False))

if __name__ == "__main__": main()
