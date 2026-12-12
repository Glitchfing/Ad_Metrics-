"""Context coverage audit and descriptive matched CTR comparisons."""
import argparse
import json
from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
from pathlib import Path
from admetrics.ml_readiness import read

DIMENSIONS=("country","region","language","age_band","platform","placement","device","device_environment","audience","audience_segment")

def profile(deliveries, scopes, ads):
    def index(rows,key):
        result={}
        for r in rows:
            if r[key] in result: raise ValueError("Duplicate "+key)
            result[r[key]]=r
        return result
    scope=index(scopes,"scope_id")
    ad=index(ads,"ad_id")
    index(deliveries,"delivery_id")
    fields=sorted(set().union(*(r.keys() for r in scopes))) if scopes else []
    dimensions=[k for k in DIMENSIONS if k in fields]
    counts=Counter()
    dates=Counter()
    campaigns=defaultdict(set)
    coverage=Counter()
    groups=defaultdict(lambda: defaultdict(lambda:[0,0]))
    for d in deliveries:
        s=scope.get(d["scope_id"]); a=ad.get(d["ad_id"])
        if s is None or a is None:
            counts["missing_join"]+=1; continue
        try:
            day=date.fromisoformat(d["delivery_date"])
            n=d["impressions"]; k=d["clicks"]
            if not isinstance(n,int) or not isinstance(k,int) or not 0<=k<=n or n==0:
                raise ValueError("Invalid binomial counts")
        except (ValueError,TypeError,KeyError):
            counts["invalid_date_or_counts"]+=1; continue
        counts["valid"]+=1
        dates[day.isoformat()]+=1
        campaigns[a["campaign_id"]].add(day.isoformat())
        for field in dimensions:
            if s.get(field) not in (None,""): coverage[field]+=1
        # Exact same case and scope, same day; never pool across campaigns.
        if not s.get("case_id") or not a.get("campaign_id"):
            counts["missing_context"]+=1;continue
        key=(s["case_id"],a["campaign_id"],d["scope_id"],day.isoformat())
        g=groups[key][d["ad_id"]];g[0]+=k;g[1]+=n
    pairs=[]
    for key, variants in sorted(groups.items()):
        for left,right in combinations(sorted(variants),2):
            k1,n1=variants[left];k2,n2=variants[right]
            pairs.append({"case_id":key[0],"campaign_id":key[1],"scope_id":key[2],"date":key[3],
                          "ads":[left,right],"clicks":[k1,k2],"impressions":[n1,n2],
                          "ctr_pct":[100*k1/n1,100*k2/n2],
                          "difference_pp":100*(k2/n2-k1/n1),"causal_effect_established":False})
    return {"delivery_rows":len(deliveries),"counts":dict(counts),"scope_fields":fields,
            "recognized_dimensions":dimensions,"dimension_nonmissing":dict(coverage),
            "delivery_dates":dict(sorted(dates.items())),
            "campaign_distinct_dates":{k:len(v) for k,v in sorted(campaigns.items())},
            "matched_pair_count":len(pairs),"matched_pairs":pairs,
            "limitations":["Retrospective audit, not runtime evidence; no as_of cutoff applied",
            "Same scope and date does not establish randomization or independent impressions",
            "No external demand, creator popularity or holiday effect inferred",
            "CTR is diagnostic, not a substitute for the qualifying business outcome",
            "No model trained and no allocation changed"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    dataset=a.dataset.resolve(); output=a.output.resolve()
    if output==dataset or dataset in output.parents: raise ValueError("Output must be outside dataset")
    result=profile(read(dataset,"delivery_report"),read(dataset,"case_scopes"),read(dataset,"ads"))
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("matched_pairs","delivery_dates")},indent=2))
if __name__=="__main__": main()
