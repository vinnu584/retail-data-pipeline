-- The surrogate key must be unique.
SELECT sales_line_id, count(*) FROM marts.fact_sales GROUP BY 1 HAVING count(*) > 1;
