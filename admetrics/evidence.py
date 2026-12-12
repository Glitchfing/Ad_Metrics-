"""Read-only case evidence retrieval with explicit availability boundaries."""
import argparse
import csv
import json
from contextlib import closing
from datetime import date
from pathlib import Path
from admetrics.audit import open_readonly

def visible(row, cutoff, field="reported_on"):
    value=row.get(field)
    return bool(value) and date.fromisoformat(value)<=date.fromisoformat(cutoff)

def ratio(n,d,scale=1):
    return None if n is None or d is None or d<=0 else scale*n/d

def load_case(dataset,case_id):
    dataset=Path(dataset)
    requests=[]
    for name in ("marketing_requests.csv","sample_marketing_requests.csv"):
        with (dataset/name).open(encoding="utf-8-sig",newline="") as f:
            requests.extend(r for r in csv.DictReader(f) if r["case_id"]==case_id)
    if len(requests)!=1: raise ValueError("Expected exactly one request")
    request=requests[0]
    cutoff=request["as_of"]
    def rows(table):
        with closing(open_readonly(dataset/(table+".sqlite"))) as con:
            import sqlite3
            con.row_factory=sqlite3.Row
            return [dict(r) for r in con.execute("SELECT * FROM "+table)]
    scopes=[r for r in rows("case_scopes") if r["case_id"]==case_id]
    scope_ids={r["scope_id"] for r in scopes}
    ads=[r for r in rows("ads") if r["campaign_id"]==request["campaign_id"]]
    ad_ids={r["ad_id"] for r in ads}
    deliveries=[r for r in rows("delivery_report") if r["scope_id"] in scope_ids and r["ad_id"] in ad_ids and visible(r,cutoff,"delivery_date")]
    ids={r["delivery_id"] for r in deliveries}
    reports={}
    for table in ("outcome_reports","secondary_reports","ab_tests","video_segment_metrics"):
        reports[table]=[r for r in rows(table) if r["delivery_id"] in ids and visible(r,cutoff)]
    limits=[r for r in rows("ad_limits") if r["scope_id"] in scope_ids and r["ad_id"] in ad_ids and visible(r,cutoff) and visible(r,cutoff,"effective_on")]
    groups={}
    for r in deliveries:
        key=(r["scope_id"],r["ad_id"])
        g=groups.setdefault(key,{"scope_id":key[0],"ad_id":key[1],"spend_usd":0,"clicks":0,"impressions":0})
        for field in ("spend_usd","clicks","impressions"): g[field]+=r[field]
    for g in groups.values():
        g.update(ctr_pct=ratio(g["clicks"],g["impressions"],100),cpc_usd=ratio(g["spend_usd"],g["clicks"]),cpm_usd=ratio(g["spend_usd"],g["impressions"],1000))
    return {"request":request,"scopes":scopes,"ads":ads,"deliveries":deliveries,"limits":limits,"reports":reports,"delivery_metrics":list(groups.values()),"limitations":["Settlement and event semantics not yet resolved","No allocation or eligibility decision","Delivery date used as available delivery timestamp"]}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True)
    p.add_argument("--case",required=True)
    p.add_argument("--output",default="artifacts/evidence")
    a=p.parse_args()
    dataset,output=Path(a.dataset).resolve(),Path(a.output).resolve()
    if output==dataset or dataset in output.parents: raise ValueError("Output must be outside dataset")
    result=load_case(dataset,a.case)
    output.mkdir(parents=True,exist_ok=True)
    path=output/(a.case+".json")
    path.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({"case":a.case,"deliveries":len(result["deliveries"]),"report_counts":{k:len(v) for k,v in result["reports"].items()},"output":str(path)},indent=2))
