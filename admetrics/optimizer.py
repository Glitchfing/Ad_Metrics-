"""Initial linear cost-per-outcome rollout optimizer; not final submission format."""
import argparse
import json
from decimal import Decimal, ROUND_DOWN
from pathlib import Path
from admetrics.metrics import compute
from admetrics.constraints import candidates

def cents(value):
    return int((Decimal(str(value))*100).to_integral_value(rounding=ROUND_DOWN))

def optimize(evidence):
    req=evidence["request"]
    objective=req["objective"]
    if objective not in ("cost_per_outcome","max_confirmed_outcomes","net_value"):
        raise NotImplementedError("Unsupported objective: "+objective)
    value=None
    unresolved=objective=="net_value" and req.get("outcome_value_usd") in (None,"")
    if objective=="net_value" and not unresolved:
        value=float(req["outcome_value_usd"])-float(req.get("incentive_cost_usd") or 0)
    budget=cents(req["budget_usd"])
    if budget<0: raise ValueError("Negative budget")
    remaining=budget
    rows=candidates(evidence,compute(evidence))
    scope_left={r["scope_id"]:cents(r["scope_cap_usd"]) for r in rows}
    allocations=[]
    for r in sorted((r for r in rows if r["eligible"] and not unresolved),key=lambda r:(r["cost_per_outcome_usd"],r["scope_id"],r["ad_id"])):
        if value is not None and value/r["cost_per_outcome_usd"]<=1: continue
        amount=min(remaining,scope_left[r["scope_id"]],cents(r["ad_cap_usd"]))
        if amount<=0: continue
        remaining-=amount
        scope_left[r["scope_id"]]-=amount
        allocations.append({"scope_id":r["scope_id"],"ad_id":r["ad_id"],"budget_usd":amount/100,"projected_outcomes":amount/100/r["cost_per_outcome_usd"]})
    return {"case_id":req["case_id"],"allocations":allocations,"unallocated_budget_usd":remaining/100,"candidate_decisions":rows,"objective":objective,"decision_status":"financial_terms_required" if unresolved else "baseline","projected_net_value_usd":sum(a["projected_outcomes"]*value-a["budget_usd"] for a in allocations) if value is not None else None,"limitations":["Greedy maximum feasible rollout, then preference for lower historical CPA; linear rate assumption","Capacity interpreted provisionally as outcome units","No experiment fees, reservation logic, or natural-language constraints"]}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    result=optimize(json.loads(a.evidence.read_text(encoding="utf-8")))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
