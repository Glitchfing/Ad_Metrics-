"""Independent feasibility checks against raw case evidence, not optimizer output."""
from decimal import Decimal, InvalidOperation
from collections import defaultdict
from admetrics.metrics import compute
from admetrics.evidence import visible

def money(x):
    d=Decimal(str(x))
    if not d.is_finite() or d<0: raise ValueError("Invalid amount")
    return d

def validate(evidence,plan):
    req=evidence["request"]; errors=[]
    scopes={s["scope_id"]:s for s in evidence["scopes"]}
    ads={a["ad_id"]:a for a in evidence["ads"]}
    metrics={(m["scope_id"],m["ad_id"]):m for m in compute(evidence)}
    totals=defaultdict(Decimal); seen=set(); total=Decimal(0)
    if plan.get("case_id")!=req["case_id"]: errors.append("case_mismatch")
    for a in plan["allocations_json"]:
        key=(a["scope"]["scope_id"],a["ad_variant_id"])
        try:
            amount=money(a["allocation_usd"])
            if amount<=0 or amount!=amount.quantize(Decimal(".01")): raise ValueError()
        except (ValueError,InvalidOperation,TypeError):
            errors.append("invalid_allocation_amount");continue
        total+=amount;totals[key[0]]+=amount
        if key in seen: errors.append("duplicate_placement")
        seen.add(key)
        s= scopes.get(key[0]); ad=ads.get(key[1]); m=metrics.get(key)
        if not s or not ad or not m:
            errors.append("unknown_placement");continue
        if s["eligible"]!=1 or ad["ad_source"]!="campaign" or ad["campaign_id"]!=req["campaign_id"]:
            errors.append("ineligible_placement")
        if m["secondary_pass"] is not True: errors.append("secondary_not_confirmed_pass")
        cpa=m["cost_per_outcome_usd"]
        if cpa is None or cpa<=0: errors.append("missing_positive_outcome_rate")
        for lim in evidence["limits"]:
            if (lim["scope_id"],lim["ad_id"])!=key: continue
            if not visible(lim,req["as_of"]) or not visible(lim,req["as_of"],"effective_on"): continue
            if lim.get("max_spend_usd") is not None and amount>money(lim["max_spend_usd"]):
                errors.append("ad_spend_cap_exceeded")
            if lim.get("remaining_capacity") is not None and cpa and amount>money(lim["remaining_capacity"])*money(cpa):
                errors.append("capacity_exceeded")
    for sid,amount in totals.items():
        s=scopes.get(sid)
        if not s or s.get("max_spend_usd") is None or amount>money(s["max_spend_usd"]):
            errors.append("scope_cap_exceeded_or_unknown")
    budget=money(req["budget_usd"])
    if total>budget: errors.append("budget_exceeded")
    try:
        if total+money(plan["unallocated_budget_usd"])!=budget: errors.append("budget_not_reconciled")
    except (ValueError,InvalidOperation,TypeError): errors.append("invalid_unallocated_budget")
    return {"case_id":req["case_id"],"passed":not errors,"errors":errors,
            "allocated_usd":str(total),"scope":"rollout_feasibility_only",
            "limitations":["Shared metric engine; not independent metric reconstruction","Capacity assumed to be outcome units","Does not certify optimality, natural-language constraints, creative claims or comparison accuracy"]}

if __name__=="__main__":
    import argparse,json
    from pathlib import Path
    from admetrics.evidence import load_case
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True)
    p.add_argument("--plan",required=True,type=Path)
    a=p.parse_args()
    plan=json.loads(a.plan.read_text(encoding="utf-8"))
    result=validate(load_case(a.dataset,plan["case_id"]),plan)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["passed"] else 1)
