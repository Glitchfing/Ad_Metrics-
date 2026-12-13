"""Validate official output structure, not semantic accuracy."""
import argparse,csv,json,math
from decimal import Decimal
from pathlib import Path

FIELDS=["case_id","allocations_json","unallocated_budget_usd","decision_metrics_json","creative_recommendations_json","comparisons_json","evidence_refs_json","rationale"]
STATUSES={"confirmed","pending","unavailable","partial_window","projected"}

def validate_row(row,request):
    if set(row)!=set(FIELDS): raise ValueError("Incorrect output fields")
    if row["case_id"]!=request["case_id"]: raise ValueError("Case mismatch")
    for k in FIELDS:
        if k.endswith("_json") and (not isinstance(row[k],list) or not all(isinstance(x,dict) for x in row[k])): raise ValueError(k+" must be an array of objects")
    def money(x):
        n=Decimal(str(x))
        if not n.is_finite() or n<0 or n!=n.quantize(Decimal(".01")): raise ValueError("Invalid monetary amount")
        return n
    seen=set(); total=money(row["unallocated_budget_usd"])
    for a in row["allocations_json"]:
        key=(a["ad_variant_id"],a["scope"]["scope_id"])
        if key in seen: raise ValueError("Duplicate allocation")
        seen.add(key); amount=money(a["allocation_usd"])
        if amount<=0: raise ValueError("Nonpositive allocation")
        total+=amount
    if total!=money(request["budget_usd"]): raise ValueError("Budget mismatch")
    for m in row["decision_metrics_json"]:
        for k in ("primary","secondary"):
            x=m[k]
            if not {"name","value","unit","status"}<=set(x) or x["status"] not in STATUSES: raise ValueError("Invalid metric")
            if x["value"] is not None and (type(x["value"]) not in (int,float) or not math.isfinite(x["value"])): raise ValueError("Invalid metric value")
        s=m["secondary"]
        if not {"operator","limit","meets_limit"}<=set(s) or (s["meets_limit"] is not None and type(s["meets_limit"]) is not bool): raise ValueError("Invalid guardrail")
    for c in row["comparisons_json"]:
        if c["status"] not in ("analyzed","proposed"): raise ValueError("Invalid comparison status")
        for k in ("arms","varied","held_fixed"):
            if not isinstance(c[k],list) or not all(isinstance(x,str) for x in c[k]): raise ValueError("Invalid comparison "+k)
        if c["status"]=="proposed" and (c["comparison_id"] is not None or not c.get("decision_rule")): raise ValueError("Invalid proposed comparison")
        if c["status"]=="analyzed" and (not c["comparison_id"] or not c.get("finding")): raise ValueError("Invalid completed comparison")
    for x in row["creative_recommendations_json"]:
        if not {"ad_variant_id","element","proposed_change","reference"}<=set(x): raise ValueError("Incomplete creative recommendation")
    for x in row["evidence_refs_json"]:
        if not x.get("source_id") or not x.get("detail"): raise ValueError("Incomplete evidence reference")
    if not isinstance(row["rationale"],str) or not row["rationale"].strip(): raise ValueError("Missing rationale")
    json.dumps(row,allow_nan=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--dataset",type=Path,required=True);p.add_argument("--csv",type=Path,required=True);p.add_argument("--pilot",action="store_true");a=p.parse_args()
    with (a.dataset/"marketing_requests.csv").open(encoding="utf-8-sig",newline="") as f: requests={r["case_id"]:r for r in csv.DictReader(f)}
    errors={};seen=set()
    with a.csv.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=FIELDS: raise ValueError("Incorrect header")
        for row in reader:
            cid=row["case_id"]
            try:
                if cid in seen: raise ValueError("Duplicate case")
                seen.add(cid)
                for k in FIELDS:
                    if k.endswith("_json"): row[k]=json.loads(row[k])
                validate_row(row,requests[cid])
            except Exception as exc: errors[cid]=str(exc)
    missing=sorted(set(requests)-seen)
    passed=not errors and (a.pilot or not missing)
    print(json.dumps({"passed":passed,"rows":len(seen),"errors":errors,"missing_count":len(missing),"semantic_accuracy_certified":False},indent=2))
    if not passed: raise SystemExit(1)
if __name__=="__main__": main()
