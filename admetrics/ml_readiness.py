"""Read-only feasibility audit, not a trained model or causal spend forecast."""
import argparse
import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date
from pathlib import Path
from admetrics.audit import open_readonly

def read(dataset,table):
    with closing(open_readonly(dataset/(table+".sqlite"))) as con:
        con.row_factory=sqlite3.Row
        return [dict(r) for r in con.execute("SELECT * FROM "+table)]

def profile(deliveries,ads,reports):
    ad_campaign={}
    for a in ads:
        if a["ad_id"] in ad_campaign: raise ValueError("Duplicate ad ID")
        ad_campaign[a["ad_id"]]=a["campaign_id"]
    ids=[d["delivery_id"] for d in deliveries]
    if len(ids)!=len(set(ids)): raise ValueError("Duplicate delivery ID")
    delivery={d["delivery_id"]:d for d in deliveries}
    grouped=defaultdict(list)
    for r in reports:
        grouped[r["delivery_id"],r["event"]].append(r)
    targets=defaultdict(list)
    exclusions=Counter()
    diagnostics=Counter()
    for (did,event),rows in grouped.items():
        d=delivery.get(did)
        if d is None or not ad_campaign.get(d["ad_id"]):
            exclusions["missing_join"]+=1;continue
        try:
            observed=date.fromisoformat(d["delivery_date"])
            latest=max(date.fromisoformat(r["reported_on"]) for r in rows)
            candidates=[r for r in rows if date.fromisoformat(r["reported_on"])==latest]
            if len(candidates)!=1:
                exclusions["ambiguous_latest"]+=1;continue
            r=candidates[0]
            settled=date.fromisoformat(r["settles_on"]) if r.get("settles_on") else latest
            available=max(latest,settled)
            if latest<observed or settled<observed or r["count"] is None or r["count"]<0:
                exclusions["invalid_or_missing_target"]+=1;continue
        except (ValueError,TypeError,KeyError) as exc:
            exclusions["invalid_dates_or_fields"]+=1
            diagnostics[str(type(exc).__name__)+": "+str(exc)]+=1
            continue
        targets[event].append({"delivery_id":did,"campaign_id":ad_campaign[d["ad_id"]],
                               "observed":observed,"available":available,"count":r["count"]})
    result={}
    for event,rows in sorted(targets.items()):
        dates=sorted({r["observed"] for r in rows})
        cutoff=dates[len(dates)*4//5] if len(dates)>1 else None
        test=[r for r in rows if cutoff and r["observed"]>=cutoff]
        test_groups={r["campaign_id"] for r in test}
        train=[r for r in rows if cutoff and r["observed"]<cutoff and r["available"]<cutoff and r["campaign_id"] not in test_groups]
        result[event]={"observations":len(rows),"campaigns":len({r["campaign_id"] for r in rows}),
                       "zero_targets":sum(r["count"]==0 for r in rows),
                       "cutoff":cutoff.isoformat() if cutoff else None,
                       "strict_train_rows":len(train),"test_rows":len(test),
                       "train_campaigns":len({r["campaign_id"] for r in train}),
                       "test_campaigns":len(test_groups),
                       "status":"candidate_split" if train and test else "insufficient_strict_split"}
    return {"events":result,"exclusions":dict(exclusions),"diagnostics":dict(diagnostics),"status":"readiness_only",
            "limitations":["Missing settlement date uses report date provisionally; settlement semantics require verification","Latest recorded targets are retrospective, not features","No feature availability or independent cohort certification","Strict combined campaign and temporal split is diagnostic; no model trained"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    dataset=a.dataset.resolve();output=a.output.resolve()
    if output==dataset or dataset in output.parents: raise ValueError("Output must be outside dataset")
    result=profile(read(dataset,"delivery_report"),read(dataset,"ads"),read(dataset,"outcome_reports"))
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
