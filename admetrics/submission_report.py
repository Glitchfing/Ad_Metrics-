"""Per-case evidence/decision audit and checkpointed API usage report."""
import argparse,csv,json,collections
from decimal import Decimal
from pathlib import Path
from admetrics.output_validation import validate_row,FIELDS

# Standard (non-batch) Gemini Developer API paid-tier list rates checked Dec 2026:
# https://ai.google.dev/gemini-api/docs/pricing
PRICES={"gemini-3.5-flash-lite":(Decimal("0.30"),Decimal("2.50"))}

def safe(v):
    return str(v).replace("|","/").replace("\n"," ").strip()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--batch",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    with (a.dataset/"marketing_requests.csv").open(encoding="utf-8-sig",newline="") as f:
        requests={r["case_id"]:r for r in csv.DictReader(f)}
    with (a.batch/"prototype_output.csv").open(encoding="utf-8",newline="") as f:
        rows={r["case_id"]:r for r in csv.DictReader(f)}
    audit_path=a.output/"quality_audit.json"
    audited={}
    if audit_path.exists():
        audit=json.loads(audit_path.read_text(encoding="utf-8"))
        for flag in audit.get("screening",[]): audited.setdefault(flag["case_id"],[]).append(flag["flag"])
        for flag in audit.get("flagged_cases",[]): audited.setdefault(flag["case_id"],[]).append("failed_"+flag["check"])
    lines=["# Full scored-case evaluation","","This is an evidence/constraint review of the agent's generated plans, not a hidden-answer score or semantic certification.","","The flags from request screening indicate questions for human review, not adjudicated model failures.","","| Case | Verdict | Retrieval / reasoning / decision review |","|---|---|---|"]
    by_model=collections.defaultdict(list);missing=0;bad=0
    for cid,req in requests.items():
        try:
            row=rows[cid]
            for key in FIELDS:
                if key.endswith("_json"): row[key]=json.loads(row[key])
            validate_row(row,req)
            packet=json.loads((a.batch/(cid+".json")).read_text(encoding="utf-8"))
            e=packet["raw_evidence"]
            trace=packet.get("model_trace",[])
            if not trace: missing+=1
            for t in trace: by_model[t.get("model") or "unrecorded"].append(t)
            n=len(row["allocations_json"])
            briefing=bool(packet.get("reasoning_view",{}).get("brief"))
            src=len(e.get("deliveries",[]))
            asof=req.get("as_of","unknown")
            comparison=row["comparisons_json"]; creative=row["creative_recommendations_json"]
            evidence=len(row["evidence_refs_json"])
            flags=audited.get(cid,[])
            s=("Cutoff "+str(asof)+"; brief "+("retrieved" if briefing else "not separately verified")
               +"; "+str(len(e.get("scopes",[])))+" scopes / "+str(src)+" historical deliveries"
               +"; "+str(evidence)+" cited sources; "+str(len(comparison))+" comparisons / "
               +str(len(creative))+" creative suggestions; "+str(n)+" allocations; "
               +"budget reconciled and row schema valid"
               +("; audit screening: "+", ".join(flags) if flags else "")
               +"; creative and semantic correctness not independently certified.")
            lines.append("| "+safe(cid)+" | Review required | "+safe(s)+" |")
        except Exception as exc:
            bad+=1
            lines.append("| "+safe(cid)+" | Fail | "+safe(type(exc).__name__+": "+str(exc))+" |")
    (a.output/"evaluation.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    usage=["# API token usage and cost estimate","",
           "Scope: persisted model attempt records in the 500 scored case checkpoints used to generate the submitted CSV.",
           "Attempt records may include retry failures; interrupted calls not persisted are not reconstructed.",
           "The estimate is standard paid-tier list price, not a measured bill; free-tier usage may cost $0.",
           "Batch/Flex/Priority processing, taxes, cached billing and other fees are not assumed.",
           "Price source: https://ai.google.dev/gemini-api/docs/pricing (December 2026).","",
           "| Model | Recorded attempts | Successful attempts | Input tokens | Output tokens | Total tokens | Estimated USD |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    total_call=total_ok=total_in=total_out=total_tok=0;priced=Decimal("0");unknown=[]
    for model,records in sorted(by_model.items()):
        inp=sum((t.get("usage") or {}).get("prompt_tokens") or 0 for t in records)
        out=sum((t.get("usage") or {}).get("completion_tokens") or 0 for t in records)
        tok=sum((t.get("usage") or {}).get("total_tokens") or 0 for t in records)
        ok=sum(t.get("status")=="ok" for t in records)
        total_call+=len(records);total_ok+=ok;total_in+=inp;total_out+=out;total_tok+=tok
        rate=PRICES.get(model)
        cost=(Decimal(inp)*rate[0]+Decimal(out)*rate[1])/Decimal(1000000) if rate else None
        if cost is None: unknown.append(model)
        else: priced+=cost
        usage.append(f"| {safe(model)} | {len(records)} | {ok} | {inp} | {out} | {tok} | {float(cost):.6f} " +(" |" if cost is not None else "|"))
        if cost is None: usage[-1]=f"| {safe(model)} | {len(records)} | {ok} | {inp} | {out} | {tok} | unknown |"
    usage.extend(["",f"- Scored requests: {len(requests)}",
                  f"- Recorded attempts: {total_call}; successful attempts: {total_ok}",
                  f"- Requests without model traces: {missing}",
                  f"- Total input tokens: {total_in}; output tokens: {total_out}; all recorded tokens: {total_tok}",
                  f"- Average total tokens per scored request: {total_tok/len(requests):.3f}",
                  f"- Average input/output tokens per scored request: {total_in/len(requests):.3f} / {total_out/len(requests):.3f}",
                  f"- Estimated paid-tier cost for priced models (USD): {priced:.6f}",
                  f"- Estimated paid-tier cost per scored request (USD): {priced/Decimal(len(requests)):.6f}",
                  f"- Models with unavailable unit pricing: {', '.join(unknown) if unknown else 'none'}",
                  "- Model trace records exclude provider credentials and prompt bodies; campaign evidence is stored separately.",
                  "- Actual invoice cost and failed attempts before checkpoint persistence cannot be verified."])
    (a.output/"usage_report.md").write_text("\n".join(usage)+"\n",encoding="utf-8")
    print(json.dumps({"cases":len(requests),"rows":len(rows),"failed_evaluations":bad,
                      "recorded_calls":total_call,"successful_calls":total_ok,
                      "tokens":{"prompt_tokens":total_in,"completion_tokens":total_out,"total_tokens":total_tok},
                      "estimated_paid_tier_usd":str(priced),"semantic_accuracy_certified":False},indent=2))
    if bad: raise SystemExit(1)
if __name__=="__main__": main()
