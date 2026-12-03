-- Revenue in the monthly KPI mart must equal fact-table revenue (to the cent).
SELECT (SELECT round(sum(revenue), 2) FROM marts.mart_monthly_kpis) AS mart_total,
       (SELECT round(sum(revenue), 2) FROM marts.fact_sales)        AS fact_total
WHERE abs((SELECT sum(revenue) FROM marts.mart_monthly_kpis) - (SELECT sum(revenue) FROM marts.fact_sales)) > 0.01;
