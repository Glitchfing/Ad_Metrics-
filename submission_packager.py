"""Build and verify December Orchestrate upload artifacts from validated local run.

Usage:
  py -3.11 submission_packager.py --dataset ..\\dataset --batch artifacts\\final_batch
  py -3.11 submission_packager.py --dataset ..\\dataset --batch artifacts\\final_batch --log ..\\log.txt --agent-traces ..\\agent-trace

The development log and raw coding-agent exports must be authentic.
Scored *campaign execution* JSON checkpoints are placed in code.zip/traces;
they are NOT substituted for coding-agent conversation exports.
"""
import argparse,csv,hashlib,json,re,shutil,subprocess,sys,zipfile
from pathlib import Path

REQUIRED=("main.py","README.md","requirements.txt",".env.example")
CODE_DIRS=("admetrics","tests")
EXPECTED_HEADER="case_id,allocations_json,unallocated_budget_usd,decision_metrics_json,creative_recommendations_json,comparisons_json,evidence_refs_json,rationale"
SECRET_PATTERN=re.compile(r"AIza[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9_-]{20,}",re.I)

def run(*args):
    print("+", " ".join(str(s) for s in args),flush=True)
    subprocess.run([sys.executable,*map(str,args)],check=True,cwd=Path(__file__).resolve().parent)

def add_tree(z,src,prefix):
    for p in sorted(src.rglob("*")):
        if not p.is_file(): continue
        parts=p.relative_to(src).parts
        if any(x in ("__pycache__",".git",".venv","node_modules") for x in parts): continue
        if p.suffix.lower() in (".pyc",".pyo",".zip"): continue
        if p.name==".env" or p.name.startswith(".env.") and p.name!=".env.example": continue
        z.write(p,str(Path(prefix,*parts)).replace("\\","/"))

def verify_zip(path,required):
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None: raise ValueError(path.name+" failed integrity check")
        names=z.namelist()
        if len(names)!=len(set(names)): raise ValueError("Duplicate archive member")
        for n in names:
            if n.startswith("/") or ".." in Path(n).parts or "\\" in n:
                raise ValueError("Unsafe archive member: "+n)
        for p in required:
            if p not in names: raise ValueError("Missing required file "+p+" in "+path.name)
        if any(n.lower().endswith(".zip") for n in names) and path.name=="code.zip":
            raise ValueError("Nested zip found in code.zip")
    return len(names)

def check_csv(dataset,source):
    with (dataset/"marketing_requests.csv").open(encoding="utf-8-sig",newline="") as f:
        ids=[r["case_id"] for r in csv.DictReader(f)]
    raw=source.read_bytes()
    if b"\r\n" in raw: raise ValueError("CSV must use LF line endings")
    with source.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if ",".join(reader.fieldnames or [])!=EXPECTED_HEADER: raise ValueError("Unexpected CSV header")
        rows=list(reader)
    if len(ids)!=500 or len(rows)!=500 or len(set(ids))!=500:
        raise ValueError("Expected 500 unique scored IDs and exactly 500 predictions")
    if set(ids)!={r["case_id"] for r in rows}: raise ValueError("Case ID mismatch")
    for row in rows:
        for key in row:
            if key.endswith("_json"):
                if "\n" in row[key]: raise ValueError("Multiline JSON field "+key)
                parsed=json.loads(row[key])
                if not isinstance(parsed,list) or not all(isinstance(x,dict) for x in parsed):
                    raise ValueError("Invalid JSON array "+key)
    return hashlib.sha256(raw).hexdigest()

def scan_secret(path):
    if path.suffix.lower() not in (".txt",".json",".jsonl",".md",".py",".csv",".yaml",".yml"):
        return
    if path.stat().st_size>4000000: return
    if SECRET_PATTERN.search(path.read_text(encoding="utf-8",errors="replace")):
        raise ValueError("Possible secret found in "+str(path)+"; redact the staged copy, not the source")

