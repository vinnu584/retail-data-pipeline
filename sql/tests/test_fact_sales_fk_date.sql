-- Referential integrity: every sale date exists in the calendar.
SELECT f.date_key FROM marts.fact_sales f
LEFT JOIN marts.dim_date d ON d.date_key = f.date_key
WHERE d.date_key IS NULL;
