"""Evidence-grounded output enrichment; no invented visual observations."""
def enrich(packet,row):
    v=packet["reasoning_view"]; d=v["decision"]; e=packet["raw_evidence"]; r=e["request"]
    refs=[]; recommendations=[]; reasons=[d["rationale"]]
    def cite(i,detail):
        if i and {"source_id":i,"detail":detail} not in refs: refs.append({"source_id":i,"detail":detail})
    cite(r["case_id"],"Request objective, budget, cutoff and secondary limit.")
    funded={(a["scope_id"],a["ad_id"]) for a in d["allocations"]}
    for m in d["candidate_decisions"]:
        key=(m["scope_id"],m["ad_id"])
        label=f"{key[1]} in {key[0]}"
        for i in m["delivery_ids"]: cite(i,f"{label}: historical delivery spend included in USD {m['historical_spend_usd']}.")
        for i in m["outcome_report_ids"]: cite(i,f"{label}: qualifying outcome evidence for {m['confirmed_outcomes']} confirmed outcomes.")
        for i in m["secondary_report_ids"]: cite(i,f"{label}: settled secondary rate {m['secondary_rate_pct']}%; meets limit {m['secondary_pass']}.")
        cite(key[0],f"Placement scope for {label}.")
        if key in funded or m["secondary_pass"] is not True:
            reasons.append(f"{label}: {'funded' if key in funded else 'not funded'}; historical CPA {m['cost_per_outcome_usd']}, secondary {m['secondary_rate_pct']}% ({m['secondary_status']}), meets limit {m['secondary_pass']}.")
        for x in e["reports"]["secondary_reports"]:
            if x["delivery_id"] in m["delivery_ids"] and x["metric"]==r["secondary_metric"] and m["secondary_status"]=="pending":
                cite(x["report_id"],f"{label}: secondary result pending at cutoff; settlement {x.get('settles_on')}.")
    for x in e["limits"]:
        cite(x["limit_id"],f"Visible limit for {x['ad_id']} in {x['scope_id']}: maximum spend {x.get('max_spend_usd')}, remaining capacity {x.get('remaining_capacity')}.")
    booking=v.get("signed_booking_analysis",{})
    if d.get("decision_status")=="signed_booking_validated":
        options={(x["scope_id"],x["ad_id"]):x for x in booking["options"]}
        for m in row["decision_metrics_json"]:
            x=options.get((m["scope"]["scope_id"],m["ad_variant_id"]))
            if x:
                m["primary"]={"name":"net_value","value":round(float(x["net_value_usd"]),2),"unit":"USD","status":"projected"}
                cite(x["source_id"],f"Signed contribution {x['signed_contribution_usd']} per qualifying outcome for {x['ad_id']}.")
                reasons.append(f"{x['ad_id']}: projected outcomes {x['projected_outcomes']}, projected net contribution USD {float(x['net_value_usd']):.2f}.")
    deliveries={x["delivery_id"]:x for x in e["deliveries"]}
    for video in d["video_analysis"]:
        delivery=deliveries.get(video["delivery_id"])
        if not delivery or (delivery["scope_id"],delivery["ad_id"]) not in funded: continue
        segment=video["highest_cta_click_count"]
        opening=video["opening_shot_test"]
        if not segment or not opening or not segment["cta_clicks"]: continue
        ref=f"{segment['segment_start_ms']/1000:g}–{segment['segment_end_ms']/1000:g}s"
        recommendations.append({"ad_variant_id":delivery["ad_id"],"element":"video opening","proposed_change":"Test moving the CTA-engagement segment earlier while keeping the offer and targeting fixed; inspect footage before editing. This is a hypothesis, not a verified visual observation.","reference":ref})
        cite(segment["segment_report_id"],f"Segment {ref} recorded {segment['cta_clicks']} CTA clicks; motivates opening test.")
        cite(opening["evidence_id"],"Opening segment measurement for proposed edit.")
    for c in row["comparisons_json"]:
        cite(c["comparison_id"],"Recorded completed comparison.")
        for arm in c["arms"]: cite(arm,"Recorded comparison arm.")
    if recommendations and any(word in r["question"].lower() for word in ("test","experiment","comparison")):
        rec=recommendations[0]
        row["comparisons_json"].append({"status":"proposed","comparison_id":None,"arms":["current opening","earlier CTA segment"],"varied":["opening sequence"],"held_fixed":["audience","placement","offer","copy","CTA","spend per arm"],"decision_rule":f"Switch only if {r['objective']} improves and {r['secondary_metric']} {r['secondary_operator']} {r['secondary_limit_pct']}% after both arms settle."})
        reasons.append("Proposed creative test is not authorized for spending; cost and settlement feasibility require verified terms.")
    from admetrics.final_enrichment import supplement
    supplement(packet,row,recommendations,reasons,cite)
    row["creative_recommendations_json"]=recommendations
    row["evidence_refs_json"]=refs
    row["rationale"]=" ".join(reasons)
    return row
