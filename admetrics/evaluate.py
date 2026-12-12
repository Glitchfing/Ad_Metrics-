"""Evaluate prototype allocations against worked samples; not full semantic evaluation."""
import argparse
import csv
import json
import traceback
from decimal import Decimal
from pathlib import Path
from admetrics.evidence import load_case
from admetrics.decision_engine import decide

def compare(actual, expected):
    def amounts(rows, official=False):
        result={}
        for r in rows:
            key=(r["scope"]["scope_id"],r["ad_variant_id"]) if official else (r["scope_id"],r["ad_id"])
            amount=Decimal(str(r["allocation_usd"] if official else r["budget_usd"]))
            result[key]=result.get(key,Decimal(0))+amount
        return result
    a=amounts(actual["allocations"])
    b=amounts(json.loads(expected["allocations_json"]),True)
    checks={"allocation_match":a==b,"unallocated_match":Decimal(str(actual["unallocated_budget_usd"]))==Decimal(expected["unallocated_budget_usd"])}
    return checks

def evaluate(dataset):
    with (dataset/"sample_output.csv").open(encoding="utf-8-sig",newline="") as f:
        expected=list(csv.DictReader(f))
    with (dataset/"sample_marketing_requests.csv").open(encoding="utf-8-sig",newline="") as f:
        requests=list(csv.DictReader(f))
    by_id={r["case_id"]:r for r in expected}
    if len(by_id)!=len(expected) or len({r["case_id"] for r in requests})!=len(requests) or set(by_id)!={r["case_id"] for r in requests}:
        raise ValueError("Sample IDs missing or duplicated")
    results=[]
    for request in requests:
        cid=request["case_id"]
        try:
            actual=decide(load_case(dataset,cid))
            checks=compare(actual,by_id[cid])
            results.append({"case_id":cid,"status":"match" if all(checks.values()) else "mismatch","checks":checks,"actual_allocations":actual["allocations"],"expected_allocations":json.loads(by_id[cid]["allocations_json"]),"actual_unallocated":actual["unallocated_budget_usd"],"expected_unallocated":by_id[cid]["unallocated_budget_usd"]})
        except Exception as exc:
            results.append({"case_id":cid,"status":"error","error_type":type(exc).__name__,"error":str(exc),"traceback":traceback.format_exc()})
    return {"total":len(results),"counts":{s:sum(r["status"]==s for r in results) for s in ("match","mismatch","error")},"scope":"Exact allocation and unallocated budget only; not challenge accuracy","cases":results}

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
