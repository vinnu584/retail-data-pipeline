-- Referential integrity: registered customers in the fact table exist in dim_customer.
SELECT f.customer_key FROM marts.fact_sales f
LEFT JOIN marts.dim_customer c ON c.customer_key = f.customer_key
WHERE f.customer_key IS NOT NULL AND c.customer_key IS NULL;
