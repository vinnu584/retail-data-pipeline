"""Run the full ELT pipeline: load raw data, build staging and marts, run data quality tests.

Models run in the order defined in MODELS (a simple, explicit dependency graph). Each data
quality test is a SQL query that returns the rows violating a rule: zero rows = pass.

Usage:
    python pipeline/run.py                      # builds warehouse/retail.duckdb
    python pipeline/run.py --db path/to.duckdb  # custom location
"""

import argparse
import json
import sys
import time
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ingest import load_raw  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"
DEFAULT_DB = ROOT / "warehouse" / "retail.duckdb"

# model -> models it depends on (documented DAG; run order respects it)
MODELS = {
    "staging/stg_transactions": [],
    "marts/dim_date": ["staging/stg_transactions"],
    "marts/dim_product": ["staging/stg_transactions"],
    "marts/dim_customer": ["staging/stg_transactions"],
    "marts/fact_sales": ["staging/stg_transactions"],
    "marts/mart_monthly_kpis": ["marts/fact_sales", "marts/dim_date", "marts/dim_customer"],
    "marts/mart_rfm": ["marts/fact_sales"],
    "marts/mart_cohort_retention": ["marts/fact_sales", "marts/dim_customer"],
}


def build(con: duckdb.DuckDBPyConnection) -> dict:
    con.execute("CREATE SCHEMA IF NOT EXISTS staging")
    con.execute("CREATE SCHEMA IF NOT EXISTS marts")
    done, timings = set(), {}
    for model, deps in MODELS.items():
        missing = [d for d in deps if d not in done]
        if missing:
            raise RuntimeError(f"{model} depends on {missing}, which have not run yet")
        t0 = time.perf_counter()
        con.execute((SQL / f"{model}.sql").read_text())
        rows = con.execute(f"SELECT count(*) FROM {model.replace('/', '.')}").fetchone()[0]
        timings[model] = {"rows": rows, "seconds": round(time.perf_counter() - t0, 2)}
        print(f"  ✓ {model:32s} {rows:>9,} rows  {timings[model]['seconds']:.2f}s")
        done.add(model)
    return timings


def run_tests(con: duckdb.DuckDBPyConnection) -> dict:
    results = {}
    for test in sorted((SQL / "tests").glob("*.sql")):
        failures = len(con.execute(test.read_text()).fetchall())
        results[test.stem] = failures
        print(f"  {'✓ PASS' if failures == 0 else '✗ FAIL'}  {test.stem}" + (f" ({failures} rows)" if failures else ""))
    return results


def exclusion_report(con: duckdb.DuckDBPyConnection) -> dict:
    """How many raw lines were excluded from the fact table, and why."""
    q = """
        SELECT count(*) AS total_lines,
               count(*) FILTER (WHERE is_cancellation)                                         AS cancellations,
               count(*) FILTER (WHERE NOT is_cancellation AND is_non_product)                  AS non_product_codes,
               count(*) FILTER (WHERE NOT is_cancellation AND NOT is_non_product AND quantity <= 0)
                                                                                               AS returns_adjustments,
               count(*) FILTER (WHERE NOT is_cancellation AND NOT is_non_product AND quantity > 0
                                AND unit_price <= 0)                                           AS zero_price,
               count(*) FILTER (WHERE customer_id IS NULL)                                     AS missing_customer_id
        FROM staging.stg_transactions
    """
    cols = [d[0] for d in con.execute(q).description]
    return dict(zip(cols, con.execute(q).fetchone(), strict=True))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(DEFAULT_DB))
    ap.add_argument("--csv", default=None, help="raw CSV (defaults to the downloaded dataset)")
    args = ap.parse_args()
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(args.db)

    print("1/3 Load raw data")
    n = load_raw(con, Path(args.csv) if args.csv else None)
    print(f"  ✓ raw.transactions {n:,} rows")
    print("2/3 Build models")
    timings = build(con)
    print("3/3 Data quality tests")
    tests = run_tests(con)
    report = {"raw_rows": n, "models": timings, "tests": tests, "exclusions": exclusion_report(con)}
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "pipeline_report.json").write_text(json.dumps(report, indent=2, default=str))
    failed = [t for t, f in tests.items() if f]
    con.close()
    if failed:
        sys.exit(f"Data quality tests failed: {failed}")
    print(f"\nWarehouse ready: {args.db} (all {len(tests)} tests passed)")


if __name__ == "__main__":
    main()
