"""Allocation-first vertical slice, deliberately not a complete submission."""
import argparse
import json
from pathlib import Path
from admetrics.agent import run_case
from admetrics.completed_comparisons import comparisons

def summarize(result):
    view=result["reasoning_view"]
    req=view["request"]
    decision=view["decision"]
    fields={"cost_per_outcome":("cost_per_outcome_usd","USD"),"max_confirmed_outcomes":("confirmed_outcomes","count"),"net_value":("historical_net_value_usd","USD")}
    field,unit=fields[req["objective"]]
    metrics=[]
    for r in decision["candidate_decisions"]:
        metrics.append({"ad_variant_id":r["ad_id"],"scope":{"scope_id":r["scope_id"]},
            "primary":{"name":req["objective"],"value":r[field],"unit":unit,"status":r["primary_statuses"][req["objective"]]},
            "secondary":{"name":req["secondary_metric"],"value":r["secondary_rate_pct"],"unit":"percent","status":r["secondary_status"],"operator":req["secondary_operator"],"limit":float(req["secondary_limit_pct"]),"meets_limit":r["secondary_pass"]}})
    allocations=[{"ad_variant_id":a["ad_id"],"scope":{"scope_id":a["scope_id"]},"allocation_usd":a["budget_usd"]} for a in decision["allocations"]]
    return {"case_id":req["case_id"],"campaign_brief":view["brief"]["source_path"],"allocations_json":allocations,
            "unallocated_budget_usd":decision["unallocated_budget_usd"],"decision_metrics_json":metrics,
            "comparisons_json":comparisons(result["raw_evidence"]) if "raw_evidence" in result else [],
            "rationale":decision["rationale"],"status":"allocation_prototype",
            "limitations":decision["limitations"]+["Creative output and comparison design review pending; semantic request review pending"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--case",required=True)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    dataset=a.dataset.resolve();output=a.output.resolve()
    if output==dataset or dataset in output.parents: raise ValueError("Output must be outside dataset")
    result=summarize(run_case(dataset,a.case))
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
