"""Bind reviewed single-block quotes to computed case evidence, never supplied performance."""
import re
from admetrics.discrete_booking import choose
from admetrics.financial_intelligence import number

def quote_candidates(question):
    return [{"text":m.group(),"span":list(m.span())} for m in re.finditer(r"\$\s*\d+(?:,\d{3})*(?:\.\d{1,2})?\b",question)]

def assess(request, metrics, reviewed=None):
    q=request.get("question") or ""
    result={"candidate_amounts":quote_candidates(q),"status":"review_required","allocation_changed":False}
    if reviewed is None: return result
    if reviewed.get("case_id")!=request["case_id"] or reviewed.get("reviewed") is not True or reviewed.get("mode")!="at_most_one_block":
        raise ValueError("Reviewed single-block plan required")
    index={(m["scope_id"],m["ad_id"]):m for m in metrics}
    if len(index)!=len(metrics): raise ValueError("Duplicate candidate metrics")
    options=[]
    for o in reviewed["options"]:
        key=(o["scope_id"],o["ad_id"])
        if key not in index: raise ValueError("Unknown candidate")
        span=o["price_span"]
        if span not in [c["span"] for c in result["candidate_amounts"]]: raise ValueError("Price span must match a monetary token")
        price=number(q[span[0]:span[1]].replace("$","").replace(",","").strip())
        m=index[key]
        if m.get("confirmed_outcomes") is None or m.get("historical_spend_usd") is None:
            raise ValueError("Historical performance unavailable")
        # Existing candidate cap includes scope, ad and provisionally interpreted capacity.
        caps=[m.get("scope_cap_usd"),m.get("ad_cap_usd")]
        cap=min(map(number,caps)) if all(c is not None for c in caps) else None
        unit=None
        if request["objective"]=="net_value":
            v=request.get("outcome_value_usd"); i=request.get("incentive_cost_usd")
            if v not in (None,"") and i not in (None,""):
                unit=max(number(0),number(v)-number(i))
            # Ad-specific signed terms are not yet supported by this adapter.
            if reviewed.get("ad_specific_terms") is not False: unit=None
        options.append({"option_id":o["option_id"],"cost_usd":str(price),"reviewed":True,
                        "source_id":"request.question:"+str(span),"eligible":m.get("eligible"),
                        "secondary_pass":m.get("secondary_pass"),"historical_spend_usd":m["historical_spend_usd"],
                        "confirmed_outcomes":m["confirmed_outcomes"],"scope_cap_usd":str(cap) if cap is not None else None,
                        "unit_net_contribution_usd":str(unit) if unit is not None else None})
    result.update(status="reviewed_options_assessed",decision=choose(request["budget_usd"],options,request["objective"]))
    return result
