"""Deterministic financial calculations; no inferred signed terms."""
from decimal import Decimal, InvalidOperation
from datetime import date

def number(value):
    try: d=Decimal(str(value))
    except (InvalidOperation,ValueError): raise ValueError("Invalid number")
    if not d.is_finite() or d<0: raise ValueError("Expected finite nonnegative number")
    return d

def select_term(terms, ad_id, event, cutoff):
    cutoff=date.fromisoformat(cutoff)
    eligible=[]
    for t in terms:
        if t.get("ad_id")!=ad_id or t.get("event")!=event: continue
        if not t.get("source_id"): continue
        published=date.fromisoformat(t["published_on"])
        effective=date.fromisoformat(t["effective_on"])
        if published<=cutoff and effective<=cutoff: eligible.append(t)
    if not eligible: return None
    latest=max(date.fromisoformat(t["effective_on"]) for t in eligible)
    rows=[t for t in eligible if date.fromisoformat(t["effective_on"])==latest]
    return rows[0] if len(rows)==1 else None

def calculate(count, spend, value, incentive, includes_incentive=False):
    if any(v in (None,"") for v in (count,spend,value)): return None
    if not includes_incentive and incentive in (None,""): return None
    q,s,v=map(number,(count,spend,value))
    if q%1: raise ValueError("Count must be integral")
    i=Decimal(0) if includes_incentive else number(incentive)
    unit=v-i
    net=q*unit-s
    return {"net_contribution_usd":str(net),"net_per_spend_dollar":str(net/s) if s else None,
            "one_outcome_reversal_delta_usd":str(-unit) if q else None,
            "break_even_unit_contribution_usd":str(s/q+i) if q else None}

def assess(request, metrics):
    rows=[]
    for m in metrics:
        value=request.get("outcome_value_usd")
        incentive=request.get("incentive_cost_usd")
        # Missing incentive is not silently interpreted as zero here.
        result=calculate(m.get("confirmed_outcomes"),m.get("historical_spend_usd"),value,incentive)
        rows.append({"ad_id":m["ad_id"],"scope_id":m["scope_id"],"financial_metrics":result,
                     "source_fields":["outcome_value_usd","incentive_cost_usd"],"outcome_report_ids":m.get("outcome_report_ids",[]),
                     "status":"calculated_from_request_fields" if result is not None else "terms_or_measurement_unavailable"})
    return {"rows":rows,"signed_terms_review_required":True,"allocation_changed":False}
