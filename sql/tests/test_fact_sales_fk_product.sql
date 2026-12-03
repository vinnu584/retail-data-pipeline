-- Referential integrity: every product in the fact table exists in dim_product.
SELECT f.product_key FROM marts.fact_sales f
LEFT JOIN marts.dim_product p ON p.product_key = f.product_key
WHERE p.product_key IS NULL;
