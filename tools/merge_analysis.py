import argparse, json
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("normalized")
    ap.add_argument("decisions")
    ap.add_argument("output")
    args = ap.parse_args()
    rows = json.loads(Path(args.normalized).read_text(encoding="utf-8"))
    decisions = json.loads(Path(args.decisions).read_text(encoding="utf-8"))
    missing = [row["source_url"] for row in rows if row["source_url"] not in decisions]
    if missing: raise SystemExit("missing analysis decisions: " + ", ".join(missing))
    result = [{**row, **decisions[row["source_url"]]} for row in rows]
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"analyzed": len(result), "selected": sum(bool(x["selected"]) for x in result)}, ensure_ascii=False))

if __name__ == "__main__": main()
