"""Run the full deterministic pipeline on scored requests without reading expected answers."""
import argparse,csv,json,traceback
from pathlib import Path
from collections import Counter
from admetrics.agent import run_case
from admetrics.evidence import load_case
from admetrics.allocation_validator import validate

def check(dataset,case_id):
    packet=run_case(dataset,case_id)
    d=packet["reasoning_view"]["decision"]
    plan={"case_id":case_id,"allocations_json":[{"scope":{"scope_id":a["scope_id"]},"ad_variant_id":a["ad_id"],"allocation_usd":a["budget_usd"]} for a in d["allocations"]],"unallocated_budget_usd":d["unallocated_budget_usd"]}
    verdict=validate(load_case(dataset,case_id),plan)
    json.dumps(packet,allow_nan=False)
    return {"case_id":case_id,"status":("review_required" if d.get("decision_status")=="financial_terms_required" else "pass") if verdict["passed"] else "constraint_failure","errors":verdict["errors"]}

def run(dataset):
    with (dataset/"marketing_requests.csv").open(encoding="utf-8-sig",newline="") as f:
        ids=[r["case_id"] for r in csv.DictReader(f)]
    if len(ids)!=500 or len(set(ids))!=500 or not all(ids): raise ValueError("Expected 500 unique scored IDs")
    rows=[]
    for i,case in enumerate(ids,1):
        try: rows.append(check(dataset,case))
        except Exception as exc: rows.append({"case_id":case,"status":"error","error":str(exc),"traceback":traceback.format_exc()})
        if i%50==0: print(f"Checked {i}/{len(ids)}",flush=True)
    return {"total":len(rows),"counts":dict(Counter(r["status"] for r in rows)),"cases":rows,"scope":"Runtime, JSON serialization and baseline rollout feasibility only; not scored accuracy or semantic correctness"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    dataset=a.dataset.resolve();output=a.output.resolve()
    if output==dataset or dataset in output.parents: raise ValueError("Output must be outside dataset")
    result=run(dataset)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="cases"},indent=2))
    raise SystemExit(0 if result["counts"].get("pass")==500 else 1)
if __name__=="__main__": main()
