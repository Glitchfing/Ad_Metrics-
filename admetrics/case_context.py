"""Case-local contextual comparison and conservative tool routing."""
from itertools import combinations
from datetime import date
import re
from admetrics.context_audit import DIMENSIONS

def assess(evidence):
    req=evidence["request"]
    scopes={s["scope_id"]:s for s in evidence.get("scopes",[])}
    ads={a["ad_id"]:a for a in evidence.get("ads",[])}
    groups={}
    for d in evidence.get("deliveries",[]):
        key=(d["scope_id"],d["ad_id"])
        g=groups.setdefault(key,{"dates":set(),"delivery_ids":[]})
        g["delivery_ids"].append(d["delivery_id"])
        if d.get("delivery_date"): g["dates"].add(d["delivery_date"])
    dimensions=sorted(set(DIMENSIONS)|{"device_environment"})
    candidates=[]
    for (sid,aid),g in sorted(groups.items()):
        s=scopes.get(sid,{});a=ads.get(aid,{})
        context={k:s.get(k) for k in dimensions if s.get(k) not in (None,"")}
        dates=sorted(g["dates"])
        weekdays=[]
        for day in dates:
            try: weekdays.append(date.fromisoformat(day).weekday())
            except (ValueError,TypeError): pass
        candidates.append({"scope_id":sid,"ad_id":aid,"context":context,"dates":dates,
            "weekdays":sorted(set(weekdays)),"delivery_ids":sorted(g["delivery_ids"]),
            "media_present":bool(a.get("media_path"))})
    pairs=[]
    for a,b in combinations(candidates,2):
        common=set(a["context"]) & set(b["context"])
        differences=sorted(k for k in common if a["context"][k]!=b["context"][k])
        missing=sorted(set(dimensions)-common)
        shared=sorted(set(a["dates"]) & set(b["dates"]))
        pairs.append({"left":[a["scope_id"],a["ad_id"]],"right":[b["scope_id"],b["ad_id"]],
            "different_dimensions":differences,"unknown_dimensions":missing,"shared_dates":shared,
            "same_scope":a["scope_id"]==b["scope_id"],
            "matched_context_candidate":a["scope_id"]==b["scope_id"] and bool(shared) and not differences,
            "causal_effect_established":False})
    q=req.get("question") or ""
    visual=bool(re.search(r"\b(video|image|visual|opening|shot|frame|timestamp|creative|scene)\b",q,re.I))
    return {"candidates":candidates,"comparisons":pairs,
        "external_factors":{"weather":"not established","creator_popularity":"not established","holiday_demand":"not established"},
        "tool_route":{"visual_review_candidate":visual,"automatic_media_processing":False,"reason":"Request keyword hint only; semantic review required"},
        "limitations":["Context differences are potential confounders, not measured effects","Same scope and shared dates do not establish causal comparability","No external factors imputed; no allocation changes"]}
