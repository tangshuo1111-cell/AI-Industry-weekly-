import argparse, json, re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

def evaluate(row, policy):
    text=f"{row.get('title','')} {row.get('description','')}".lower()
    role=row.get('source_role',row.get('category','unknown'))
    directions={}
    for name,rule in policy['business_relevance'].items():
        hits=[term for term in rule['terms'] if term.lower() in text]
        directions[name]={'hits':hits,'score':rule['weight']*min(len(hits),3)}
    importance_hits=[term for term in policy['importance_signals']['terms'] if term.lower() in text]
    noise_hits=[term for term in policy['noise_penalties']['terms'] if term.lower() in text]
    source_score=policy['source_role_weights'].get(role,2)
    total=source_score+sum(x['score'] for x in directions.values())+policy['importance_signals']['weight']*min(len(importance_hits),3)+policy['noise_penalties']['weight']*len(noise_hits)
    return {'total':total,'source_score':source_score,'directions':directions,'importance_hits':importance_hits,'noise_hits':noise_hits}

def clean(text): return re.sub(r"\s+", " ", text or "").strip()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("input"); ap.add_argument("output"); ap.add_argument("--policy",default="config/intelligence-policy.v1.json"); ap.add_argument("--limit",type=int,default=40); ap.add_argument("--max-per-publisher",type=int,default=4); ap.add_argument("--start",required=True); a=ap.parse_args()
    raw=json.loads(Path(a.input).read_text(encoding="utf-8"))["data"]
    policy=json.loads(Path(a.policy).read_text(encoding="utf-8"))
    start=datetime.fromisoformat(a.start.replace("Z","+00:00")); start=start if start.tzinfo else start.replace(tzinfo=timezone.utc)
    rows=[]
    for row in raw.get("rss",[])+raw.get("discovery",[]):
        try: published=datetime.fromisoformat(row["published_date"].replace("Z","+00:00"))
        except Exception: continue
        if published>=start: rows.append(row)
    rows.sort(key=lambda row:(evaluate(row,policy)['total'],row.get("published_date","")),reverse=True)
    counts=Counter(); selected=[]; seen=set()
    for row in rows:
        source=row.get("source","Unknown"); url=row.get("url","").split("?")[0].rstrip("/")
        assessment=evaluate(row,policy)
        if not url or url in seen or not any(x['hits'] for x in assessment['directions'].values()) or counts[source]>=a.max_per_publisher: continue
        selected.append({"id":row["id"],"title":clean(row["title"]),"source_name":source,"source_url":url,"published_at":row["published_date"],"language":"unknown","content":clean(row.get("description",""))[:6000] or clean(row["title"]),"source_type":row.get("source_role",row.get("category","unknown")),"pipeline":"prismflow-adapters","collection_score":assessment['total'],"relevance_evidence":assessment,"metadata":row.get("metadata",{})})
        counts[source]+=1; seen.add(url)
        if len(selected)>=a.limit: break
    Path(a.output).write_text(json.dumps(selected,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"selected":len(selected),"publishers":dict(counts)},ensure_ascii=False))

if __name__=="__main__": main()
