"""Experiment diagnostics; never change rollout or infer randomization units."""
import argparse
import json
from pathlib import Path
from collections import defaultdict
from admetrics.metrics import compute
from admetrics.experiment_request import assess_request
from admetrics.experiment_statistics import compare_binary

def analyze(evidence, decision, reviewed_plan=None):
    req=evidence["request"]
    proposed=assess_request(req,decision,reviewed_plan)
    groups=defaultdict(set)
    for row in evidence["reports"]["ab_tests"]:
        groups[row["comparison_id"],row["arm_id"]].add(row["delivery_id"])
    historical=defaultdict(list)
    for (comparison,arm),ids in sorted(groups.items()):
        deliveries=[d for d in evidence["deliveries"] if d["delivery_id"] in ids]
        scopes={(d["scope_id"],d["ad_id"]) for d in deliveries}
        # Do not pool across placements or variants without verified cohort semantics.
        metrics=compute({**evidence,"deliveries":deliveries}) if len(scopes)==1 and len(deliveries)==len(ids) and len(ids)==1 else []
        historical[comparison].append({"arm_id":arm,"delivery_ids":sorted(ids),
            "metrics":metrics[0] if len(metrics)==1 else None,
            "status":"descriptive" if len(metrics)==1 else "pooling_or_missing_evidence_review"})
    comparisons=[]
    for cid,arms in sorted(historical.items()):
        overlap=len({d for a in arms for d in a["delivery_ids"]})!=sum(len(a["delivery_ids"]) for a in arms)
        comparisons.append({"comparison_id":cid,"arms":arms,"overlapping_deliveries":overlap,
            "statistical_inference":compare_binary(None,None),
            "inference_reason":"Independent randomized unit counts and design not established",
            "winner":None})
    return {"case_id":req["case_id"],"historical_comparisons":comparisons,
            "proposed_experiment":proposed,"rollout_unchanged":True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--decision",required=True,type=Path)
    p.add_argument("--reviewed-plan",type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    read=lambda p:json.loads(p.read_text(encoding="utf-8"))
    result=analyze(read(a.evidence),read(a.decision),read(a.reviewed_plan) if a.reviewed_plan else None)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
