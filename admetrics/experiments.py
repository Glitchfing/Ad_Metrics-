"""Descriptive experiment comparisons; no causal or significance claims."""
from collections import defaultdict
from admetrics.metrics import confirmed
from admetrics.evidence import ratio

def analyze(evidence):
    req=evidence["request"]
    deliveries={d["delivery_id"]:d for d in evidence["deliveries"]}
    groups=defaultdict(list)
    for arm in evidence["reports"]["ab_tests"]:
        d=deliveries.get(arm["delivery_id"])
        if not d: continue
        reports=[r for r in evidence["reports"]["outcome_reports"] if r["delivery_id"]==d["delivery_id"] and r["event"]==req["success_event"] and r["reported_on"]<=req["as_of"]]
        latest=[r for r in reports if r["reported_on"]==max(x["reported_on"] for x in reports)] if reports else []
        count=latest[0]["count"] if len(latest)==1 and confirmed(latest[0],req["as_of"],["count"]) else None
        groups[arm["comparison_id"]].append({**arm,"scope_id":d["scope_id"],"ad_id":d["ad_id"],"spend_usd":d["spend_usd"],"confirmed_outcomes":count,"cpa_usd":ratio(d["spend_usd"],count)})
    result=[]
    for cid,arms in sorted(groups.items()):
        arms.sort(key=lambda a:a["arm_id"])
        comparable=len(arms)==2 and len({a["scope_id"] for a in arms})==1 and all(a["cpa_usd"] is not None for a in arms)
        delta=None
        if comparable:
            delta=ratio(arms[1]["cpa_usd"]-arms[0]["cpa_usd"],arms[0]["cpa_usd"],100)
        result.append({"comparison_id":cid,"arms":arms,"descriptive_cpa_change_pct":delta,"causal_validity":"requires methodology review","statistical_significance":"not assessed"})
    return result
