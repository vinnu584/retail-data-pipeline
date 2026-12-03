-- RFM segmentation: Recency, Frequency, Monetary scored 1-5 by quintile, then mapped to segments.
CREATE OR REPLACE TABLE marts.mart_rfm AS
WITH ref AS (SELECT max(invoiced_at)::DATE + 1 AS ref_date FROM marts.fact_sales),
base AS (
    SELECT f.customer_key,
           datediff('day', max(f.invoiced_at)::DATE, any_value(ref.ref_date)) AS recency_days,
           count(DISTINCT f.invoice_no)                                       AS frequency,
           sum(f.revenue)                                                     AS monetary
    FROM marts.fact_sales f, ref
    WHERE f.customer_key IS NOT NULL
    GROUP BY f.customer_key
),
scored AS (
    SELECT *,
           6 - ntile(5) OVER (ORDER BY recency_days, customer_key)  AS r_score,   -- recent = 5; key breaks ties
           ntile(5) OVER (ORDER BY frequency, customer_key)     AS f_score,
           ntile(5) OVER (ORDER BY monetary, customer_key)      AS m_score
    FROM base
)
SELECT customer_key, recency_days, frequency, round(monetary, 2) AS monetary,
       r_score, f_score, m_score,
       CASE
           WHEN r_score >= 4 AND f_score >= 4                  THEN 'Champions'
           WHEN r_score >= 3 AND f_score >= 3                  THEN 'Loyal'
           WHEN r_score >= 4 AND f_score <= 2                  THEN 'New / Promising'
           WHEN r_score <= 2 AND f_score >= 3                  THEN 'At Risk'
           WHEN r_score <= 2 AND f_score <= 2                  THEN 'Hibernating'
           ELSE 'Needs Attention'
       END AS segment
FROM scored;
