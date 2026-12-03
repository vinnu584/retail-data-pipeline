-- Product dimension: most frequent description per stock code, plus price statistics.
CREATE OR REPLACE TABLE marts.dim_product AS
WITH valid AS (
    SELECT * FROM staging.stg_transactions
    WHERE NOT is_cancellation AND NOT is_non_product AND quantity > 0 AND unit_price > 0
),
names AS (
    SELECT stock_code, description,
           row_number() OVER (PARTITION BY stock_code ORDER BY count(*) DESC, description) AS rn
    FROM valid WHERE description IS NOT NULL
    GROUP BY stock_code, description
)
SELECT
    v.stock_code                                    AS product_key,
    n.description                                   AS product_name,
    round(median(v.unit_price), 2)                  AS median_unit_price,
    min(v.invoiced_at)::DATE                        AS first_sold,
    max(v.invoiced_at)::DATE                        AS last_sold
FROM valid v
LEFT JOIN names n ON n.stock_code = v.stock_code AND n.rn = 1
GROUP BY v.stock_code, n.description;
