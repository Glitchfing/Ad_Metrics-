"""Integrated semantic and analytical execution; proposed routes are not funding authorization."""
import argparse,json
from pathlib import Path
from admetrics.agent import run_case
from admetrics.semantic_agent import interpret
from admetrics.llm import Client
from admetrics.signed_booking import assess as assess_signed_booking

ROUTES={"financial":"financial_analysis","booking":"booking_analysis","capacity":"business_rules","eligibility":"business_rules","measurement":"performance_diagnostics","context":"context_analysis","peer":"performance_diagnostics","sensitivity":"sensitivity_analysis","experiment":"experiment_review","creative":"creative_review"}

def route(packet,semantic):
    view=packet["reasoning_view"]
    routes={}
    for row in semantic["requirements"]:
        name=ROUTES.get(row["kind"])
        if name:
            routes.setdefault(name,[]).append({"source":row["source"],"source_span":row["source_span"],"quote":row["quote"]})
    return [{"tool":name,"evidence":refs,"status":"analysis_available" if name in view else "review_required","funding_authorized":False} for name,refs in sorted(routes.items())]

def execute(dataset,case_id,client):
    packet=run_case(dataset,case_id)
    before=len(client.calls)
    semantic=interpret(packet,client)
    packet["reasoning_view"]["signed_booking_analysis"]=assess_signed_booking(packet["raw_evidence"],packet["reasoning_view"]["decision"]["candidate_decisions"])
    packet["semantic"]=semantic
    packet["tool_routes"]=route(packet,semantic)
    packet["execution"].update(mode="semantic_analytical_prototype",model_calls=len(client.calls)-before,semantic_review_required=True,submission_ready=False)
    packet["model_trace"]=client.calls[before:]
    return packet

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--case",required=True)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    dataset=a.dataset.resolve(); output=a.output.resolve()
    if output==dataset or dataset in output.parents: raise ValueError("Output must be outside dataset")
    result=execute(dataset,a.case,Client())
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=output.with_name(output.name+".tmp")
    tmp.write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    tmp.replace(output)
    print(json.dumps({"execution":result["execution"],"routes":[{"tool":r["tool"],"status":r["status"]} for r in result["tool_routes"]]},indent=2))
if __name__=="__main__": main()
