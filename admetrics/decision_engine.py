"""Integrated deterministic prototype; not the official submission serializer."""
import argparse
import json
from pathlib import Path
from admetrics.evidence import load_case, ratio
from admetrics.optimizer import optimize
from admetrics.experiments import analyze as experiments
from admetrics.creative import analyze as creative

def decide(evidence):
    plan=optimize(evidence)
    comparisons=experiments(evidence)
    videos=creative(evidence)
    allocated=sum(a["budget_usd"] for a in plan["allocations"])
    projected=sum(a["projected_outcomes"] for a in plan["allocations"])
    refs={plan["case_id"]}
    for r in plan["candidate_decisions"]:
        refs.update((r["scope_id"],r["ad_id"]))
    for r in evidence["reports"]["ab_tests"]:
        if r.get("comparison_id"): refs.add(r["comparison_id"])
    for r in plan["candidate_decisions"]:
        for key in ("delivery_ids","outcome_report_ids","secondary_report_ids"):
            refs.update(r[key])
    for r in evidence["limits"]: refs.add(r["limit_id"])
    for r in evidence["reports"]["ab_tests"]: refs.add(r["arm_id"])
    for r in evidence["reports"]["video_segment_metrics"]: refs.add(r["segment_report_id"])
    # Include pending report identifiers, which explain excluded candidates.
    for table in ("outcome_reports","secondary_reports"):
        for r in evidence["reports"][table]: refs.add(r["report_id"])
    return {"case_id":plan["case_id"],"allocations":plan["allocations"],
            "unallocated_budget_usd":plan["unallocated_budget_usd"],
            "decision_metrics":{"allocated_usd":allocated,"projected_outcomes":projected,"projected_cpa_usd":ratio(allocated,projected)},
            "decision_status":plan.get("decision_status","baseline"),"candidate_decisions":plan["candidate_decisions"],"comparisons":comparisons,
            "creative_recommendations":[v["opening_shot_test"] for v in videos if v["opening_shot_test"]],
            "video_analysis":videos,"evidence_refs":sorted(refs),
            "rationale":"Financial terms require source-grounded interpretation; no rollout authorized." if plan.get("decision_status")=="financial_terms_required" else f"Allocated {allocated:.2f} USD to candidates passing initial eligibility and secondary checks; retained {plan['unallocated_budget_usd']:.2f} USD.",
            "limitations":plan["limitations"]+["Descriptive comparisons only","No visual inspection or LLM reasoning","Not official submission schema"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--case",required=True)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    dataset=a.dataset.resolve(); output=a.output.resolve()
    if dataset==output or dataset in output.parents: raise ValueError("Output must be outside dataset")
    result=decide(load_case(dataset,a.case))
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("case_id","allocations","unallocated_budget_usd","decision_metrics")},indent=2))

if __name__=="__main__": main()
