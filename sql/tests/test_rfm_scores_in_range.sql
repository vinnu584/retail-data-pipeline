-- RFM scores must be between 1 and 5.
SELECT * FROM marts.mart_rfm
WHERE r_score NOT BETWEEN 1 AND 5 OR f_score NOT BETWEEN 1 AND 5 OR m_score NOT BETWEEN 1 AND 5;
