-- Customer dimension: registered customers with their main country and lifetime summary.
CREATE OR REPLACE TABLE marts.dim_customer AS
WITH valid AS (
    SELECT * FROM staging.stg_transactions
    WHERE customer_id IS NOT NULL AND NOT is_cancellation AND NOT is_non_product
      AND quantity > 0 AND unit_price > 0
),
country_rank AS (
    SELECT customer_id, country,
           row_number() OVER (PARTITION BY customer_id ORDER BY count(*) DESC, country) AS rn
    FROM valid GROUP BY customer_id, country
)
SELECT
    v.customer_id                                   AS customer_key,
    c.country,
    min(v.invoiced_at)::DATE                        AS first_purchase,
    max(v.invoiced_at)::DATE                        AS last_purchase,
    strftime(min(v.invoiced_at), '%Y-%m')           AS cohort_month,
    count(DISTINCT v.invoice_no)                    AS lifetime_orders,
    round(sum(v.line_amount), 2)                    AS lifetime_revenue
FROM valid v
JOIN country_rank c ON c.customer_id = v.customer_id AND c.rn = 1
GROUP BY v.customer_id, c.country;
