"""Extract bounded, evidence-selected frames for visual review, not visual claims."""
import argparse,json,shutil,subprocess
from pathlib import Path
from admetrics.evidence import load_case
from admetrics.creative import analyze
from admetrics.media_inspection import resolve_media

def select(evidence, funded):
    deliveries={d["delivery_id"]:d for d in evidence["deliveries"]}
    ads={a["ad_id"]:a for a in evidence["ads"]}
    result=[]
    for item in analyze(evidence):
        d=deliveries.get(item["delivery_id"])
        if not d or (d["scope_id"],d["ad_id"]) not in funded: continue
        paths=[p.strip() for p in (ads[d["ad_id"]].get("media_path") or "").splitlines() if Path(p.strip()).suffix.lower() in {".mp4",".mov",".webm",".mkv"}]
        if len(paths)!=1: continue
        windows=[item["largest_relative_dropoff"],item["highest_cta_click_count"]]
        seen=set()
        for w in windows:
            if not w or w["segment_report_id"] in seen: continue
            start,end=w["segment_start_ms"],w["segment_end_ms"]
            if not 0<=start<end: continue
            seen.add(w["segment_report_id"])
            result.append({"ad_id":d["ad_id"],"scope_id":d["scope_id"],"delivery_id":d["delivery_id"],"media_path":paths[0],"source_id":w["segment_report_id"],"start_ms":start,"end_ms":end,"sample_ms":sorted({start,(start+end)//2}),"visual_inspection":False})
    return result

def extract(dataset,output,windows):
    ds=Path(dataset).resolve();out=Path(output).resolve()
    if out==ds or ds in out.parents: raise ValueError("Output must be outside dataset")
    out.mkdir(parents=True,exist_ok=True)
    ffmpeg=shutil.which("ffmpeg")
    for i,w in enumerate(windows):
        w["frames"]=[]
        if not ffmpeg: w["status"]="ffmpeg_unavailable";continue
        try:
            p=resolve_media(ds,w["media_path"])
            for t in w["sample_ms"]:
                target=out/f"window_{i:03d}_{t}.jpg"
                if target.exists(): target.unlink()
                subprocess.run([ffmpeg,"-nostdin","-v","error","-ss",str(t/1000),"-i",str(p),"-frames:v","1","-vf","scale=480:-2","-y",str(target)],check=True,capture_output=True,timeout=30)
                if target.is_file() and target.stat().st_size:
                    w["frames"].append({"path":target.name,"requested_timestamp_ms":t})
            w["status"]="frames_extracted" if len(w["frames"])==len(w["sample_ms"]) else "partial"
        except (OSError,ValueError,subprocess.SubprocessError): w["status"]="extraction_error"
    return windows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path);p.add_argument("--case",required=True)
    p.add_argument("--plan",required=True,type=Path);p.add_argument("--output",required=True,type=Path)
    a=p.parse_args();plan=json.loads(a.plan.read_text(encoding="utf-8"))
    if plan["case_id"]!=a.case: raise ValueError("Case mismatch")
    funded={(r["scope"]["scope_id"],r["ad_variant_id"]) for r in plan["allocations_json"] if r["allocation_usd"]>0}
    result=extract(a.dataset,a.output,select(load_case(a.dataset,a.case),funded))
    (a.output/"manifest.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
