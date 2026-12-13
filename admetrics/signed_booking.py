"""Conservative deterministic compiler for explicitly signed full-budget reservation terms."""
import re
from decimal import Decimal, ROUND_FLOOR
from datetime import date

PATTERN=re.compile(r"Signed account finance terms for this full \$([0-9]+(?:\.[0-9]+)?) booking\. Contribution is \$([0-9]+(?:\.[0-9]+)?) per qualifying order, after merchandise and fulfillment costs and before the per-order incentive\. Use these terms for this reservation only\.",re.I)

def assess(evidence,metrics):
    r=evidence["request"]; q=r["question"]
    if r["objective"]!="net_value" or "The reservations are full-budget alternatives. Use at most one and leave the budget unallocated if neither offers positive net value." not in q or "rounding down" not in q or "subtract the per-order incentive in this request" not in q:
        return {"status":"unsupported_rule","allocation_changed":False}
    if r.get("incentive_cost_usd") in (None,""): return {"status":"missing_incentive","allocation_changed":False}
    budget=Decimal(str(r["budget_usd"])); incentive=Decimal(str(r["incentive_cost_usd"])); cutoff=date.fromisoformat(r["as_of"])
    if not budget.is_finite() or not incentive.is_finite() or budget<=0 or incentive<0: raise ValueError("Invalid financial terms")
    rows=[]
    for m in metrics:
        if not m.get("eligible") or m.get("secondary_pass") is not True: continue
        terms=[]
        for l in evidence["limits"]:
            if (l["scope_id"],l["ad_id"])!=(m["scope_id"],m["ad_id"]): continue
            match=PATTERN.fullmatch(l.get("reason") or "")
            if match and date.fromisoformat(l["effective_on"])<=cutoff and date.fromisoformat(l["reported_on"])<=cutoff and Decimal(match[1])==budget:
                terms.append((l,Decimal(match[2])))
        if len(terms)!=1: return {"status":"missing_or_ambiguous_signed_terms","allocation_changed":False}
        l,value=terms[0]
        spend=Decimal(str(m["historical_spend_usd"])); count=Decimal(str(m["confirmed_outcomes"]))
        if spend<=0 or count<0 or count%1: return {"status":"invalid_history","allocation_changed":False}
        if min(Decimal(str(m["scope_cap_usd"])),Decimal(str(m["ad_cap_usd"])))<budget: continue
        projected=(budget*count/spend).to_integral_value(rounding=ROUND_FLOOR)
        net=projected*(value-incentive)-budget
        rows.append({"scope_id":m["scope_id"],"ad_id":m["ad_id"],"projected_outcomes":int(projected),"net_value_usd":str(net),"signed_contribution_usd":str(value),"source_id":l["limit_id"],"outcome_report_ids":m["outcome_report_ids"],"secondary_report_ids":m["secondary_report_ids"]})
    positive=[x for x in rows if Decimal(x["net_value_usd"])>0]
    winner=sorted(positive,key=lambda x:(-Decimal(x["net_value_usd"]),x["scope_id"],x["ad_id"]))[0] if positive else None
    return {"status":"calculated_signed_booking","allocation_changed":False,"options":rows,"recommended_option":winner,"recommended_budget_usd":str(budget if winner else Decimal(0)),"unallocated_budget_usd":str(Decimal(0) if winner else budget)}

def assess_unit_terms(evidence,metrics):
    r=evidence["request"]; q=r["question"]
    if r["objective"]!="net_value": return {"status":"unsupported_rule","allocation_changed":False}
    match=re.search(r"Signed contribution terms published and effective on (\d{4}-\d{2}-\d{2}) are (.+?)\. These amounts already reflect returns and offer credits\.",q,re.I)
    if not match or date.fromisoformat(match[1])>date.fromisoformat(r["as_of"]): return {"status":"unsupported_rule","allocation_changed":False}
    if not re.search(r"one more \$[\d.]+ block",q,re.I): return {"status":"unsupported_rule","allocation_changed":False}
    pairs=re.findall(r"\$([\d]+(?:\.[\d]+)?)\s+(?:per qualifying unit\s+)?for\s+(ad_\d+)",match[2])
    terms={ad:Decimal(v) for v,ad in pairs}
    if len(terms)!=len(pairs) or not terms: return {"status":"ambiguous_terms","allocation_changed":False}
    budget=Decimal(str(r["budget_usd"]))
    rows=[]
    for m in metrics:
        if not m.get("eligible") or m.get("secondary_pass") is not True: continue
        if m["ad_id"] not in terms: return {"status":"missing_signed_terms","allocation_changed":False}
        if min(Decimal(str(m["scope_cap_usd"])),Decimal(str(m["ad_cap_usd"])))<budget: continue
        spend=Decimal(str(m["historical_spend_usd"])); count=Decimal(str(m["confirmed_outcomes"]))
        if spend<=0 or count<=0: continue
        projected=budget*count/spend
        value=terms[m["ad_id"]]
        rows.append({"scope_id":m["scope_id"],"ad_id":m["ad_id"],"projected_outcomes":float(projected),"net_value_usd":str(projected*value-budget),"signed_contribution_usd":str(value),"source_id":r["case_id"],"source_quote":match[0],"outcome_report_ids":m["outcome_report_ids"],"secondary_report_ids":m["secondary_report_ids"]})
    positive=[x for x in rows if Decimal(x["net_value_usd"])>0]
    winner=sorted(positive,key=lambda x:(-Decimal(x["net_value_usd"]),x["scope_id"],x["ad_id"]))[0] if positive else None
    return {"status":"calculated_signed_booking","allocation_changed":False,"options":rows,"recommended_option":winner,"recommended_budget_usd":str(budget if winner else Decimal(0)),"unallocated_budget_usd":str(Decimal(0) if winner else budget),"projection_method":"continuous historical rate; no explicit whole-unit rounding requirement"}
