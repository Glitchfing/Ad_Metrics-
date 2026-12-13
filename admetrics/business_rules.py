"""Narrow executable minimum-evidence rule; ambiguous wording is not enforced."""
import re
PATTERN=re.compile(r"(?:^|(?<=[.!?])\s+)Require at least ([1-9][0-9]*) confirmed outcomes before funding an unproven option\.",re.I)

def compile_rules(request):
    q=request.get("question") or ""
    matches=list(PATTERN.finditer(q))
    # The meaning of unproven is not defined by the sentence alone.
    return {"minimum_evidence_candidates":[{"minimum":int(m.group(1)),"source_text":m.group(0),"span":list(m.span()),"status":"scope_review_required"} for m in matches],
            "enforced_rules":[],"semantic_review_required":True}

def check_minimum(count, minimum):
    if type(minimum) is not int or minimum<1:
        raise ValueError("Minimum must be a positive integer")
    if count is None: return None
    if isinstance(count,bool) or not isinstance(count,(int,float)) or not 0<=count or count%1:
        raise ValueError("Invalid confirmed count")
    return count>=minimum
