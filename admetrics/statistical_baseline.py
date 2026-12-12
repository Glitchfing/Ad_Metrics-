"""Descriptive spend-conditioned baseline, not a causal forecast."""
import argparse
import json
from collections import defaultdict
from datetime import date
from math import isfinite, sqrt
from pathlib import Path
from admetrics.ml_readiness import read

def observations(deliveries,ads,reports):
    catalog={a["ad_id"]:a["campaign_id"] for a in ads}
    if len(catalog)!=len(ads): raise ValueError("Duplicate ad IDs")
    ds={d["delivery_id"]:d for d in deliveries}
    if len(ds)!=len(deliveries): raise ValueError("Duplicate delivery IDs")
    groups=defaultdict(list)
    for r in reports: groups[r["delivery_id"],r["event"]].append(r)
    result=[]
    for (did,event),rows in groups.items():
        d=ds.get(did)
        if not d or not catalog.get(d["ad_id"]): continue
        try:
            observed=date.fromisoformat(d["delivery_date"])
            spend=float(d["spend_usd"])
            if not isfinite(spend) or spend<=0: continue
            latest=max(date.fromisoformat(r["reported_on"]) for r in rows)
            candidates=[r for r in rows if date.fromisoformat(r["reported_on"])==latest]
            if len(candidates)!=1: continue
            r=candidates[0]
            count=float(r["count"])
            if not isfinite(count) or count<0 or latest<observed: continue
            settled=date.fromisoformat(r["settles_on"]) if r.get("settles_on") else latest
            if settled<observed: continue
        except (ValueError,TypeError,KeyError): continue
        result.append(dict(delivery_id=did,event=event,campaign=catalog[d["ad_id"]],
                           observed=observed,available=max(latest,settled),spend=spend,count=count))
    return result

def predict(history,target,mode="within_campaign"):
    if mode not in ("within_campaign","unseen_campaign"): raise ValueError("Invalid mode")
    eligible=[r for r in history if r["event"]==target["event"] and
              r["delivery_id"]!=target["delivery_id"] and r["observed"]<target["observed"]
              and r["available"]<target["observed"] and
              ((r["campaign"]==target["campaign"])==(mode=="within_campaign"))]
    if not eligible: return None
    spend=sum(r["spend"] for r in eligible)
    rate=sum(r["count"] for r in eligible)/spend
    return {"prediction":target["spend"]*rate,"rate":rate,"history_rows":len(eligible),
            "mean_baseline":sum(r["count"] for r in eligible)/len(eligible)}

def evaluate(rows,mode):
    groups=defaultdict(list)
    for target in rows:
        p=predict(rows,target,mode)
        groups[target["event"]].append((target,p))
    result={}
    for event,items in sorted(groups.items()):
        scored=[(t,p) for t,p in items if p is not None]
        errors=[p["prediction"]-t["count"] for t,p in scored]
        mean_errors=[p["mean_baseline"]-t["count"] for t,p in scored]
        n=len(errors)
        result[event]={"total":len(items),"scored":n,"coverage":n/len(items),
                       "mae":sum(map(abs,errors))/n if n else None,
                       "rmse":sqrt(sum(e*e for e in errors)/n) if n else None,
                       "mean_baseline_mae":sum(map(abs,mean_errors))/n if n else None}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    ds=a.dataset.resolve();out=a.output.resolve()
    if out==ds or ds in out.parents: raise ValueError("Output must be outside dataset")
    rows=observations(read(ds,"delivery_report"),read(ds,"ads"),read(ds,"outcome_reports"))
    report={"observations":len(rows),"within_campaign":evaluate(rows,"within_campaign"),
            "unseen_campaign":evaluate(rows,"unseen_campaign"),
            "limitations":["Retrospective spend-conditioned evaluation; actual spend is not a verified pre-delivery feature",
            "Missing settlement date provisionally uses reporting date",
            "Latest snapshot only; earlier available revisions not reconstructed",
            "Cross-campaign event name equality does not establish semantic comparability",
            "No causal inference, uncertainty calibration or production deployment"]}
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps({"observations":len(rows),"output":str(out)},indent=2))
if __name__=="__main__": main()
