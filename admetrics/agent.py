"""Single-case orchestration baseline; no model calls or submission claims."""
import argparse
import json
from pathlib import Path
from admetrics.evidence import load_case
from admetrics.briefs import retrieve_brief
from admetrics.evidence_packet import compact
from admetrics.request_intelligence import interpret
from admetrics.case_context import assess
from admetrics.business_rules import compile_rules
from admetrics.financial_intelligence import assess as assess_finance
from admetrics.evidence_packet import size
from admetrics.booking_integration import assess as assess_booking
from admetrics.sensitivity import assess as assess_sensitivity
from admetrics.marginal import assess as assess_marginal
from admetrics.diagnostics import assess as assess_diagnostics

def run_case(dataset,case_id,reviewed_booking=None):
    evidence=load_case(dataset,case_id)
    brief=retrieve_brief(dataset,evidence["request"]["campaign_id"])
    result=compact(evidence,brief)
    result["reasoning_view"]["request_interpretation"]=interpret(evidence["request"])
    result["reasoning_view"]["context_analysis"]=assess(evidence)
    result["reasoning_view"]["business_rules"]=compile_rules(evidence["request"])
    result["reasoning_view"]["financial_analysis"]=assess_finance(evidence["request"],result["reasoning_view"]["decision"]["candidate_decisions"])
    result["reasoning_view"]["booking_analysis"]=assess_booking(evidence["request"],result["reasoning_view"]["decision"]["candidate_decisions"],reviewed_booking)
    result["reasoning_view"]["sensitivity_analysis"]=assess_sensitivity(evidence,result["reasoning_view"]["decision"]["candidate_decisions"])
    result["reasoning_view"]["marginal_analysis"]=assess_marginal(evidence["request"],result["reasoning_view"]["decision"])
    result["reasoning_view"]["performance_diagnostics"]=assess_diagnostics(evidence,result["reasoning_view"]["decision"]["candidate_decisions"])
    if "diagnostics" in result:
        diag=result["diagnostics"]
        diag["reasoning_bytes"]=size(result["reasoning_view"])
        diag["byte_reduction_pct"]=100*(diag["baseline_bytes"]-diag["reasoning_bytes"])/diag["baseline_bytes"]
    result["execution"]={"case_id":case_id,"mode":"deterministic_baseline",
        "stages":["load_case","retrieve_brief","calculate_and_optimize","rank_creatives","compact_evidence","interpret_request","assess_context","compile_business_rules","assess_finance","assess_booking","assess_sensitivity","assess_marginal","assess_diagnostics"],
        "model_calls":0,"semantic_review_required":True,"submission_ready":False}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--case",required=True)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--reviewed-booking",type=Path)
    a=p.parse_args()
    dataset=a.dataset.resolve();output=a.output.resolve()
    if output==dataset or dataset in output.parents: raise ValueError("Output must be outside dataset")
    result=run_case(dataset,a.case,json.loads(a.reviewed_booking.read_text(encoding="utf-8")) if a.reviewed_booking else None)
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=output.with_name(output.name+".tmp")
    tmp.write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    tmp.replace(output)
    print(json.dumps(result["execution"],indent=2))
if __name__=="__main__": main()
