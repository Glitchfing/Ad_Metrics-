"""Timestamp-level descriptive video analysis without visual inspection."""
from collections import defaultdict
from admetrics.evidence import ratio

def analyze(evidence):
    groups=defaultdict(list)
    for r in evidence["reports"]["video_segment_metrics"]:
        start,end=r["playbacks_at_start"],r["playbacks_at_end"]
        duration=r["segment_end_ms"]-r["segment_start_ms"]
        drop=ratio(start-end,start,100) if start is not None and end is not None and 0<=end<=start and duration>0 else None
        groups[r["delivery_id"]].append({**r,"dropoff_pct":drop,"cta_clicks_per_second":ratio(r["cta_clicks"],duration/1000)})
    result=[]
    for did,segments in sorted(groups.items()):
        segments.sort(key=lambda r:r["segment_start_ms"])
        valid=[r for r in segments if r["dropoff_pct"] is not None]
        clicks=[r for r in segments if r["cta_clicks"] is not None]
        opening=next((r for r in valid if r["segment_start_ms"]==0),None)
        result.append({"delivery_id":did,"segments":segments,"largest_relative_dropoff":max(valid,key=lambda r:r["dropoff_pct"]) if valid else None,"highest_cta_click_count":max(clicks,key=lambda r:r["cta_clicks"]) if clicks else None,"opening_shot_test": {"start_ms":0,"end_ms":opening["segment_end_ms"],"hypothesis":"Test an alternative opening shot while holding remaining creative and targeting fixed","evidence_id":opening["segment_report_id"]} if opening else None,"visual_inspection":False})
    return result
