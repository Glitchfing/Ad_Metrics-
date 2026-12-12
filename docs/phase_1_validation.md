# Phase 1 validation protocol

## Read before analysis
The official problem has 500 scored cases across 30 campaigns, 37 worked examples, and 8 separate SQLite databases. Do not infer SQL joins from table names alone. The official file hierarchy is `dataset/`.

## Gate A: Data integrity
Run `python -m admetrics.audit --dataset ../hackerrank-orchestrate-december26/dataset --output artifacts/audit`.
Pass only when 8 SQLite files and all four CSVs can be read, `quick_check` passes, the output template header matches, scored case IDs are unique, and sample case IDs reconcile.

## Gate B: Interpret the report
Review `artifacts/audit/dataset_audit.md`, `database_schema.json`, `column_profiles.csv`, and `data_quality_report.json`. Investigate duplicate rows, missing values and unusual columns. Do not impute missing reporting values or automatically delete duplicates.

## Gate C: Source linkage (next step)
Manually verify `case_id` → scope, `scope_id` → delivery, `ad_id` → creative and `delivery_id` → outcomes and secondary reports. Check primary/foreign key behavior, actual value overlaps, and 1:1 versus 1:N joins before building ETL.

## Gate D: Temporal evidence (next step)
Find report publication timestamps and determine which records existed by each request's `as_of`. A measurement date is not a publication date. Do not accidentally aggregate later snapshots.

## Gate E: Submission constraints (later phases)
Build a dynamic evidence-grounded agent and an independent evaluator. Validate budget, eligibility, guards, evidence references, one record per scored case, and correct nested JSON. Follow the official `AGENTS.md` transcript format and `SUBMISSION.md` packaging guidance.

## Exit decision
This phase does not train ML or generate campaign decisions. Continue to Stage 2 EDA only after the schema, keys, observation grain, and temporal constraints have been reviewed.
