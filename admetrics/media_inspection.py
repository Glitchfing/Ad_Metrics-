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
    cache={}
    for ad in ads:
        row={"ad_id":ad["ad_id"],"media_path":ad.get("media_path"),"visual_inspection":False}
        attachments=[]
        for value in (ad.get("media_path") or "").splitlines():
            value=value.strip()
            if not value: continue
            item={"media_path":value}
            try:
                p=resolve_media(dataset,value)
                if not p.is_file(): item["status"]="missing"
                else:
                    digest=hashlib.sha256(p.read_bytes()).hexdigest()
                    item.update(bytes=p.stat().st_size,sha256=digest)
                    kind="image" if p.suffix.lower() in {".jpg",".jpeg",".png",".webp",".bmp",".tiff"} else "video" if p.suffix.lower() in {".mp4",".mov",".webm",".mkv"} else "unknown"
                    key=(digest,kind)
                    item["cache_hit"]=key in cache
                    if key not in cache:
                        meta={"media_kind":kind}
                        if not probe: meta["status"]="ffprobe_unavailable"
                        else:
                            proc=subprocess.run([probe,"-v","error","-show_streams","-show_format","-of","json",str(p)],capture_output=True,text=True,timeout=30,check=True)
                            data=json.loads(proc.stdout)
                            streams=[s for s in data.get("streams",[]) if s.get("codec_type")=="video"]
                            meta["streams"]=[{k:s.get(k) for k in ("codec_name","width","height","avg_frame_rate","duration")} for s in streams]
                            if kind=="image":
                                for stream in meta["streams"]:
                                    stream["avg_frame_rate"]=None
                                    stream["duration"]=None
                            meta["duration_seconds"]=None if kind=="image" else data.get("format",{}).get("duration")
                            meta["status"]="metadata_extracted" if streams else "no_visual_stream"
                        cache[key]=meta
                    item.update(cache[key])
            except (ValueError,OSError,subprocess.SubprocessError) as exc:
                item.update(status="inspection_error",error=str(exc))
            attachments.append(item)
        row["attachments"]=attachments
        if not attachments: row["status"]="text_only"
        elif len(attachments)==1: row.update({k:v for k,v in attachments[0].items() if k!="media_path"})
        elif all(a["status"]=="metadata_extracted" for a in attachments): row["status"]="metadata_extracted"
        elif len({a["status"] for a in attachments})==1: row["status"]=attachments[0]["status"]
        else: row["status"]="partial_or_mixed"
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
    attachments=[a for row in rows for a in row["attachments"]]
    result["attachment_status_counts"]=dict(Counter(a["status"] for a in attachments))
    result["attachment_count"]=len(attachments)
    result["unique_content_count"]=len({a["sha256"] for a in attachments if "sha256" in a})
    result["cache_hits"]=sum(bool(a.get("cache_hit")) for a in attachments)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result["status_counts"],indent=2))
if __name__=="__main__": main()
