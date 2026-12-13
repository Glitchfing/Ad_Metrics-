"""Checkpointed prototype CSV generation. Does not certify submission readiness."""
import argparse,csv,json
from pathlib import Path
from admetrics.semantic_pipeline import execute
from admetrics.vertical_slice import summarize
from admetrics.allocation_validator import validate
from admetrics.llm import Client
from admetrics.output_intelligence import enrich
from admetrics.output_validation import validate_row

FIELDS=["case_id","allocations_json","unallocated_budget_usd","decision_metrics_json","creative_recommendations_json","comparisons_json","evidence_refs_json","rationale"]

def serialize(packet):
    s=summarize(packet)
    d=packet["reasoning_view"]["decision"]
    check=validate(packet["raw_evidence"],s)
    if not check["passed"]: raise ValueError(str(check["errors"]))
    comparisons=[{k:v for k,v in c.items() if k in ("status","comparison_id","arms","varied","held_fixed","finding")} for c in s["comparisons_json"]]
    return enrich(packet,{**{k:s[k] for k in ("case_id","allocations_json","unallocated_budget_usd","decision_metrics_json","rationale")},"creative_recommendations_json":[],"comparisons_json":comparisons,"evidence_refs_json":[{"source_id":i,"detail":"Case evidence; claim-level attribution pending"} for i in d["evidence_refs"]]})

def atomic(path,obj):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,allow_nan=False,ensure_ascii=False),encoding="utf-8")
    tmp.replace(path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--limit",type=int,default=0)
    a=p.parse_args()
    dataset=a.dataset.resolve(); out=a.output.resolve()
    if out==dataset or dataset in out.parents: raise ValueError("Output must be outside dataset")
    out.mkdir(parents=True,exist_ok=True)
    with (dataset/"marketing_requests.csv").open(encoding="utf-8-sig",newline="") as f: ids=[r["case_id"] for r in csv.DictReader(f)]
    if len(ids)!=len(set(ids)): raise ValueError("Duplicate case IDs")
    if a.limit: ids=ids[:a.limit]
    client=None; rows=[]; errors={}
    for cid in ids:
        path=out/(cid+".json")
        try:
            if path.exists(): packet=json.loads(path.read_text(encoding="utf-8"))
            else:
                if client is None: client=Client()
                packet=execute(dataset,cid,client)
                atomic(path,packet)
            row=serialize(packet)
            validate_row(row,packet['raw_evidence']['request'])
            if row["case_id"]!=cid: raise ValueError("Checkpoint case mismatch")
            rows.append(row)
            print(cid,"ok",flush=True)
        except Exception as exc:
            errors[cid]=str(exc)
            print(cid,"error",flush=True)
    with (out/"prototype_output.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,lineterminator="\n");w.writeheader()
        for row in rows: w.writerow({k:json.dumps(v,ensure_ascii=False,separators=(",",":"),allow_nan=False) if k.endswith("_json") else v for k,v in row.items()})
    atomic(out/"batch_report.json",{"requested":len(ids),"written":len(rows),"errors":errors,"submission_ready":False,"model_calls_this_run":client.calls if client is not None else []})
    print(json.dumps({"requested":len(ids),"written":len(rows),"errors":errors,"submission_ready":False},indent=2))
if __name__=="__main__": main()
