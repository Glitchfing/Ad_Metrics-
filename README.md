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

A matching column name does not prove a valid join; there is no validated historical dataset, ETL, forecasting model or allocation engine yet. Phase 2 will verify relations, report publication dates, and correct observation grains before computing performance statistics.

### Important competition instructions

Implement the eventual runnable submission in the official checkout's `code/` folder, generate `output.csv` through the agent, and follow the exact output JSON fields. The challenge also requires one per-case evaluator verdict, a usage report, coding-agent traces and a development transcript (`AGENTS.md`, `SUBMISSION.md`). This repo is the development workspace, not itself a submission.
