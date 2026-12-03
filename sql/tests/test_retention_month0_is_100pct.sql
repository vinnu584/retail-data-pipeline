-- By definition every customer is active in their own cohort month.
SELECT * FROM marts.mart_cohort_retention WHERE month_number = 0 AND retention_rate <> 1;
