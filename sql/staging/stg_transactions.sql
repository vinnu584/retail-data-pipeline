-- Staging: one row per invoice line, correctly typed, with business flags.
-- Nothing is deleted here; downstream models decide what to exclude.
CREATE OR REPLACE TABLE staging.stg_transactions AS
SELECT
    trim(InvoiceNo)                                         AS invoice_no,
    upper(trim(StockCode))                                  AS stock_code,
    nullif(trim(Description), '')                           AS description,
    CAST(Quantity AS INTEGER)                               AS quantity,
    strptime(InvoiceDate, '%m/%d/%Y %H:%M')                 AS invoiced_at,
    CAST(UnitPrice AS DECIMAL(10, 2))                       AS unit_price,
    CAST(CAST(CustomerID AS DOUBLE) AS INTEGER)             AS customer_id,
    trim(Country)                                           AS country,
    CAST(Quantity AS INTEGER) * CAST(UnitPrice AS DECIMAL(10, 2)) AS line_amount,
    starts_with(trim(InvoiceNo), 'C')                       AS is_cancellation,
    upper(trim(StockCode)) IN ('POST', 'D', 'M', 'DOT', 'BANK CHARGES', 'AMAZONFEE',
                               'CRUK', 'PADS', 'C2', 'S', 'B')
        OR regexp_matches(upper(trim(StockCode)), '^GIFT_')  AS is_non_product
FROM raw.transactions;
