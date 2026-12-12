"""Compute case metrics without joining independent report grains."""
import argparse
import json
from pathlib import Path
from collections import defaultdict
from admetrics.evidence import ratio, visible

def confirmed(row, cutoff, fields):
    return (visible(row, cutoff) and
            (not row.get("settles_on") or visible(row, cutoff, "settles_on")) and
            all(row.get(f) is not None for f in fields))

def compute(evidence):
    req=evidence["request"]
    cutoff=req["as_of"]
    reports=evidence["reports"]
    groups=defaultdict(list)
    for d in evidence["deliveries"]:
        groups[d["scope_id"],d["ad_id"]].append(d)
    result=[]
    for (scope,ad),ds in groups.items():
        ids={d["delivery_id"] for d in ds}
        def select(table, key, value, fields):
            selected=[]
            for did in sorted(ids):
                candidates=[r for r in reports[table] if r["delivery_id"]==did and r[key]==value and visible(r,cutoff)]
                if not candidates: return None
                latest=max(r["reported_on"] for r in candidates)
                candidates=[r for r in candidates if r["reported_on"]==latest]
                if len(candidates)!=1 or not confirmed(candidates[0],cutoff,fields): return None
                selected.append(candidates[0])
            return selected
        outcomes=select("outcome_reports","event",req["success_event"],["count"])
        secondary=select("secondary_reports","metric",req["secondary_metric"],["numerator","denominator"])
        spend=sum(d["spend_usd"] for d in ds)
        count=sum(r["count"] for r in outcomes) if outcomes is not None else None
        rate=ratio(sum(r["numerator"] for r in secondary),sum(r["denominator"] for r in secondary),100) if secondary is not None else None
        op=req["secondary_operator"]
        limit=float(req["secondary_limit_pct"])
        passes=None if rate is None else (rate<=limit if op=="<=" else rate>=limit if op==">=" else None)
        result.append({"scope_id":scope,"ad_id":ad,"historical_spend_usd":spend,"confirmed_outcomes":count,
                       "cost_per_outcome_usd":ratio(spend,count),"secondary_rate_pct":rate,
                       "secondary_pass":passes,"delivery_ids":sorted(ids),
                       "outcome_report_ids":[r["report_id"] for r in outcomes or []],
                       "secondary_report_ids":[r["report_id"] for r in secondary or []]})
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    result=compute(json.loads(a.evidence.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
