"""Exact selection of at most one indivisible, reviewed booking alternative."""
from decimal import Decimal, ROUND_FLOOR
from admetrics.financial_intelligence import number

def choose(budget, options, objective):
    budget=number(budget)
    if objective not in ("net_value","max_confirmed_outcomes","cost_per_outcome"):
        raise ValueError("Unsupported objective")
    seen=set(); rows=[]
    for o in options:
        key=o["option_id"]
        if key in seen: raise ValueError("Duplicate option")
        seen.add(key)
        reasons=[]
        if o.get("reviewed") is not True or not o.get("source_id"): reasons.append("unverified_quote")
        if o.get("eligible") is not True: reasons.append("eligibility_unknown_or_failed")
        if o.get("secondary_pass") is not True: reasons.append("guardrail_unknown_or_failed")
        cost=number(o["cost_usd"])
        if not cost or cost>budget: reasons.append("invalid_or_unaffordable_cost")
        if cost%Decimal(".01"): reasons.append("fractional_cent")
        spend=number(o["historical_spend_usd"]); count=number(o["confirmed_outcomes"])
        if count%1: raise ValueError("Nonintegral confirmed count")
        if not spend or not count: reasons.append("no_positive_confirmed_rate")
        projected=(cost*count/spend).to_integral_value(rounding=ROUND_FLOOR) if spend else Decimal(0)
        if o.get("remaining_capacity") is not None and projected>number(o["remaining_capacity"]): reasons.append("capacity_exceeded")
        if o.get("scope_cap_usd") is None or cost>number(o["scope_cap_usd"]): reasons.append("scope_cap_unknown_or_exceeded")
        if not projected: reasons.append("zero_projected_outcomes")
        net=None
        if objective=="net_value":
            if o.get("unit_net_contribution_usd") is None: reasons.append("missing_financial_terms")
            else: net=projected*number(o["unit_net_contribution_usd"])-cost
        score=net if objective=="net_value" else projected if objective=="max_confirmed_outcomes" else -cost/projected if projected else None
        if objective=="net_value" and net is not None and net<=0: reasons.append("nonpositive_net")
        rows.append({"option_id":key,"cost_usd":str(cost),"projected_outcomes":int(projected),"projected_net_usd":str(net) if net is not None else None,"score":str(score) if score is not None else None,"reasons":reasons})
    feasible=[r for r in rows if not r["reasons"]]
    best=min(feasible,key=lambda r:(-Decimal(r["score"]),Decimal(r["cost_usd"]),r["option_id"])) if feasible else None
    return {"selected":best,"unallocated_budget_usd":str(budget-(Decimal(best["cost_usd"]) if best else 0)),"alternatives":rows,"projection_assumption":"constant historical outcome rate, rounded down","scope":"at_most_one_reviewed_block"}
