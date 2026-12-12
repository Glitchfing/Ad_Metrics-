"""Read-only dataset audit for the HackerRank Orchestrate December 2026 pack.

Run:
    python -m admetrics.audit --dataset PATH_TO_CHALLENGE_DATASET --output artifacts/audit
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

DB_NAMES = (
    "ads.sqlite", "case_scopes.sqlite", "ad_limits.sqlite",
    "delivery_report.sqlite", "outcome_reports.sqlite",
    "secondary_reports.sqlite", "ab_tests.sqlite",
    "video_segment_metrics.sqlite",
)
CSV_NAMES = ("marketing_requests.csv", "sample_marketing_requests.csv", "sample_output.csv", "output.csv")
OUTPUT_COLUMNS = (
    "case_id", "allocations_json", "unallocated_budget_usd",
    "decision_metrics_json", "creative_recommendations_json",
    "comparisons_json", "evidence_refs_json", "rationale",
)


def digest_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def quoted_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def open_readonly(path: Path) -> sqlite3.Connection:
    # immutable=1 prevents SQLite writing journal or WAL sidecars.
    uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


def audit_sqlite(db_path: Path, schema: dict, tables: list, columns: list,
                 warnings: list[str], candidate_index: dict[str, list]) -> None:
    try:
        with closing(open_readonly(db_path)) as con:
            integrity = con.execute("PRAGMA quick_check").fetchone()[0]
            if integrity != "ok":
                warnings.append(f"{db_path.name}: quick_check={integrity}")
            objects = con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            schema[db_path.name] = {"quick_check": integrity, "tables": {}}
            for (name,) in objects:
                q = quoted_identifier(name)
                info = con.execute(f"PRAGMA table_info({q})").fetchall()
                fk = con.execute(f"PRAGMA foreign_key_list({q})").fetchall()
                count = con.execute(f"SELECT COUNT(*) FROM {q}").fetchone()[0]
                schema[db_path.name]["tables"][name] = {
                    "row_count": count,
                    "columns": [{"name": x[1], "declared_type": x[2], "not_null": bool(x[3]),
                                 "default": x[4], "pk_position": x[5]} for x in info],
                    "foreign_keys": [{"from": x[3], "to": x[4], "target_table": x[2]} for x in fk],
                }
                duplicated = None
                # GROUP BY all values is expensive for large/wide records; only small tables.
                if 0 < count <= 10000 and len(info) <= 20:
                    all_fields = ", ".join(quoted_identifier(x[1]) for x in info)
                    try:
                        duplicated = con.execute(
                            f"SELECT COALESCE(SUM(n-1),0) FROM "
                            f"(SELECT COUNT(*) n FROM {q} GROUP BY {all_fields} HAVING n>1)"
                        ).fetchone()[0]
                    except sqlite3.Error as exc:
                        warnings.append(f"{db_path.name}/{name}: duplicate check skipped: {exc}")
                tables.append({"database": db_path.name, "table": name, "rows": count,
                               "columns": len(info), "duplicate_rows": duplicated,
                               "quick_check": integrity})
                for x in info:
                    col = x[1]
                    qc = quoted_identifier(col)
                    nulls, distinct = con.execute(
                        f"SELECT SUM(CASE WHEN {qc} IS NULL THEN 1 ELSE 0 END), "
                        f"COUNT(DISTINCT {qc}) FROM {q}"
                    ).fetchone()
                    columns.append({"database": db_path.name, "table": name,
                                    "column": col, "type": x[2], "rows": count,
                                    "null_count": nulls or 0, "distinct_count": distinct})
                    if col.lower().endswith("_id") or col.lower() in ("as_of", "available_at", "reported_at"):
                        candidate_index.setdefault(col.lower(), []).append({
                            "database": db_path.name, "table": name, "column": col,
                            "unique": bool(count and distinct == count and not nulls),
                            "nonnull_count": count - (nulls or 0),
                        })
    except sqlite3.Error as exc:
        warnings.append(f"{db_path.name}: unable to inspect SQLite: {exc}")
        schema[db_path.name] = {"error": str(exc)}


def profile_csv(path: Path, warnings: list[str]) -> tuple[dict, set[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        count = 0
        nulls = Counter()
        distinct: dict[str, set[str]] = {col: set() for col in fields}
        case_ids: set[str] = set()
        duplicates = 0
        for row in reader:
            count += 1
            for col in fields:
                value = (row.get(col) or "").strip()
                if not value:
                    nulls[col] += 1
                else:
                    distinct[col].add(value)
            if "case_id" in fields:
                case = (row.get("case_id") or "").strip()
                if case in case_ids:
                    duplicates += 1
                case_ids.add(case)
        if duplicates:
            warnings.append(f"{path.name}: {duplicates} duplicate case_id values")
        return ({
            "file": path.name, "rows": count, "columns": fields,
            "null_counts": dict(nulls),
            "distinct_counts": {key: len(values) for key, values in distinct.items()},
            "duplicate_case_ids": duplicates,
        }, case_ids)


def run_audit(dataset: Path, output: Path) -> dict:
    dataset = dataset.resolve()
    output = output.resolve()
    if not dataset.is_dir():
        raise FileNotFoundError(f"Dataset directory not found: {dataset}")
    if output == dataset or dataset in output.parents:
        raise ValueError("Output directory must be outside the source dataset.")
    output.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []
    missing = [name for name in DB_NAMES + CSV_NAMES if not (dataset / name).is_file()]
    warnings.extend(f"Missing expected source: {name}" for name in missing)
    inventory = []
    for path in sorted(dataset.rglob("*")):
        if path.is_file():
            inventory.append({"path": path.relative_to(dataset).as_posix(),
                              "bytes": path.stat().st_size, "sha256": digest_file(path),
                              "extension": path.suffix.lower()})
    schema: dict = {}
    table_rows: list[dict] = []
    column_rows: list[dict] = []
    candidates: dict[str, list] = {}
    for name in DB_NAMES:
        path = dataset / name
        if path.is_file():
            audit_sqlite(path, schema, table_rows, column_rows, warnings, candidates)
    profiles = []
    ids: dict[str, set[str]] = {}
    for name in CSV_NAMES:
        if (dataset / name).is_file():
            try:
                result, case_ids = profile_csv(dataset / name, warnings)
                profiles.append(result)
                ids[name] = case_ids
            except (csv.Error, UnicodeError) as exc:
                warnings.append(f"{name}: unable to read CSV: {exc}")
    source_template = next((p for p in profiles if p["file"] == "output.csv"), None)
    if source_template and source_template["columns"] != list(OUTPUT_COLUMNS):
        warnings.append("output.csv template does not match published column order")
    sample = ids.get("sample_marketing_requests.csv")
    example = ids.get("sample_output.csv")
    if sample is not None and example is not None and sample != example:
        warnings.append("Sample request case_ids do not match sample output case_ids")
    scored = next((p for p in profiles if p["file"] == "marketing_requests.csv"), None)
    if scored and scored["rows"] != 500:
        warnings.append(f"Expected 500 scored requests; found {scored['rows']}")
    relationships = {
        "note": "These are only shared-name candidates. No relationship is confirmed without testing values, cardinality, scope and meaning.",
        "matching_columns": {key: group for key, group in candidates.items() if len(group) > 1},
    }
    media = [row for row in inventory if row["path"].startswith("media/")]
    write_csv(output / "dataset_inventory.csv", inventory, ["path", "bytes", "sha256", "extension"])
    write_json(output / "database_schema.json", schema)
    write_csv(output / "table_statistics.csv", table_rows,
              ["database", "table", "rows", "columns", "duplicate_rows", "quick_check"])
    write_csv(output / "column_profiles.csv", column_rows,
              ["database", "table", "column", "type", "rows", "null_count", "distinct_count"])
    write_json(output / "csv_profiles.json", profiles)
    write_csv(output / "csv_profiles.csv",
              [{"file": p["file"], "rows": p["rows"], "column_count": len(p["columns"]),
                "duplicate_case_ids": p["duplicate_case_ids"]} for p in profiles],
              ["file", "rows", "column_count", "duplicate_case_ids"])
    write_json(output / "candidate_relationships.json", relationships)
    write_csv(output / "media_inventory.csv", media, ["path", "bytes", "sha256", "extension"])
    status = {"source": str(dataset), "generated_at_utc": datetime.now(timezone.utc).isoformat(),
              "expected_files_missing": missing, "database_count": len(schema),
              "table_count": len(table_rows), "source_file_count": len(inventory),
              "warnings": warnings,
              "phase_1_passed": not missing and not warnings}
    write_json(output / "data_quality_report.json", status)
    summary = [
        "# AdMetrics Phase 1 — Dataset Audit", "",
        f"- Source SQLite databases inspected: **{len(schema)}** / {len(DB_NAMES)}",
        f"- Discovered database tables: **{len(table_rows)}**",
        f"- Inventoried source files: **{len(inventory)}**",
        f"- Source files missing: **{len(missing)}**",
        f"- Warnings: **{len(warnings)}**",
        f"- Initial validation: **{'PASS' if status['phase_1_passed'] else 'REVIEW REQUIRED'}**", "",
        "## Tables", "",
        "| Database | Table | Rows | Duplicate rows |",
        "|---|---|---:|---:|",
    ]
    for row in table_rows:
        summary.append(f"| {row['database']} | {row['table']} | {row['rows']} | {row['duplicate_rows'] if row['duplicate_rows'] is not None else 'not assessed'} |")
    summary += ["", "## Warnings", ""]
    summary += ["- " + w for w in warnings] if warnings else ["None."]
    summary += ["", "## Next validation gate", "",
                "Verify candidate joins by actual key values, cardinalities, reporting grain and publication timestamps.",
                "Do not use shared-name column matches as production joins.",
                "The audit does not certify allocation decisions or predictive model feasibility."]
    (output / "dataset_audit.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    return status


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True, help="Official challenge dataset directory")
    parser.add_argument("--output", type=Path, default=Path("artifacts/audit"))
    args = parser.parse_args()
    status = run_audit(args.dataset, args.output)
    print(json.dumps({"passed": status["phase_1_passed"], "table_count": status["table_count"],
                      "source_file_count": status["source_file_count"], "warnings": status["warnings"]}, indent=2))
    if not status["phase_1_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
