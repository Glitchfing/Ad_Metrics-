"""Conservative lexical extraction; hints are not executable constraints."""
import re
import argparse
import json
from pathlib import Path

PATTERNS = {
    "experiment_reservation": r"\b(?:reserve|set aside|earmark)\s+\$\s*(\d+(?:\.\d{1,2})?)\s+(?:for|toward)\s+(?:an?\s+)?(?:a/b\s+)?(?:test|experiment)\b",
    "outcome_value": r"\b(?:each\s+)?(?:conversion|outcome|order)\s+is\s+worth\s+\$\s*(\d+(?:\.\d{1,2})?)",
    "incentive_cost": r"\bincentive\s+cost\s+(?:of\s+)?\$\s*(\d+(?:\.\d{1,2})?)",
    "experiment_fee": r"\b(?:test|experiment)\s+fee\s+(?:of\s+)?\$\s*(\d+(?:\.\d{1,2})?)",
}
HINTS = {
    "comparison": r"\b(?:compar\w+|a/b|control|treatment)\b",
    "creative_test": r"\b(?:opening[- ]shot|creative test|timestamp|first frame)\b",
    "pending_evidence": r"\b(?:pending|settle\w*|cutoff)\b",
    "reservation": r"\b(?:reserve|reservation|earmark|set aside)\b",
    "eligibility": r"\b(?:eligible|eligibility|only|exclude)\b",
    "financial_terms": r"\b(?:net value|incentive|margin|fee|worth)\b",
}

# Routing hints only: preserve exact spans and never infer missing terms.
ADDITIONAL_HINTS = {
    "fixed_booking": r"\b(?:complete block|full-budget alternatives?|no partial blocks?|signed block quotes?|fixed[- ]price|at most one)\b",
    "minimum_evidence": r"\b(?:at least|minimum of)\s+\d+\s+confirmed outcomes?\b",
    "signed_terms": r"\b(?:signed|published and effective|contribution per|offer credits?)\b",
    "operational_capacity": r"\b(?:inventory|capacity|stock|fulfillment limits?|booking caps?)\b",
    "measurement_semantics": r"\b(?:attributed|qualifying|retained|deducted|return window|reviewed cohort|partial window)\b",
    "creative_approval": r"\b(?:placement approval|approved creative|shipped creative|placement review)\b",
    "peer_benchmark": r"\b(?:peer|competitor|benchmark|reference extract)\b",
    "sensitivity": r"\b(?:stress[- ]test|reversed|one additional|one more return|break[- ]even|largest number|maximum tolerable)\b",
    "marginal_budget": r"\b(?:another dollar|additional dollar|remaining capacity|still have room|unused dollars)\b",
    "projection": r"\b(?:project\w*|forecast\w*|round\w* down|whole outcomes?)\b",
    "test_feasibility": r"\b(?:both arms|test fee|test cost|test price|report by|placement quote)\b",
    "context": r"\b(?:language|audience|placement|device|weekend|holiday|season\w*|festive|region|weather|creator)\b",
    "funnel": r"\b(?:funnel|drop[- ]?off|impressions|clicks|installs|starts)\b",
    "guardrail": r"\b(?:ceiling|floor|limit|threshold|rejection rate|cancellation rate)\b",
}
HINTS.update(ADDITIONAL_HINTS)

def interpret(request):
    question=request.get("question") or ""
    extracted=[]
    for kind,pattern in PATTERNS.items():
        for m in re.finditer(pattern,question,re.I):
            extracted.append({"kind":kind,"amount_usd":m.group(1),"source_text":m.group(0),"span":list(m.span()),"status":"unverified_hint"})
    hints={}
    for kind,pattern in HINTS.items():
        matches=[{"text":m.group(0),"span":list(m.span())} for m in re.finditer(pattern,question,re.I)]
        if matches: hints[kind]=matches
    structured={k:request.get(k) for k in ("objective","success_event","budget_usd","as_of","decision_deadline","secondary_metric","secondary_operator","secondary_limit_pct","outcome_value_usd","incentive_cost_usd")}
    return {"case_id":request.get("case_id"),"question":question,"structured_requirements":structured,"extracted_amounts":extracted,"intent_hints":hints,"requires_semantic_review":True,"limitations":["Lexical matches do not establish intent, negation, scope, or completeness","No extracted hint is automatically enforced"]}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    r=interpret(json.loads(a.evidence.read_text(encoding="utf-8"))["request"])
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2),encoding="utf-8")
    print(json.dumps(r,indent=2))
