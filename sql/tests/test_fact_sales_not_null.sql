-- Every sale must have an invoice, product, date and positive amount.
SELECT * FROM marts.fact_sales
WHERE invoice_no IS NULL OR product_key IS NULL OR date_key IS NULL
   OR quantity <= 0 OR unit_price <= 0 OR revenue <= 0;
