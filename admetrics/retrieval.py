"""Lightweight lexical retrieval for optional text; mandatory evidence is untouched."""
import math
import re
from collections import Counter

def tokens(text):
    return re.findall(r"[a-z0-9]+",str(text).lower())

def rank(query, documents, limit=5):
    if limit<0: raise ValueError("Negative limit")
    ids=[d["source_id"] for d in documents]
    if len(ids)!=len(set(ids)): raise ValueError("Duplicate source IDs")
    counts=[Counter(tokens(d["text"])) for d in documents]
    q=Counter(tokens(query))
    df=Counter(t for c in counts for t in c)
    def vector(c):
        return {t:n*(1+math.log((1+len(counts))/(1+df[t]))) for t,n in c.items()}
    v=vector(q)
    norm=lambda x: math.sqrt(sum(n*n for n in x.values()))
    result=[]
    for d,c in zip(documents,counts):
        w=vector(c); denom=norm(v)*norm(w)
        score=sum(n*w.get(t,0) for t,n in v.items())/denom if denom else 0
        if score>0: result.append({**d,"score":score})
    return sorted(result,key=lambda d:(-d["score"],d["source_id"]))[:limit]

def packet(evidence, brief, optional_limit=5):
    if brief["campaign_id"]!=evidence["request"]["campaign_id"]:
        raise ValueError("Campaign mismatch")
    docs=[{"source_id":a["ad_id"],"text":str(a.get("ad_copy") or "")+" "+str(a.get("cta") or "")} for a in evidence["ads"]]
    # Ranking is a navigation aid, not an eligibility filter.
    return {"mandatory_evidence":evidence,"campaign_brief":brief,
            "ranked_creative_hints":rank(evidence["request"]["question"],docs,optional_limit),
            "limitations":["Lexical similarity is not evidence of effectiveness","Mandatory records are retained; token reduction not yet measured"]}
