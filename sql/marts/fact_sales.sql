-- Fact table at invoice-line grain: valid product sales only.
-- Excluded (and counted in the pipeline report): cancellations, returns, non-product codes, zero prices.
CREATE OR REPLACE TABLE marts.fact_sales AS
SELECT
    row_number() OVER (ORDER BY invoiced_at, invoice_no, stock_code) AS sales_line_id,
    invoice_no,
    CAST(strftime(invoiced_at, '%Y%m%d') AS INTEGER)  AS date_key,
    invoiced_at,
    stock_code                                        AS product_key,
    customer_id                                       AS customer_key,     -- NULL = guest checkout
    country,
    quantity,
    unit_price,
    line_amount                                       AS revenue
FROM staging.stg_transactions
WHERE NOT is_cancellation AND NOT is_non_product AND quantity > 0 AND unit_price > 0;
