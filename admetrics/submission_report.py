"""Generate transparent execution reports; structural checks are not accuracy verdicts."""
import argparse,csv,json
from pathlib import Path
from admetrics.output_validation import validate_row

def main():
    p=argparse.ArgumentParser();p.add_argument("--dataset",required=True,type=Path);p.add_argument("--batch",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    with (a.dataset/"marketing_requests.csv").open(encoding="utf-8-sig",newline="") as f: requests={r["case_id"]:r for r in csv.DictReader(f)}
    with (a.batch/"prototype_output.csv").open(encoding="utf-8",newline="") as f: rows={r["case_id"]:r for r in csv.DictReader(f)}
    lines=["# Case evaluation","","Structural checks only; scored ground truth is unavailable. Semantic correctness is not certified.","","| Case | Verdict | Reason |","|---|---|---|"]
    calls=[]; missing=0
    for cid,req in requests.items():
        try:
            row=rows[cid]
            for k in row:
                if k.endswith("_json"): row[k]=json.loads(row[k])
            validate_row(row,req)
            packet=json.loads((a.batch/(cid+".json")).read_text(encoding="utf-8"))
            trace=packet.get("model_trace",[])
            if not trace: missing+=1
            calls.extend(trace)
            status=packet["reasoning_view"]["decision"].get("decision_status","unknown")
            lines.append(f"| {cid} | Review required | Structure passed; decision status: {status}; semantic accuracy unverified. |")
        except Exception as exc:
            lines.append(f"| {cid} | Fail | {str(exc).replace('|','/').replace(chr(10),' ')} |")
    (a.output/"evaluation.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    totals={k:sum((c.get("usage") or {}).get(k,0) or 0 for c in calls) for k in ("prompt_tokens","completion_tokens","total_tokens")}
    usage=["# API usage report","","Recorded checkpoint calls only; failed calls without persisted checkpoints may be absent.",f"- Recorded calls: {len(calls)}",f"- Cases without recorded calls: {missing}"]+[f"- {k}: {v}" for k,v in totals.items()]+["- Cost: unavailable until provider billing rates and all failed attempts are reconciled."]
    (a.output/"usage_report.md").write_text("\n".join(usage)+"\n",encoding="utf-8")
    print(json.dumps({"cases":len(requests),"rows":len(rows),"recorded_calls":len(calls),"tokens":totals,"semantic_accuracy_certified":False},indent=2))
if __name__=="__main__": main()
