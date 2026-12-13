"""Conservative request-specific enrichment from checkpoint evidence."""
import re, math
from datetime import date, timedelta

def supplement(packet,row,recommendations,reasons,cite):
    e=packet["raw_evidence"]; r=e["request"]; q=r["question"]; d=packet["reasoning_view"]["decision"]
    ads={a["ad_id"]:a for a in e["ads"]}
    deliveries={x["delivery_id"]:x for x in e["deliveries"]}
    funded={a["ad_id"] for a in d["allocations"]}
    # Explicit peer reference: use recorded copy, never invent visual details.
    if re.search(r"peer creative|idea from the peer|peer-inspired",q,re.I):
        for did in re.findall(r"\bdelivery_\d+\b",q):
            delivery=deliveries.get(did)
            peer=ads.get(delivery["ad_id"]) if delivery else None
            if not peer or peer.get("ad_source")!="peer" or not peer.get("ad_copy"): continue
            for aid in sorted(funded):
                recommendations.append({"ad_variant_id":aid,"element":"ad copy","proposed_change":"Test the peer's copy framing adapted to the client's verified offer; do not transfer peer pricing or eligibility claims.","reference":peer["ad_copy"]})
            cite(did,"Explicit peer reference delivery.")
            cite(peer["ad_id"],"Recorded peer copy: "+peer["ad_copy"])
    # Signed quote grammar: both arms, one fee, daily capacity and day-zero timing.
    if re.search(r"test|experiment",q,re.I):
        for limit in e["limits"]:
            s=limit.get("reason") or ""
            m=re.search(r"test slot is ([A-Za-z]+ \d+)\. The agreed media floor is \$([\d.]+) for each arm and the experiment readout setup is \$([\d.]+) once\. Each arm must book (\d+) distinct eligible recipients, with (\d+) available per arm in total and (\d+) assigned per arm per day\. Allow (\d+|one|two|three|four|five|six|seven) days after delivery",s)
            if not m or "signed" not in s.lower(): continue
            from datetime import datetime
            start=date.fromisoformat(r["as_of"])
            try: start=datetime.strptime(str(start.year)+" "+m[1],"%Y %B %d").date()
            except ValueError: continue
            arm,fee=float(m[2]),float(m[3]); n,total,daily=map(int,m.groups()[3:6]); review={"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7}.get(m[7]); review=int(m[7]) if review is None else review
            if daily<=0: continue
            end=start+timedelta(days=math.ceil(n/daily)+review)
            deadline=None
            dm=re.search(r"report by ([A-Za-z]+ \d+)",q)
            if dm:
                try: deadline=datetime.strptime(str(start.year)+" "+dm[1],"%Y %B %d").date()
                except ValueError: pass
            available=float(row["unallocated_budget_usd"]); cost=round(2*arm+fee,2)
            c={"status":"proposed","comparison_id":None,"arms":["current creative","requested creative change"],"varied":["requested creative element"],"held_fixed":["eligible audience","placement","offer","CTA","media spend per arm"],"decision_rule":f"Adopt only if {r['objective']} improves and {r['secondary_metric']} {r['secondary_operator']} {r['secondary_limit_pct']}% after both arms settle.","estimated_cost_usd":cost,"available_for_test_usd":available,"fits_budget":cost<=available}
            if deadline: c["fits_deadline"]=start>=date.fromisoformat(r["as_of"]) and n<=total and end<=deadline
            row["comparisons_json"].append(c)
            cite(limit["limit_id"],"Signed experiment quote: "+s)
            reasons.append(f"Test: two arms at USD {arm:g} plus USD {fee:g} setup = USD {cost:g}; {n} recipients per arm, capacity {total}, earliest result {end.isoformat()}, remaining budget USD {available:g}.")
            break
