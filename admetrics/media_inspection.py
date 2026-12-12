"""Inspect actual media metadata without claiming semantic visual understanding."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from admetrics.ml_readiness import read

def resolve_media(dataset,value):
    if not value: return None
    root=(Path(dataset)/"media").resolve()
    p=(Path(dataset)/value).resolve()
    if root not in p.parents: raise ValueError("Media path outside media directory")
    return p

def inspect(dataset,ads):
    results=[]
    probe=shutil.which("ffprobe")
    for ad in ads:
        row={"ad_id":ad["ad_id"],"media_path":ad.get("media_path"),"visual_inspection":False}
        try:
            p=resolve_media(dataset,ad.get("media_path"))
            if p is None: row["status"]="text_only"
            elif not p.is_file(): row["status"]="missing"
            else:
                row.update(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                if not probe: row["status"]="ffprobe_unavailable"
                else:
                    proc=subprocess.run([probe,"-v","error","-show_streams","-show_format","-of","json",str(p)],capture_output=True,text=True,timeout=30,check=True)
                    data=json.loads(proc.stdout)
                    streams=[s for s in data.get("streams",[]) if s.get("codec_type")=="video"]
                    row["streams"]=[{k:s.get(k) for k in ("codec_name","width","height","avg_frame_rate","duration")} for s in streams]
                    row["duration_seconds"]=data.get("format",{}).get("duration")
                    row["status"]="metadata_extracted" if streams else "no_visual_stream"
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            row.update(status="inspection_error",error=str(exc))
        results.append(row)
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args();ds=a.dataset.resolve();out=a.output.resolve()
    if out==ds or ds in out.parents: raise ValueError("Output must be outside dataset")
    rows=inspect(ds,read(ds,"ads"))
    from collections import Counter
    result={"ads":len(rows),"status_counts":dict(Counter(r["status"] for r in rows)),"records":rows}
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result["status_counts"],indent=2))
if __name__=="__main__": main()
