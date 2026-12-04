"""Streamlit BI dashboard on top of the DuckDB warehouse.

Run:  streamlit run app/dashboard.py   (builds the warehouse on first start if needed)
"""

from pathlib import Path

import altair as alt
import duckdb
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "retail.duckdb"

st.set_page_config(page_title="Retail BI Dashboard", page_icon="📊", layout="wide")


@st.cache_resource
def connect():
    return duckdb.connect(str(DB), read_only=True)


def q(sql: str, params=None):
    return connect().execute(sql, params or []).df()


if not DB.exists():
    # First start (e.g. on Streamlit Community Cloud): build the warehouse once.
    import subprocess
    import sys

    with st.spinner("Building the data warehouse for the first time (downloads ~45 MB, about a minute)..."):
        subprocess.run([sys.executable, str(ROOT / "pipeline" / "run.py")], check=True)

st.title("📊 Online Retail: Sales Performance")
st.caption("UK online gift retailer · Dec 2010 – Dec 2011 · built from a DuckDB star schema")

countries = ["All countries"] + q("SELECT country FROM marts.fact_sales GROUP BY country ORDER BY sum(revenue) DESC")[
    "country"
].tolist()
country = st.sidebar.selectbox("Country", countries)
where, params = ("", []) if country == "All countries" else ("WHERE f.country = ?", [country])

kpi = q(
    f"""SELECT sum(revenue) AS revenue, count(DISTINCT invoice_no) AS orders,
                   count(DISTINCT customer_key) AS customers, sum(quantity) AS units
            FROM marts.fact_sales f {where}""",
    params,
).iloc[0]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Revenue", f"£{kpi.revenue / 1e6:.2f}M")
c2.metric("Orders", f"{kpi.orders:,.0f}")
c3.metric("Avg order value", f"£{kpi.revenue / kpi.orders:,.0f}")
c4.metric("Registered customers", f"{kpi.customers:,.0f}")

left, right = st.columns([3, 2])
with left:
    st.subheader("Monthly revenue")
    monthly = q(
        f"""SELECT d.year_month, sum(f.revenue) AS revenue
                    FROM marts.fact_sales f JOIN marts.dim_date d USING (date_key) {where}
                    GROUP BY 1 ORDER BY 1""",
        params,
    )
    st.altair_chart(
        alt.Chart(monthly)
        .mark_bar(color="#2a6f97")
        .encode(
            x=alt.X("year_month:N", title=None),
            y=alt.Y("revenue:Q", title="Revenue (£)"),
            tooltip=["year_month", alt.Tooltip("revenue:Q", format=",.0f")],
        ),
        use_container_width=True,
    )
    st.caption("December 2011 covers only 1–9 December.")
with right:
    st.subheader("Top 10 products")
    top = q(
        f"""SELECT p.product_name, sum(f.revenue) AS revenue
                FROM marts.fact_sales f JOIN marts.dim_product p USING (product_key) {where}
                GROUP BY 1 ORDER BY 2 DESC LIMIT 10""",
        params,
    )
    st.altair_chart(
        alt.Chart(top)
        .mark_bar(color="#e07a1f")
        .encode(
            y=alt.Y("product_name:N", sort="-x", title=None),
            x=alt.X("revenue:Q", title="Revenue (£)"),
            tooltip=["product_name", alt.Tooltip("revenue:Q", format=",.0f")],
        ),
        use_container_width=True,
    )

left, right = st.columns(2)
with left:
    st.subheader("Customer segments (RFM)")
    rfm = q("""SELECT segment, count(*) AS customers, round(sum(monetary)) AS revenue,
                      round(avg(recency_days)) AS avg_days_since_purchase
               FROM marts.mart_rfm GROUP BY 1 ORDER BY revenue DESC""")
    rfm["revenue_share"] = (rfm["revenue"] / rfm["revenue"].sum()).map("{:.0%}".format)
    st.dataframe(rfm, hide_index=True, use_container_width=True)
with right:
    st.subheader("Retention by cohort")
    coh = q("SELECT cohort_month, month_number, retention_rate FROM marts.mart_cohort_retention")
    st.altair_chart(
        alt.Chart(coh)
        .mark_rect()
        .encode(
            x=alt.X("month_number:O", title="Months since first purchase"),
            y=alt.Y("cohort_month:O", title=None),
            color=alt.Color("retention_rate:Q", scale=alt.Scale(scheme="blues", domain=[0, 0.6]), title="Retention"),
            tooltip=["cohort_month", "month_number", alt.Tooltip("retention_rate:Q", format=".0%")],
        ),
        use_container_width=True,
    )

with st.expander("Data model & quality"):
    st.markdown(
        "**Star schema:** `fact_sales` (527k invoice lines) joined to `dim_date`, `dim_product`, "
        "`dim_customer`; marts for monthly KPIs, RFM and cohort retention. "
        "9 automated data-quality tests run on every pipeline build."
    )
