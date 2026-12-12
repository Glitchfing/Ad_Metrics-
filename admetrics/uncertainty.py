"""Descriptive sensitivity ranges, not calibrated prediction intervals."""
import argparse
import json
from collections import defaultdict
from math import isfinite
from pathlib import Path
from admetrics.statistical_baseline import observations
from admetrics.ml_readiness import read

def assess(history,budget,min_groups=3):
    budget=float(budget)
    if not isfinite(budget) or budget<0: raise ValueError("Invalid budget")
    if min_groups<2: raise ValueError("At least two groups required")
    groups=defaultdict(lambda:[0.,0.])
    ids=set()
    for r in history:
        if r["delivery_id"] in ids: raise ValueError("Duplicate delivery")
        ids.add(r["delivery_id"])
        s,c=float(r["spend"]),float(r["count"])
        if not isfinite(s) or not isfinite(c) or s<=0 or c<0: raise ValueError("Invalid history")
        g=groups[r["observed"]];g[0]+=s;g[1]+=c
    if len({(r["campaign"],r["event"]) for r in history})>1: raise ValueError("Mixed campaign or event")
    if len(groups)<min_groups:
        return {"status":"insufficient_evidence","groups":len(groups),"projection":None}
    spend=sum(g[0] for g in groups.values());count=sum(g[1] for g in groups.values())
    rate=count/spend
    loo=[(count-c)/(spend-s) for s,c in groups.values()]
    rates=[c/s for s,c in groups.values()]
    flags=[]
    if budget>max(r["spend"] for r in history): flags.append("above_observed_delivery_spend")
    if count==0: flags.append("all_zero_history")
    return {"status":"descriptive_only","groups":len(groups),"history_rows":len(history),
            "rate":rate,"projection":budget*rate,"flags":flags,
            "historical_rate_range":[min(rates),max(rates)],
            "leave_one_date_out_projection_range":[budget*min(loo),budget*max(loo)],
            "scenario_projection_range":[budget*min(rates),budget*max(rates)],
            "max_date_spend_share":max(g[0] for g in groups.values())/spend,
            "interval_type":"sensitivity_not_probability"}

def backtest(rows):
    results=defaultdict(lambda:{"total":0,"assessed":0,"abstained":0,"scenario_hits":0,"extrapolated":0})
    for target in rows:
        key=target["event"];g=results[key];g["total"]+=1
        history=[r for r in rows if r["event"]==key and r["campaign"]==target["campaign"]
                 and r["observed"]<target["observed"] and r["available"]<target["observed"]]
        a=assess(history,target["spend"])
        if a["projection"] is None: g["abstained"]+=1;continue
        g["assessed"]+=1
        lo,hi=a["scenario_projection_range"]
        g["scenario_hits"]+=lo<=target["count"]<=hi
        g["extrapolated"]+="above_observed_delivery_spend" in a["flags"]
    return dict(results)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args();ds=a.dataset.resolve();out=a.output.resolve()
    if out==ds or ds in out.parents: raise ValueError("Output must be outside dataset")
    rows=observations(read(ds,"delivery_report"),read(ds,"ads"),read(ds,"outcome_reports"))
    result={"observations":len(rows),"events":backtest(rows),
            "limitations":["Three distinct delivery dates is a provisional minimum, not proof of independence",
            "Scenario ranges are not confidence or prediction intervals",
            "Actual target spend is retrospective; settlement fallback remains provisional",
            "No changes to production allocation"]}
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({"observations":len(rows),"output":str(out)},indent=2))
if __name__=="__main__": main()
