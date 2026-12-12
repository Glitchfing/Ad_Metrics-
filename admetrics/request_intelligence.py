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
