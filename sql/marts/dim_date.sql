-- Calendar dimension covering the full data range.
CREATE OR REPLACE TABLE marts.dim_date AS
WITH bounds AS (
    SELECT min(invoiced_at)::DATE AS d0, max(invoiced_at)::DATE AS d1 FROM staging.stg_transactions
)
SELECT
    CAST(strftime(d, '%Y%m%d') AS INTEGER)  AS date_key,
    d::DATE                                 AS date,
    year(d)                                 AS year,
    quarter(d)                              AS quarter,
    month(d)                                AS month,
    strftime(d, '%Y-%m')                    AS year_month,
    strftime(d, '%B')                       AS month_name,
    isodow(d)                               AS day_of_week,     -- 1 = Monday
    strftime(d, '%A')                       AS day_name,
    isodow(d) >= 6                          AS is_weekend
FROM bounds, range(d0, d1 + INTERVAL 1 DAY, INTERVAL 1 DAY) AS t(d);
