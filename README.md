# AdMetrics — Evidence-Grounded Marketing Intelligence

A reproducible, CPU-first marketing decision intelligence project developed for HackerRank Orchestrate December 2026.

## Phase 1: source dataset audit

Phase 1 inspects the supplied request CSVs, SQLite databases, campaign briefs and creative media **without modifying the source files**. It produces a machine-readable inventory, database schemas, column-level profiles, integrity checks and a Markdown report.

The competition data is **not copied into this repository**. Obtain it from [the official challenge repository](https://github.com/interviewstreet/hackerrank-orchestrate-december26).

### Windows PowerShell setup

Clone this repository and the official challenge repository as siblings:

```powershell
git clone https://github.com/Glitchfing/Ad_Metrics-.git
git clone https://github.com/interviewstreet/hackerrank-orchestrate-december26.git
cd Ad_Metrics-
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m admetrics.audit --dataset ..\hackerrank-orchestrate-december26\dataset --output artifacts\audit
python -m unittest discover -s tests -v
```

No third-party packages are required for this phase. Run the audit from any working directory by supplying an absolute dataset path if necessary.

### Phase 1 artifacts

- `dataset_inventory.csv` — files, sizes and hashes.
- `database_schema.json` — discovered tables, columns, primary and foreign keys.
- `table_statistics.csv` — counts and duplicates (duplicate estimation is skipped for wide tables).
- `column_profiles.csv` — null counts and distinct counts.
- `csv_profiles.csv` — request file headers, records, missing and distinct counts.
- `data_quality_report.json` — checks and warnings, not silent data repair.
- `candidate_relationships.json` — matching column names as **hypotheses only**.
- `media_inventory.csv` — creative file inventory (metadata only).
- `dataset_audit.md` — overview and validation gate.

### What this phase does not claim

A matching column name does not prove a valid join. Subsequent modules implement evidence retrieval, metrics, optimization and semantic interpretation.

### Important competition instructions

Implement the eventual runnable submission in the official checkout's `code/` folder, generate `output.csv` through the agent, and follow the exact output JSON fields. The challenge also requires one per-case evaluator verdict, a usage report, coding-agent traces and a development transcript (`AGENTS.md`, `SUBMISSION.md`). This repo is the development workspace, not itself a submission.

## LLM setup (Windows PowerShell, Python 3.11)

From the repository root, with the official dataset at `..\dataset`:

```powershell
py -3.11 -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
git check-ignore .env
py -3.11 -m unittest discover -s tests -v
py -3.11 -m admetrics.semantic_agent --dataset ..\dataset --case case_01 --output artifacts\agent\semantic_case_01.json
```

Set your API key and permitted model in `.env`. Do not overwrite an existing configured `.env`. Existing shell variables take precedence. Never commit or package `.env` or credentials; only `.env.example` is safe to distribute. The semantic stage validates source quotations but does not authorize allocations. Provider availability and competition eligibility must be confirmed before scored execution.

## Final reproduction (no frontend required)

From the repository root, configure the API using the existing .env, then run:

```powershell
py -3.11 -m admetrics.batch --dataset ..\dataset --output artifacts\final_batch
py -3.11 -m admetrics.output_validation --dataset ..\dataset --csv artifacts\final_batch\prototype_output.csv
py -3.11 -m admetrics.submission_report --dataset ..\dataset --batch artifacts\final_batch --output evaluation
py -3.11 -m admetrics.quality_evaluator --batch artifacts\final_batch --csv artifacts\final_batch\prototype_output.csv --output evaluation\quality_audit.json
Copy-Item artifacts\final_batch\prototype_output.csv output.csv -Force
```

Existing checkpoints are reused; a fresh output directory triggers live agent calls. Keep checkpoint versions consistent with the code and dataset. The independent audit checks saved evidence, not completeness of original retrieval. Screening flags are not confirmed errors. Creative interpretation, experiment feasibility, financial projection and semantic completeness remain limited. Structural success is not a hidden-answer accuracy score.

For submission follow the official SUBMISSION.md and agent_trace_instructions.md. Include runnable code, requirements, evaluation reports and actual traces; exclude credentials, dataset, installed dependencies, caches and Git metadata. Preserve authentic conversation logs; do not fabricate missing traces. Recorded usage may omit failed calls from interrupted runs.
