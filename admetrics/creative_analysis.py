import argparse
import json
from pathlib import Path
from admetrics.experiments import analyze as experiments
from admetrics.creative import analyze as creative

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--evidence",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    e=json.loads(a.evidence.read_text(encoding="utf-8"))
    result={"case_id":e["request"]["case_id"],"comparisons":experiments(e),"video_analysis":creative(e)}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({"case_id":result["case_id"],"comparisons":len(result["comparisons"]),"videos":len(result["video_analysis"])},indent=2))
