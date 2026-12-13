"""Conservative eligibility and capacity checks for cost-per-outcome rollout."""
from admetrics.evidence import visible
from admetrics.business_rules import compile_rules, check_minimum

def candidates(evidence, metrics):
    req=evidence["request"]
    scopes={s["scope_id"]:s for s in evidence["scopes"]}
    ads={a["ad_id"]:a for a in evidence["ads"]}
    rules=compile_rules(req)["minimum_evidence_candidates"]
    minimum=max((x["minimum"] for x in rules),default=None)
    result=[]
    for m in metrics:
        s=scopes[m["scope_id"]]; a=ads[m["ad_id"]]
        reasons=[]
        if s["eligible"]!=1: reasons.append("scope_ineligible")
        if a["ad_source"]!="campaign": reasons.append("not_campaign_ad")
        if m["secondary_pass"] is not True: reasons.append("secondary_pending_or_failed")
        cpa=m["cost_per_outcome_usd"]
        if cpa is None or cpa<=0: reasons.append("no_positive_confirmed_rate")
        scope_cap=s.get("max_spend_usd")
        if scope_cap is None:
            reasons.append("missing_scope_cap")
        scope_cap=float(scope_cap) if scope_cap is not None else 0.0
        cap=scope_cap
        for limit in evidence["limits"]:
            if (limit["scope_id"],limit["ad_id"])!=(s["scope_id"],a["ad_id"]): continue
            if not visible(limit,req["as_of"]) or not visible(limit,req["as_of"],"effective_on"): continue
            if limit.get("max_spend_usd") is not None: cap=min(cap,float(limit["max_spend_usd"]))
            if limit.get("remaining_capacity") is not None and cpa is not None:
                cap=min(cap,float(limit["remaining_capacity"])*cpa)
        if minimum is not None and check_minimum(m["confirmed_outcomes"],minimum) is not True:
            reasons.append("minimum_confirmed_evidence_not_met")
        if cap<=0: reasons.append("no_capacity")
        result.append({**m,"scope_cap_usd":max(0,scope_cap),"ad_cap_usd":max(0,cap),"eligible":not reasons,"reasons":reasons})
    return result
