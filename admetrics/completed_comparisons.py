"""Historical comparison output with arm-level metrics and explicit evidence."""
from collections import defaultdict
from admetrics.metrics import compute
from admetrics.experiment_design import extract

def comparisons(evidence):
    req=evidence["request"]
    groups=defaultdict(list)
    for r in evidence["reports"]["ab_tests"]:
        groups[r["comparison_id"]].append(r)
    output=[]
    for cid,rows in sorted(groups.items()):
        arms=[]; refs=[]; seen=set()
        for aid in sorted({r["arm_id"] for r in rows}):
            ids={r["delivery_id"] for r in rows if r["arm_id"]==aid}
            ds=[d for d in evidence["deliveries"] if d["delivery_id"] in ids]
            overlap=bool(seen & ids);seen.update(ids)
            m=compute({**evidence,"deliveries":ds}) if len(ids)==1 and len(ds)==1 else []
            if len(m)!=1:
                arms.append({"arm_id":aid,"delivery_ids":sorted(ids),"status":"review_required"})
                continue
            arms.append({"arm_id":aid,"delivery_ids":sorted(ids),"metrics":m[0],"overlap":overlap})
            refs.extend({"source_id":i,"detail":"Arm "+aid+" measurement evidence"} for k in ("delivery_ids","outcome_report_ids","secondary_report_ids") for i in m[0][k])
        findings=[]
        for a in arms:
            m=a.get("metrics")
            if not m:
                findings.append(a["arm_id"]+": pooling or missing evidence requires review.")
                continue
            findings.append(f"{a['arm_id']}: spend USD {m['historical_spend_usd']}; qualifying outcomes {m['confirmed_outcomes']}; CPA USD {m['cost_per_outcome_usd']}; {req['secondary_metric']} {m['secondary_rate_pct']} percent ({m['secondary_status']}); meets limit: {m['secondary_pass']}.")
        design=extract(rows)
        output.append({"status":"analyzed","comparison_id":cid,"arms":[a["arm_id"] for a in arms],
            "varied":design["varied"],"held_fixed":design["held_fixed"],"design_extraction":design,"finding":" ".join(findings)+" Descriptive only; design and controlled variables require review.",
            "arm_details":arms,"evidence_refs":refs,"design_records":rows})
    return output
