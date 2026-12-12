"""Phase 1B: observed relationships and temporal/numeric profiles."""
import argparse
import csv
import json
import re
from collections import Counter
from contextlib import closing
from datetime import datetime
from pathlib import Path
from admetrics.audit import DB_NAMES, open_readonly, quoted_identifier, write_json

def date_value(value):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None

def relationship(left, right):
    a = Counter(v for v in left if v is not None and v != "")
    b = Counter(v for v in right if v is not None and v != "")
    common = a.keys() & b.keys()
    return {"left_distinct": len(a), "right_distinct": len(b),
            "shared_distinct": len(common), "left_unmatched": len(a.keys()-b.keys()),
            "right_unmatched": len(b.keys()-a.keys()),
            "left_coverage": len(common)/len(a) if a else None,
            "right_coverage": len(common)/len(b) if b else None,
            "matched_cardinality": (("1" if all(a[k]==1 for k in common) else "N")+":"+
                                    ("1" if all(b[k]==1 for k in common) else "N")) if common else None,
            "inner_join_rows": sum(a[k]*b[k] for k in common),
            "semantic_validation": "pending"}

def run(dataset, output):
    dataset, output = Path(dataset).resolve(), Path(output).resolve()
    if not dataset.is_dir():
        raise FileNotFoundError(dataset)
    if output == dataset or dataset in output.parents:
        raise ValueError("Output must be outside dataset")
    output.mkdir(parents=True, exist_ok=True)
    sources, profiles, temporal, examples = {}, {}, {}, {}
    for db in DB_NAMES:
        with closing(open_readonly(dataset/db)) as con:
            for (table,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
                cur = con.execute("SELECT * FROM "+quoted_identifier(table))
                fields = [d[0] for d in cur.description]
                rows = [dict(zip(fields,r)) for r in cur]
                sources[db+"/"+table] = (fields,rows)
    for name in ("marketing_requests.csv","sample_marketing_requests.csv","sample_output.csv"):
        with (dataset/name).open(encoding="utf-8-sig",newline="") as f:
            reader = csv.DictReader(f)
            sources[name] = (reader.fieldnames or [],list(reader))
    keys = {}
    for name,(fields,rows) in sources.items():
        profiles[name], temporal[name] = {}, {}
        examples[name] = rows[:3]
        for field in fields:
            vals = [r.get(field) for r in rows]
            valid = [v for v in vals if v is not None and v != ""]
            numeric = [v for v in valid if isinstance(v,(int,float))]
            p = {"rows":len(vals),"missing":len(vals)-len(valid),
                 "missing_percent":100*(len(vals)-len(valid))/len(vals) if vals else None}
            if numeric:
                p.update(numeric_count=len(numeric),minimum=min(numeric),maximum=max(numeric),
                         negative_count=sum(v<0 for v in numeric),zero_count=sum(v==0 for v in numeric))
            if re.search(r"status|state",field,re.I):
                p["value_counts"] = dict(Counter(str(v) for v in valid))
            profiles[name][field] = p
            if field.lower().endswith("_id"):
                keys.setdefault(field.lower(),[]).append((name,vals))
            if re.search(r"date|time|as_of|_at$|window_start|window_end",field,re.I):
                parsed = [d for v in valid if (d:=date_value(v)) is not None]
                # ISO strings preserve source timezone representation; not a cutoff comparison.
                strings = sorted(d.isoformat() for d in parsed)
                temporal[name][field] = {"parsed":len(parsed),"unparsed":len(valid)-len(parsed),
                    "first_iso_lexical":strings[0] if strings else None,
                    "last_iso_lexical":strings[-1] if strings else None}
    links = []
    for key, groups in keys.items():
        for i,(a,av) in enumerate(groups):
            for b,bv in groups[i+1:]:
                links.append({"key":key,"left":a,"right":b,**relationship(av,bv)})
    write_json(output/"relationship_validation.json",links)
    write_json(output/"deep_column_profiles.json",profiles)
    write_json(output/"temporal_profile.json",temporal)
    write_json(output/"representative_records.json",examples)
    write_json(output/"ml_feasibility.json",{"status":"not established",
        "source_row_counts":{n:len(r) for n,(_,r) in sources.items()},
        "required_next_checks":["independent observation grain","target availability at cutoff",
        "grouped and temporal holdout","baseline comparison","causal limits of historical spend"]})
    summary={"sources":len(sources),"candidate_pairs":len(links),
        "pairs_with_overlap":sum(x["shared_distinct"]>0 for x in links),
        "temporal_candidate_columns":sum(map(len,temporal.values())),
        "cutoff_validation":"pending semantic mapping",
        "phase_1b":"profiles generated; semantic review required"}
    write_json(output/"deep_audit_summary.json",summary)
    print(json.dumps(summary,indent=2))
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",default=Path("artifacts/deep_audit"),type=Path)
    a=p.parse_args()
    run(a.dataset,a.output)
