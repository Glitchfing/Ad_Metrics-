"""Conservative extraction of explicitly shared experiment design statements."""
import re

def extract(rows):
    def common(field,pattern):
        matches=[]
        for row in rows:
            m=re.search(pattern,row.get(field) or "",re.I)
            if not m: return []
            matches.append(m.group(1).strip())
        return [matches[0]] if matches and len({x.casefold() for x in matches})==1 else []
    varied=common("changed_element",r"\b(?:the )?([^.!?]+? changed from [^.!?]+)[.!?]")
    fixed=common("held_fixed",r"\bboth arms shared ([^.!?]+)[.!?]")
    held=[]
    if fixed:
        held=[x.strip() for x in re.split(r",\s*(?:and\s+)?|\s+and\s+",fixed[0]) if x.strip()]
    return {"varied":varied,"held_fixed":held,
        "review_required":True,
        "provenance":[{"source_id":r["arm_id"],"changed_element":r.get("changed_element"),"held_fixed":r.get("held_fixed"),"assignment_method":r.get("assignment_method")} for r in rows],
        "limitations":["Only matching explicit statements extracted; no causal or randomization certification"]}
