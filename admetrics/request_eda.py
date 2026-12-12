"""Phase 2A: request-level exploratory analysis, without using sample answers."""
import argparse
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path
from statistics import median

def summarize(rows):
    fields = list(rows[0]) if rows else []
    result = {"rows":len(rows),"columns":fields,"profiles":{}}
    for field in fields:
        values = [str(r.get(field) or "").strip() for r in rows]
        valid = [v for v in values if v]
        counts = Counter(valid)
        p = {"missing":len(values)-len(valid),"distinct":len(counts)}
        if len(counts)<=30:
            p["counts"]=dict(counts)
        if re.search(r"budget|cost|spend|amount|limit",field,re.I):
            nums=[]
            for v in valid:
                try:
                    n=float(v)
                    if math.isfinite(n): nums.append(n)
                except ValueError: pass
            p["numeric_count"]=len(nums)
            if nums: p.update(minimum=min(nums),median=median(nums),maximum=max(nums),negative=sum(n<0 for n in nums))
        result["profiles"][field]=p
    return result

def run(dataset,output):
    dataset,output=Path(dataset).resolve(),Path(output).resolve()
    if output==dataset or dataset in output.parents:
        raise ValueError("Output must be outside dataset")
    reports={}
    for name in ("marketing_requests.csv","sample_marketing_requests.csv"):
        with (dataset/name).open(encoding="utf-8-sig",newline="") as f:
            reports[name]=summarize(list(csv.DictReader(f)))
    output.mkdir(parents=True,exist_ok=True)
    (output/"request_eda.json").write_text(json.dumps(reports,indent=2),encoding="utf-8")
    print(json.dumps({k:v["rows"] for k,v in reports.items()},indent=2))
    return reports

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True)
    p.add_argument("--output",default="artifacts/eda")
    a=p.parse_args()
    run(a.dataset,a.output)
