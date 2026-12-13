"""Case-local diagnostic analytics, never substitutes for qualifying outcomes."""
from admetrics.context_audit import profile, DIMENSIONS
from admetrics.evidence import ratio

def assess(evidence, metrics):
    scopes={s["scope_id"]:s for s in evidence.get("scopes",[])}
    ads={a["ad_id"]:a for a in evidence.get("ads",[])}
    delivery=evidence.get("deliveries",[])
    groups={(m["scope_id"],m["ad_id"]):m for m in metrics}
    funnel=[]
    for key,m in groups.items():
        ds=[d for d in delivery if (d["scope_id"],d["ad_id"])==key]
        if not ds: continue
        impressions=sum(d["impressions"] for d in ds)
        clicks=sum(d["clicks"] for d in ds)
        funnel.append({"scope_id":key[0],"ad_id":key[1],"impressions":impressions,"clicks":clicks,
                       "ctr_pct":ratio(clicks,impressions,100),"confirmed_outcomes":m.get("confirmed_outcomes"),
                       "outcomes_per_click":ratio(m.get("confirmed_outcomes"),clicks),
                       "nested_funnel_verified":False,"delivery_ids":[d["delivery_id"] for d in ds],
                       "outcome_report_ids":m.get("outcome_report_ids",[])})
    peers=[]
    for (sid,aid),m in groups.items():
        if ads.get(aid,{}).get("ad_source")=="campaign": continue
        for (cs,ca),cm in groups.items():
            if ads.get(ca,{}).get("ad_source")!="campaign": continue
            a,b=scopes.get(sid,{}),scopes.get(cs,{})
            differences=[k for k in DIMENSIONS if a.get(k) not in (None,"") and b.get(k) not in (None,"") and a[k]!=b[k]]
            unknown=[k for k in DIMENSIONS if a.get(k) in (None,"") or b.get(k) in (None,"")]
            peers.append({"peer":[sid,aid],"client":[cs,ca],"different_dimensions":differences,"unknown_dimensions":unknown,
                          "measurement_and_offer_equivalence_verified":False,"funding_comparison_authorized":False})
    contextual=profile(delivery,list(scopes.values()),list(ads.values()))
    return {"funnel":funnel,"peer_comparisons":peers,"matched_ctr_comparisons":contextual["matched_pairs"],
            "limitations":["Outcomes per click is descriptive, not a verified nested conversion probability",
            "Peer comparability requires measurement, attribution, offer and window review",
            "Matched CTR is descriptive, not causal"],"allocation_changed":False}
