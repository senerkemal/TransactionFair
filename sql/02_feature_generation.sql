CREATE TABLE historical_features AS
SELECT 
    t1.transaction_id,
    t1.customer_id,
    t1.event_time,   
    -- Son 3 saatteki toplam onaylı harcama
    COALESCE(SUM(CASE 
        WHEN t2.transaction_status = 'APPROVED' 
         AND t2.event_time >= t1.event_time - INTERVAL 3 HOUR 
        THEN t2.transaction_amount 
        ELSE 0 
    END), 0) AS sum_approved_3h,
    -- Son 24 saatteki toplam onaylı harcama
    COALESCE(SUM(CASE 
        WHEN t2.transaction_status = 'APPROVED' 
         AND t2.event_time >= t1.event_time - INTERVAL 24 HOUR 
        THEN t2.transaction_amount 
        ELSE 0 
    END), 0) AS sum_approved_24h,  
    -- Son 24 saatteki işlem sayısı
    COUNT(CASE 
        WHEN t2.event_time >= t1.event_time - INTERVAL 24 HOUR 
        THEN t2.transaction_id 
    END) AS count_tx_24h,  
    -- Son 7 gündeki farklı üye işyeri (distinct merchant) sayısı
    COUNT(DISTINCT CASE 
        WHEN t2.event_time >= t1.event_time - INTERVAL 7 DAY 
        THEN t2.merchant_id 
    END) AS count_distinct_merchants_7d,    
    -- Son 1 saatteki reddedilen işlem sayısı
    COUNT(CASE 
        WHEN t2.transaction_status = 'DECLINED' 
         AND t2.event_time >= t1.event_time - INTERVAL 1 HOUR 
        THEN t2.transaction_id 
    END) AS count_declined_1h
FROM stg_transactions t1
LEFT JOIN stg_transactions t2 
    ON t1.customer_id = t2.customer_id 
    AND t2.event_time < t1.event_time 
GROUP BY 
    t1.transaction_id, 
    t1.customer_id, 
    t1.event_time;