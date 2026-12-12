"""Extract candidate terms; assess only explicitly reviewed structured plans."""
import re
import json
import argparse
from pathlib import Path
from admetrics.experiment_feasibility import assess, money

PATTERNS={
    "money":r"\$\s*\d+(?:,\d{3})*(?:\.\d{1,2})?\b",
    "duration":r"\b\d+\s+(?:calendar\s+|business\s+)?(?:days?|weeks?|hours?)\b",
    "sample_size":r"\b\d+\s+(?:samples?|participants?|users?|impressions?|orders?|clicks?)\b",
    "date":r"\b\d{4}-\d{2}-\d{2}\b",
}
def extract(question):
    return sorted([{"kind":kind,"text":m.group(),"span":list(m.span())}
                   for kind,pattern in PATTERNS.items()
                   for m in re.finditer(pattern,question,re.I)],key=lambda x:x["span"])

def assess_request(request, decision, reviewed_plan=None):
    if request["case_id"]!=decision["case_id"]:
        raise ValueError("Case mismatch")
    question=request.get("question") or ""
    budget=money(request["budget_usd"])
    available=money(decision["unallocated_budget_usd"])
    allocated=sum((money(a["budget_usd"]) for a in decision["allocations"]),money(0))
    if budget is None or available is None or allocated+available!=budget:
        raise ValueError("Budget reconciliation failed")
    result={"case_id":request["case_id"],"candidate_terms":extract(question),
            "available_for_test_usd":float(available),"status":"review_required"}
    if reviewed_plan is None:
        return result
    if reviewed_plan.get("case_id")!=request["case_id"] or reviewed_plan.get("reviewed") is not True:
        raise ValueError("Explicit reviewed plan for this case required")
    plan=reviewed_plan["plan"]
    # Every supplied numerical or date input needs a source span.
    required=set()
    for k in ("fee_usd","start_date","result_deadline"):
        if plan.get(k) is not None: required.add(k)
    for i,arm in enumerate(plan["arms"]):
        for k in ("cost_usd","unit_cost_usd","sample_size","delivery_days","settlement_days","reporting_days"):
            if arm.get(k) is not None: required.add(f"arms.{i}.{k}")
    sources=reviewed_plan.get("sources",{})
    for key in required:
        span=sources.get(key)
        if not isinstance(span,list) or len(span)!=2 or any(type(x) is not int for x in span) or not 0<=span[0]<span[1]<=len(question) or not question[span[0]:span[1]].strip():
            raise ValueError("Missing valid source span: "+key)
    result.update(status="reviewed_plan_assessed",feasibility=assess(plan,available,request["as_of"]),
                  source_text={k:question[sources[k][0]:sources[k][1]] for k in sorted(required)})
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--decision",required=True,type=Path)
    p.add_argument("--reviewed-plan",type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    read=lambda path:json.loads(path.read_text(encoding="utf-8"))
    result=assess_request(read(a.evidence)["request"],read(a.decision),read(a.reviewed_plan) if a.reviewed_plan else None)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
