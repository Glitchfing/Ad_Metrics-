"""One-command entry point for AdMetrics scored CSV generation/replay.

Example (from extracted code.zip):
  py -3.11 main.py --dataset ..\\dataset --output ..\\output.csv --batch-dir traces
Use --batch-dir a fresh path and configure .env/ADMETRICS_* to run the agent API again.
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

from admetrics import batch
from admetrics.output_validation import FIELDS, validate_row
import json

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",default="output.csv",type=Path)
    p.add_argument("--batch-dir",default="traces",type=Path,
                   help="Existing 500 case checkpoints for reproducible replay, or an empty directory for API execution")
    a=p.parse_args()
    dataset=a.dataset.resolve()
    out=a.output.resolve()
    cache=a.batch_dir.resolve()
    if dataset in out.parents: raise ValueError("Do not write into the supplied dataset")
    args=sys.argv
    try:
        sys.argv=[args[0],"--dataset",str(dataset),"--output",str(cache)]
        batch.main()
    finally:
        sys.argv=args
    report=json.loads((cache/"batch_report.json").read_text(encoding="utf-8"))
    if report["requested"]!=500 or report["written"]!=500 or report["errors"]:
        raise RuntimeError("Incomplete agent run; refusing to emit scored output: "+str(report))
    source=cache/"prototype_output.csv"
    with (dataset/"marketing_requests.csv").open(encoding="utf-8-sig",newline="") as f:
        requests={r["case_id"]:r for r in csv.DictReader(f)}
    with source.open(encoding="utf-8",newline="") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=FIELDS: raise ValueError("Incorrect output header")
        rows=list(reader)
    if len(rows)!=500 or set(r["case_id"] for r in rows)!=set(requests):
        raise ValueError("Scored request coverage failed")
    for row in rows:
        for k in FIELDS:
            if k.endswith("_json"): row[k]=json.loads(row[k])
        validate_row(row,requests[row["case_id"]])
    out.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source,out)
    print("Generated and validated",len(rows),"rows:",out)

if __name__=="__main__": main()
