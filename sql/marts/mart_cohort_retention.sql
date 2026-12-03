-- Monthly cohort retention: share of each first-purchase cohort that bought again N months later.
CREATE OR REPLACE TABLE marts.mart_cohort_retention AS
WITH activity AS (
    SELECT DISTINCT f.customer_key, c.cohort_month,
           strftime(f.invoiced_at, '%Y-%m') AS activity_month
    FROM marts.fact_sales f JOIN marts.dim_customer c ON c.customer_key = f.customer_key
),
indexed AS (
    SELECT customer_key, cohort_month,
           datediff('month', strptime(cohort_month, '%Y-%m'), strptime(activity_month, '%Y-%m')) AS month_number
    FROM activity
),
sizes AS (SELECT cohort_month, count(*) AS cohort_size FROM marts.dim_customer GROUP BY cohort_month)
SELECT i.cohort_month, i.month_number, s.cohort_size,
       count(DISTINCT i.customer_key)                                   AS active_customers,
       round(count(DISTINCT i.customer_key) / s.cohort_size, 4)         AS retention_rate
FROM indexed i JOIN sizes s USING (cohort_month)
GROUP BY i.cohort_month, i.month_number, s.cohort_size
ORDER BY i.cohort_month, i.month_number;
