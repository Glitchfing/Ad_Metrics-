"""Integrated semantic and analytical execution; proposed routes are not funding authorization."""
import argparse,json
from copy import deepcopy
from admetrics.allocation_validator import validate
from pathlib import Path
from admetrics.agent import run_case
from admetrics.semantic_agent import interpret
from admetrics.llm import Client
from admetrics.signed_booking import assess as assess_signed_booking, assess_unit_terms

ROUTES={"financial":"financial_analysis","booking":"booking_analysis","capacity":"business_rules","eligibility":"business_rules","measurement":"performance_diagnostics","context":"context_analysis","peer":"performance_diagnostics","sensitivity":"sensitivity_analysis","experiment":"experiment_review","creative":"creative_review"}

def route(packet,semantic):
    view=packet["reasoning_view"]
    routes={}
    for row in semantic["requirements"]:
        name=ROUTES.get(row["kind"])
        if name:
            routes.setdefault(name,[]).append({"source":row["source"],"source_span":row["source_span"],"quote":row["quote"]})
    return [{"tool":name,"evidence":refs,"status":"analysis_available" if name in view else "review_required","funding_authorized":False} for name,refs in sorted(routes.items())]

def enforce_booking(packet):
    view=packet["reasoning_view"]
    analysis=view["signed_booking_analysis"]
    if analysis["status"]!="calculated_signed_booking": return
    winner=analysis["recommended_option"]
    budget=float(analysis["recommended_budget_usd"])
    allocations=[{"scope_id":winner["scope_id"],"ad_id":winner["ad_id"],"budget_usd":budget,"projected_outcomes":winner["projected_outcomes"]}] if winner else []
    unallocated=float(analysis["unallocated_budget_usd"])
    decision=deepcopy(view["decision"])
    check=validate(packet["raw_evidence"],{"case_id":decision["case_id"],"allocations_json":[{"scope":{"scope_id":a["scope_id"]},"ad_variant_id":a["ad_id"],"allocation_usd":a["budget_usd"]} for a in allocations],"unallocated_budget_usd":unallocated})
    analysis["validation"]=check
    if not check["passed"]: return
    projected=winner["projected_outcomes"] if winner else 0
    decision.update(allocations=allocations,unallocated_budget_usd=unallocated,decision_status="signed_booking_validated",decision_metrics={"allocated_usd":budget,"projected_outcomes":projected,"projected_cpa_usd":budget/projected if projected else None,"projected_net_value_usd":float(winner["net_value_usd"]) if winner else 0},rationale="Selected the feasible full-budget reservation with highest positive projected net contribution." if winner else "No feasible reservation has positive projected net contribution.")
    analysis["allocation_changed"]=decision["allocations"]!=view["decision"]["allocations"]
    view["baseline_decision"]=view["decision"]
    view["decision"]=decision
    # Recompute allocation-dependent diagnostics.
    from admetrics.marginal import assess
    view["marginal_analysis"]=assess(packet["raw_evidence"]["request"],decision)

def execute(dataset,case_id,client):
    packet=run_case(dataset,case_id)
    before=len(client.calls)
    semantic=interpret(packet,client)
    packet["reasoning_view"]["signed_booking_analysis"]=assess_signed_booking(packet["raw_evidence"],packet["reasoning_view"]["decision"]["candidate_decisions"])
    if packet['reasoning_view']['signed_booking_analysis']['status']=='unsupported_rule':
        packet['reasoning_view']['signed_booking_analysis']=assess_unit_terms(packet['raw_evidence'],packet['reasoning_view']['decision']['candidate_decisions'])
    enforce_booking(packet)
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
