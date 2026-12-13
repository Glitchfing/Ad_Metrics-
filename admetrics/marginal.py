"""Marginal rollout headroom under the existing continuous baseline assumptions."""
from admetrics.optimizer import cents
from admetrics.financial_intelligence import number

def assess(request, decision):
    rows=decision["candidate_decisions"]
    used={}; scopes={}
    for a in decision["allocations"]:
        key=(a["scope_id"],a["ad_id"]); amount=cents(number(a["budget_usd"]))
        used[key]=used.get(key,0)+amount
        scopes[key[0]]=scopes.get(key[0],0)+amount
    out=[]
    for r in rows:
        key=(r["scope_id"],r["ad_id"])
        head=max(0,min(cents(r["scope_cap_usd"])-scopes.get(key[0],0),cents(r["ad_cap_usd"])-used.get(key,0))) if r["eligible"] else 0
        cpa=r.get("cost_per_outcome_usd")
        rate=1/cpa if cpa and cpa>0 else None
        net=None
        if request.get("objective")=="net_value":
            v=request.get("outcome_value_usd"); i=request.get("incentive_cost_usd")
            if v not in (None,"") and i not in (None,"") and rate is not None:
                net=float(number(v)-number(i))*rate-1
            if net is None or net<=0: head=0
        out.append({"scope_id":key[0],"ad_id":key[1],"remaining_headroom_usd":head/100,"projected_outcomes_per_dollar":rate,"projected_net_per_dollar":net})
    feasible=[r for r in out if r["remaining_headroom_usd"]>0 and r["projected_outcomes_per_dollar"] is not None]
    best=sorted(feasible,key=lambda r:(-(r["projected_net_per_dollar"] if request.get("objective")=="net_value" else r["projected_outcomes_per_dollar"]),r["scope_id"],r["ad_id"]))[0] if feasible else None
    return {"rows":out,"next_increment_candidate":best,"scenario_only":True,"allocation_changed":False,"limitations":["Continuous baseline only; shared scope headroom cannot be added across ads","Does not authorize additional budget or override reviewed booking constraints","Constant historical rate assumption"]}
