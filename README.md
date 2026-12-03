# 📊 Retail Data Pipeline & BI Dashboard

![CI](https://github.com/vinnu584/retail-data-pipeline/actions/workflows/ci.yml/badge.svg) ![Python](https://img.shields.io/badge/python-3.11-blue) ![DuckDB](https://img.shields.io/badge/DuckDB-SQL-FFF000) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

An end-to-end **ELT pipeline** that turns 541,909 raw e-commerce transactions into a tested **star-schema data warehouse**, then serves business KPIs, customer segments and cohort retention in an interactive **BI dashboard**.

![Dashboard](reports/figures/dashboard.png)

## Business questions

1. How are revenue, orders and customers developing month by month?
2. Which customers drive revenue, and which are at risk of leaving?
3. Do new customers come back? How does retention differ by cohort?

## Architecture

```
 raw CSV ──► raw.transactions ──► staging.stg_transactions ──► marts (star schema) ──────────► dashboard
 (541,909     loaded as text,       typed, trimmed, flagged:       fact_sales  ── dim_date        (Streamlit)
  lines)      untouched             cancellations, returns,          │         ── dim_product
                                    non-products, zero prices        │         ── dim_customer
                                                                      ▼
                                                    mart_monthly_kpis · mart_rfm · mart_cohort_retention
                                                                      │
                                                    9 data quality tests (must all pass) ──► pipeline_report.json
```

| Layer | Models | Purpose |
|---|---|---|
| **Raw** | `raw.transactions` | Exact copy of the source with a load timestamp, so any model can be rebuilt |
| **Staging** | `stg_transactions` | Types, cleaning, business flags. Nothing is deleted, so exclusions stay auditable |
| **Marts: core** | `fact_sales`, `dim_date`, `dim_product`, `dim_customer` | Star schema at invoice-line grain |
| **Marts: analytics** | `mart_monthly_kpis`, `mart_rfm`, `mart_cohort_retention` | Ready-to-use tables for BI |
| **Tests** | `sql/tests/*.sql` | Not-null, uniqueness, foreign keys, no cancellations in the fact table, revenue reconciliation, value ranges |

All transformations are plain SQL files (`sql/`), run in dependency order by `pipeline/run.py`. It's the same pattern as dbt, without the framework.

## Data quality and lineage

Of 541,909 raw lines, **527,758 valid sales lines** reach `fact_sales`. Every exclusion is counted in [`reports/pipeline_report.json`](reports/pipeline_report.json):

| Excluded | Lines | Reason |
|---|---|---|
| Cancellations (invoice prefix `C`) | 9,288 | Order was reversed |
| Non-product codes | 2,366 | Postage, bank charges, fees, manual adjustments |
| Negative-quantity adjustments | 1,336 | Stock corrections without a cancellation invoice |
| Zero or negative price | 1,161 | Free samples and data errors |

25% of lines (135,080) have no customer ID (guest checkouts). They're **kept** for revenue KPIs (14.7% of revenue), but excluded from customer-level analyses.

## Key insights

**£10.27M revenue · 19,773 orders · 4,334 registered customers · £519 average order value**

![Monthly revenue](reports/figures/monthly_revenue.png)

- **Strong Q4 seasonality:** revenue climbs from about £0.7M a month in the summer to **£1.46M in November 2011**, driven by Christmas gift demand. Stock and staffing plans should ramp up from September.
- **The UK is 85% of revenue** (£8.75M). The Netherlands, Ireland and Germany follow far behind, so international growth is an open opportunity.

![RFM segments](reports/figures/rfm_segments.png)

- **Revenue is highly concentrated:** "Champions" (26% of customers) generate **66% of revenue**. Losing a few of them hurts far more than losing many occasional buyers.
- **657 "At Risk" customers** used to buy often but haven't ordered for about 5 months. They represent £0.82M in historical revenue and are the natural target for a win-back campaign.
- **35% of customers ordered only once.**

![Cohort retention](reports/figures/cohort_retention.png)

- Typically **about 20% of a cohort buys again in month 1**, and retention then stays at roughly 20–30% per month. The business has a loyal core of repeat (often wholesale) buyers.
- The December 2010 cohort looks unusually strong (35–50%) because the data starts then: it includes long-standing customers who joined *before* December 2010 (left-censoring). The last value in each row is low because December 2011 only covers 9 days. Both are data artefacts, not real behaviour, and are easy to misread without knowing how the data was collected.

## Project structure

```
├── pipeline/
│   ├── ingest.py     # download + load raw CSV into DuckDB
│   ├── run.py        # build models in dependency order, run tests, write report
│   └── figures.py    # README charts from the marts
├── sql/
│   ├── staging/      # stg_transactions.sql
│   ├── marts/        # fact + dimensions + analytics marts
│   └── tests/        # 9 data quality tests (each returns violating rows)
├── app/dashboard.py  # Streamlit BI dashboard (country filter, KPIs, RFM, cohorts)
├── tests/            # pytest: end-to-end pipeline on a hand-made sample
└── reports/          # pipeline_report.json + figures
```

## Run it

```bash
pip install -r requirements.txt
python pipeline/run.py             # downloads data (~45 MB), builds warehouse/retail.duckdb in ~2 s
streamlit run app/dashboard.py     # http://localhost:8501
python pipeline/figures.py         # regenerate README charts
pytest
```

The warehouse is a single DuckDB file. You can query it directly:

```sql
SELECT segment, count(*) AS customers, round(sum(monetary)) AS revenue
FROM marts.mart_rfm GROUP BY segment ORDER BY revenue DESC;
```

## What I learned

- **Separate layers, keep raw data immutable.** Flagging instead of deleting in staging makes every number explainable ("why is revenue lower than the raw sum?").
- **Test data like code.** Foreign-key and reconciliation tests caught join and filter mistakes during development that would otherwise have silently changed KPIs.
- **Grain decides everything.** Defining `fact_sales` at invoice-line grain first made every later mart a simple aggregation.
- **Know your data's history.** The cohort chart taught me about left-censoring: without that context, the strongest-looking cohort would lead to the wrong conclusion.

## Known limitation

Cancellation lines are excluded, but the original invoices they reverse remain in `fact_sales`. For example, a single order of 80,995 units (£168k) on 9 Dec 2011 was cancelled minutes later. Revenue here is therefore **gross revenue before cancellations**. Netting each cancellation against its original line would be the next refinement, and I kept the simpler definition explicit rather than hidden.

## Next steps

- Incremental loads (only new invoices) and orchestration with Airflow or Dagster
- Migrate the SQL models to dbt for documentation and lineage graphs
- Publish the marts to Power BI via the DuckDB ODBC driver

## Licence

MIT. See [`LICENSE`](LICENSE). Data: UCI Online Retail (CC BY 4.0); see [`data/README.md`](data/README.md).

---

**Vinay Kumar Dachepalli** · M.Sc. Data Science & Business Intelligence, ISM Munich · [LinkedIn](https://linkedin.com/in/vinay-kumar-dachepalli-653278287)
