"""End-to-end pipeline tests on a small hand-made CSV (run with: pytest)."""
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from ingest import load_raw  # noqa: E402
from run import build, exclusion_report, run_tests  # noqa: E402

CSV = """InvoiceNo,StockCode,Description,Quantity,InvoiceDate,UnitPrice,CustomerID,Country
1001,A1,RED MUG,2,12/1/2010 8:26,2.50,17850,United Kingdom
1001,B2,BLUE BOWL,1,12/1/2010 8:26,5.00,17850,United Kingdom
1002,A1,RED MUG,4,1/15/2011 10:00,2.50,12345,Germany
C1003,A1,RED MUG,-2,1/16/2011 11:00,2.50,12345,Germany
1004,POST,POSTAGE,1,1/17/2011 12:00,18.00,12345,Germany
1005,B2,BLUE BOWL,3,2/3/2011 9:30,5.00,,United Kingdom
1006,A1,RED MUG,1,2/10/2011 14:00,0.00,17850,United Kingdom
1007,A1,RED MUG,5,2/20/2011 15:00,2.50,17850,United Kingdom
"""


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    csv = tmp_path_factory.mktemp("data") / "sample.csv"
    csv.write_text(CSV)
    c = duckdb.connect(":memory:")
    load_raw(c, csv)
    build(c)
    yield c
    c.close()


def test_all_data_quality_tests_pass(con):
    assert all(v == 0 for v in run_tests(con).values())


def test_fact_excludes_cancellations_postage_and_zero_price(con):
    invoices = {r[0] for r in con.execute("SELECT invoice_no FROM marts.fact_sales").fetchall()}
    assert invoices == {"1001", "1002", "1005", "1007"}


def test_revenue_is_correct(con):
    total = con.execute("SELECT sum(revenue) FROM marts.fact_sales").fetchone()[0]
    assert float(total) == 2 * 2.5 + 5.0 + 4 * 2.5 + 3 * 5.0 + 5 * 2.5   # 47.5


def test_exclusion_counts(con):
    r = exclusion_report(con)
    assert r["cancellations"] == 1 and r["non_product_codes"] == 1 and r["zero_price"] == 1
    assert r["missing_customer_id"] == 1


def test_guest_orders_kept_but_not_in_customer_dim(con):
    assert con.execute("SELECT count(*) FROM marts.fact_sales WHERE customer_key IS NULL").fetchone()[0] == 1
    assert con.execute("SELECT count(*) FROM marts.dim_customer").fetchone()[0] == 2


def test_cohort_retention(con):
    # customer 17850: first bought Dec 2010, came back Feb 2011 (month 2)
    rows = con.execute("""SELECT month_number, active_customers FROM marts.mart_cohort_retention
                          WHERE cohort_month = '2010-12' ORDER BY month_number""").fetchall()
    assert rows == [(0, 1), (2, 1)]


def test_customer_country_is_most_frequent(con):
    assert con.execute("SELECT country FROM marts.dim_customer WHERE customer_key = 12345").fetchone()[0] == "Germany"
