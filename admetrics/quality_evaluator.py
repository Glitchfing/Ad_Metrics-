"""Independent numerical checks and request coverage screening."""
import argparse,csv,json,collections,math,operator,re
from decimal import Decimal as D
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--batch",required=True,type=Path)
    p.add_argument("--csv",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    with a.csv.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
    checks=collections.Counter(); failures=collections.Counter(); flags=[]; screening=[]
    def check(cid,k,ok):
        checks[k]+=1
        if not ok: failures[k]+=1; flags.append({"case_id":cid,"check":k})
    ids=[r["case_id"] for r in rows]
    if len(ids)!=500 or len(set(ids))!=500: raise ValueError("Expected 500 unique scored rows")
    for row in rows:
        cid=row["case_id"]; packet=json.loads((a.batch/(cid+".json")).read_text(encoding="utf-8"))
        e=packet["raw_evidence"]; r=e["request"]; cutoff=r["as_of"]
        alloc=json.loads(row["allocations_json"]); metrics=json.loads(row["decision_metrics_json"])
        scopes={s["scope_id"]:s for s in e["scopes"]}; ads={x["ad_id"]:x for x in e["ads"]}; spend=collections.defaultdict(D)
        check(cid,"budget",sum((D(str(x["allocation_usd"])) for x in alloc),D(row["unallocated_budget_usd"]))==D(r["budget_usd"]))
        def latest(ids,table,key,value):
            out=[]
            for did in ids:
                rr=[x for x in e["reports"][table] if x["delivery_id"]==did and x[key]==value and x["reported_on"]<=cutoff]
                if rr:
                    x=max(rr,key=lambda x:x["reported_on"])
                    if not x.get("settles_on") or x["settles_on"]<=cutoff: out.append(x)
            return out
        for m in metrics:
            sid=m["scope"]["scope_id"]; aid=m["ad_variant_id"]
            ds=[x for x in e["deliveries"] if x["scope_id"]==sid and x["ad_id"]==aid and x["delivery_date"]<=cutoff]
            ids=[x["delivery_id"] for x in ds]; cost=sum(x["spend_usd"] for x in ds)
            n=sum(x["count"] for x in latest(ids,"outcome_reports","event",r["success_event"]) if x["count"] is not None)
            sec=[x for x in latest(ids,"secondary_reports","metric",r["secondary_metric"]) if x["numerator"] is not None and x["denominator"] is not None]
            den=sum(x["denominator"] for x in sec); rate=100*sum(x["numerator"] for x in sec)/den if den else None
            s=m["secondary"]; primary=m["primary"]
            if s["status"]=="confirmed":
                check(cid,"secondary_numeric",rate is not None and math.isclose(rate,s["value"],abs_tol=.005))
                if rate is not None:
                    op={"<=":operator.le,">=":operator.ge,"<":operator.lt,">":operator.gt,"=":operator.eq,"==":operator.eq}[r["secondary_operator"]]
                    check(cid,"guardrail_flag",s["meets_limit"]==op(rate,float(r["secondary_limit_pct"])))
            if primary["status"]=="confirmed" and primary["name"] in ("cost_per_outcome","max_confirmed_outcomes"):
                expected=cost/n if primary["name"]=="cost_per_outcome" and n else n if primary["name"]=="max_confirmed_outcomes" else None
                check(cid,"primary_numeric",expected is not None and math.isclose(expected,primary["value"],abs_tol=.005))
        for x in alloc:
            sid=x["scope"]["scope_id"]; aid=x["ad_variant_id"]; amount=D(str(x["allocation_usd"])); spend[sid]+=amount
            check(cid,"eligibility",scopes[sid]["eligible"]==1 and ads[aid]["ad_source"]=="campaign" and amount>0)
            m=next((m for m in metrics if m["scope"]["scope_id"]==sid and m["ad_variant_id"]==aid),None)
            check(cid,"funded_guardrail",m is not None and m["secondary"]["meets_limit"] is True and m["secondary"]["status"]=="confirmed")
            limits=[l["max_spend_usd"] for l in e["limits"] if l["scope_id"]==sid and l["ad_id"]==aid and l["effective_on"]<=cutoff and l["reported_on"]<=cutoff and l["max_spend_usd"] is not None]
            if limits: check(cid,"visible_ad_cap",amount<=D(str(min(limits))))
        for sid,amount in spend.items(): check(cid,"scope_cap",amount<=D(str(scopes[sid]["max_spend_usd"])))
        q=r["question"]; comps=json.loads(row["comparisons_json"]); creative=json.loads(row["creative_recommendations_json"])
        if re.search(r"\b(propose|design|recommend|plan|price|specify|outline|suggest)\b.{0,90}\b(test|experiment|comparison)\b",q,re.I) and not any(c["status"]=="proposed" for c in comps): screening.append({"case_id":cid,"flag":"possible_missing_test"})
        if re.search(r"\b(propose|recommend|suggest|identify|describe)\b.{0,80}\b(creative|opening|copy|shot|edit|visual)\b",q,re.I) and not creative: screening.append({"case_id":cid,"flag":"possible_missing_creative"})
        if not alloc: screening.append({"case_id":cid,"flag":"zero_allocation"})
    report={"rows":len(rows),"checks":dict(checks),"failures":dict(failures),"flagged_cases":flags,"screening":screening,"limitations":"Saved evidence only; no certification of retrieval completeness, financial projections, optimality or semantic accuracy."}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps({"checks":sum(checks.values()),"failures":sum(failures.values()),"screening":dict(collections.Counter(x["flag"] for x in screening))},indent=2))
    if failures: raise SystemExit(1)
if __name__=="__main__": main()
