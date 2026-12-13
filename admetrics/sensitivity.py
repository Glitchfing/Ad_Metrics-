"""Fixed-cohort counterfactuals; scenarios never replace observed evidence."""
from fractions import Fraction
from admetrics.financial_intelligence import number

def integer(v):
    n=number(v)
    if n%1: raise ValueError("Expected integer count")
    return int(n)

def guardrail(numerator, denominator, operator, limit):
    if numerator is None or denominator is None: return None
    n,d=integer(numerator),integer(denominator)
    if n>d: raise ValueError("Numerator exceeds cohort")
    if not d: return None
    threshold=Fraction(number(limit))*d/100
    if not 0<=threshold<=d: raise ValueError("Invalid percentage")
    if operator=="<=":
        boundary=threshold.numerator//threshold.denominator
        passes=n<=boundary
        headroom=boundary-n if passes else None
        repair=max(0,n-boundary)
        direction="additional_adverse_events"
    elif operator==">=":
        boundary=-(-threshold.numerator//threshold.denominator)
        passes=n>=boundary
        headroom=n-boundary if passes else None
        repair=max(0,boundary-n)
        direction="lost_successes"
    else: raise ValueError("Unsupported operator")
    return {"passes":passes,"boundary_count":boundary,"tolerable_changes":headroom,"changes_to_pass":repair,"direction":direction,"fixed_denominator":d}

def assess(evidence, metrics):
    req=evidence["request"]
    reports=evidence.get("reports",{}).get("secondary_reports",[])
    rows=[]
    for m in metrics:
        ids=m.get("secondary_report_ids",[])
        selected=[r for r in reports if r.get("report_id") in ids]
        guard=None
        if ids and len(set(ids))==len(ids)==len(selected) and m.get("secondary_status")=="confirmed":
            if all(r.get("numerator") is not None and r.get("denominator") is not None for r in selected):
                guard=guardrail(sum(integer(r["numerator"]) for r in selected),sum(integer(r["denominator"]) for r in selected),req["secondary_operator"],req["secondary_limit_pct"])
        count=m.get("confirmed_outcomes"); spend=m.get("historical_spend_usd")
        reversal=None
        if count is not None and spend is not None and integer(count)>0:
            q=integer(count)-1
            reversal={"remaining_outcomes":q,"cost_per_outcome_usd":float(number(spend)/q) if q else None}
        rows.append({"scope_id":m["scope_id"],"ad_id":m["ad_id"],"guardrail_scenario":guard,"one_outcome_reversal":reversal,"secondary_report_ids":ids,"outcome_report_ids":m.get("outcome_report_ids",[])})
    return {"rows":rows,"scenario_only":True,"allocation_changed":False,"assumptions":["Fixed secondary cohort and denominator","Reversal holds historical spend fixed","No probability or future settlement inferred"]}