def make_zip_from_directory(source,zip_path):
    with zipfile.ZipFile(zip_path,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        add_tree(z,source,"")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",type=Path,default=Path("..")/"dataset")
    p.add_argument("--batch",type=Path,default=Path("artifacts")/"final_batch")
    p.add_argument("--target",type=Path,default=Path("..")/"AdMetrics_Submission")
    p.add_argument("--log",type=Path,default=None)
    p.add_argument("--agent-traces",type=Path,default=None)
    a=p.parse_args()
    repo=Path(__file__).resolve().parent
    def resolve(p): return p.resolve() if p.is_absolute() else (repo/p).resolve()
    dataset,batch,target=map(resolve,(a.dataset,a.batch,a.target))
    if not dataset.is_dir(): raise FileNotFoundError(dataset)
    source=batch/"prototype_output.csv"
    if not source.is_file(): raise FileNotFoundError(source)
    target.mkdir(parents=True,exist_ok=True)
    digest=check_csv(dataset,source)
    run("-m","admetrics.output_validation","--dataset",dataset,"--csv",source)
    evaluation=repo/"evaluation";evaluation.mkdir(exist_ok=True)
    run("-m","admetrics.quality_evaluator","--batch",batch,"--csv",source,"--output",evaluation/"quality_audit.json")
    run("-m","admetrics.submission_report","--dataset",dataset,"--batch",batch,"--output",evaluation)
    stage=target/"code_stage"
    if stage.exists(): shutil.rmtree(stage)
    stage.mkdir()
    for name in REQUIRED:
        src=repo/name
        if not src.is_file(): raise FileNotFoundError(src)
        shutil.copy2(src,stage/name)
    for name in CODE_DIRS: shutil.copytree(repo/name,stage/name,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
    shutil.copytree(evaluation,stage/"evaluation",ignore=shutil.ignore_patterns("__pycache__","*.pyc","*.zip"))
    traces=stage/"traces";traces.mkdir()
    case_files=sorted(batch.glob("case_*.json"))
    if len(case_files)!=500: raise ValueError("Exactly 500 persisted scored agent packets required; found "+str(len(case_files)))
    for src in case_files: shutil.copy2(src,traces/src.name)
    for f in stage.rglob("*"):
        if f.is_file() and f.name!=".env.example": scan_secret(f)
    # Outputs are generated by the agent's batch API; do not modify or correct individual CSV rows.
    shutil.copyfile(source,target/"output.csv")
    if hashlib.sha256((target/"output.csv").read_bytes()).hexdigest()!=digest:
        raise ValueError("Copy changed the generated output")
    codezip=target/"code.zip"
    make_zip_from_directory(stage,codezip)
    count=verify_zip(codezip,["main.py","README.md","requirements.txt","evaluation/evaluation.md","evaluation/usage_report.md","evaluation/quality_audit.json","traces/"+case_files[0].name])
    print("CODE ZIP READY:",codezip,"entries:",count)
    print("OUTPUT CSV READY:",target/"output.csv","rows: 500 sha256:",digest)
    log=resolve(a.log) if a.log is not None else (repo.parent/"log.txt")
    trace_dir=resolve(a.agent_traces) if a.agent_traces is not None else (repo.parent/"agent-trace")
    if not log.is_file() or not trace_dir.is_dir() or not any(p.is_file() for p in trace_dir.rglob("*")):
        stale=target/"chat_transcript.zip"
        if stale.exists(): stale.unlink()
        print("TRANSCRIPT NOT YET READY. Authentic log required:",log)
        print("Raw coding-agent exports required in:",trace_dir)
        print("Do not substitute scored case_*.json packets for conversation exports.")
        return
    chatstage=target/"transcript_stage"
    if chatstage.exists(): shutil.rmtree(chatstage)
    chatstage.mkdir()
    # Retain exactly the real log text, normalizing line endings only.
    msg=log.read_text(encoding="utf-8-sig")
    if len(msg.strip())<60: raise ValueError("Development transcript too short")
    (chatstage/"log.txt").write_text(msg.replace("\r\n","\n").replace("\r","\n"),encoding="utf-8",newline="\n")
    scan_secret(chatstage/"log.txt")
    for f in trace_dir.rglob("*"):
        if f.is_file(): scan_secret(f)
    inner=chatstage/"agent-trace.zip"
    with zipfile.ZipFile(inner,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        add_tree(z,trace_dir,"agent-trace")
    verify_zip(inner,[])
    outer=target/"chat_transcript.zip"
    with zipfile.ZipFile(outer,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(chatstage/"log.txt","log.txt")
        z.write(inner,"agent-trace.zip")
    verify_zip(outer,["log.txt","agent-trace.zip"])
    with zipfile.ZipFile(outer) as z:
        if set(z.namelist())!={"log.txt","agent-trace.zip"}:
            raise ValueError("Outer transcript archive must have exactly two root files")
    print("TRANSCRIPT ZIP READY:",outer)
    print("All three submission artifacts validated. Review before browser upload.")

if __name__=="__main__": main()
