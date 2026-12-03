-- Cancelled invoices (prefix C) must never reach the fact table.
SELECT * FROM marts.fact_sales WHERE starts_with(invoice_no, 'C');
