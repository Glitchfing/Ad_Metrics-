"""Diagnostic sample metric evaluator; does not grade semantic reasoning."""
import argparse
import csv
import json
import math
from pathlib import Path
from collections import Counter
from admetrics.evidence import load_case
from admetrics.decision_engine import decide

def numeric_match(actual, expected):
    if actual is None or expected is None:
        return actual is None and expected is None
    return math.isclose(float(actual), float(expected), rel_tol=0, abs_tol=0.005000001)

def compare_metrics(actual, expected, request):
    candidates={(r["scope_id"],r["ad_id"]):r for r in actual["candidate_decisions"]}
    checks=[]
    for row in json.loads(expected["decision_metrics_json"]):
        key=(row["scope"]["scope_id"],row["ad_variant_id"])
        candidate=candidates.get(key)
        for kind in ("primary","secondary"):
            target=row[kind]
            name=target["name"]
            field={"cost_per_outcome":"cost_per_outcome_usd","max_confirmed_outcomes":"confirmed_outcomes","net_value":"historical_net_value_usd"}.get(name) if kind=="primary" else "secondary_rate_pct" if name==request["secondary_metric"] else None
            item={"scope_id":key[0],"ad_id":key[1],"kind":kind,"name":name,"expected":target}
            if candidate is None:
                item["status"]="missing_candidate"
            elif field is None or field not in candidate:
                item["status"]="unsupported"
            else:
                value=candidate[field]
                item["actual_value"]=value
                item["value_match"]=numeric_match(value,target["value"])
                if kind=="secondary":
                    item["limit_match"]=candidate["secondary_pass"]==target.get("meets_limit")
                item["status"]="match" if item["value_match"] and item.get("limit_match",True) else "mismatch"
                item["actual_settlement_status"]=candidate.get("primary_statuses",{}).get(name) if kind=="primary" else candidate.get("secondary_status")
                item["settlement_status_checked"]=item["actual_settlement_status"] is not None
                item["settlement_status_match"]=item["actual_settlement_status"]==target["status"]
            checks.append(item)
    expected_refs={r["source_id"] for r in json.loads(expected["evidence_refs_json"])}
    actual_refs=set(actual["evidence_refs"])
    return {"metric_checks":checks,"evidence":{"expected_count":len(expected_refs),"matched_count":len(expected_refs & actual_refs),"missing_ids":sorted(expected_refs-actual_refs),"extra_ids":sorted(actual_refs-expected_refs)}}

def evaluate(dataset):
    with (dataset/"sample_output.csv").open(encoding="utf-8-sig",newline="") as f:
        expected=list(csv.DictReader(f))
    results=[]
    counts=Counter()
    for row in expected:
        cid=row["case_id"]
        try:
            evidence=load_case(dataset,cid)
            result=compare_metrics(decide(evidence),row,evidence["request"])
            counts.update(c["status"] for c in result["metric_checks"])
            results.append({"case_id":cid,**result})
        except Exception as exc:
            import traceback
            results.append({"case_id":cid,"error":str(exc),"traceback":traceback.format_exc()})
    return {"total_cases":len(results),"case_errors":sum("error" in r for r in results),"metric_counts":dict(counts),"settlement_counts":dict(Counter("match" if c["settlement_status_match"] else "mismatch" for r in results for c in r.get("metric_checks",[]) if c.get("settlement_status_checked"))),"scope":"Numeric metric and secondary pass agreement only; evidence ID overlap is diagnostic, not claim verification; settlement status reported separately","cases":results}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    dataset=a.dataset.resolve(); output=a.output.resolve()
    if dataset==output or dataset in output.parents: raise ValueError("Output must be outside dataset")
    result=evaluate(dataset)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="cases"},indent=2))
