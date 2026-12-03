-- Business KPIs per month (last month is partial: data ends 9 Dec 2011).
CREATE OR REPLACE TABLE marts.mart_monthly_kpis AS
WITH monthly AS (
    SELECT d.year_month,
           sum(f.revenue)                                   AS revenue,
           count(DISTINCT f.invoice_no)                     AS orders,
           count(DISTINCT f.customer_key)                   AS active_customers,
           sum(f.quantity)                                  AS units
    FROM marts.fact_sales f JOIN marts.dim_date d USING (date_key)
    GROUP BY d.year_month
),
new_customers AS (
    SELECT cohort_month AS year_month, count(*) AS new_customers
    FROM marts.dim_customer GROUP BY cohort_month
)
SELECT m.year_month,
       round(m.revenue, 2)                                  AS revenue,
       m.orders,
       round(m.revenue / m.orders, 2)                       AS avg_order_value,
       m.active_customers,
       coalesce(n.new_customers, 0)                         AS new_customers,
       m.units,
       round(100 * (m.revenue / lag(m.revenue) OVER (ORDER BY m.year_month) - 1), 1) AS revenue_mom_pct
FROM monthly m LEFT JOIN new_customers n USING (year_month)
ORDER BY m.year_month;
