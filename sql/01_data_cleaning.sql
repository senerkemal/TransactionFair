CREATE TABLE stg_transactions AS
WITH deduped_transactions AS (
    SELECT 
        *,
        ROW_NUMBER() OVER(PARTITION BY transaction_id ORDER BY ingestion_time DESC) as rn
    FROM read_csv_auto('data/transactions.csv')
)
SELECT 
    t.transaction_id,
    c.customer_id,
    t.merchant_id,
    CAST(t.event_time AS TIMESTAMP) AS event_time,
    t.transaction_amount,
    t.transaction_status
FROM deduped_transactions t
-- Öksüz işlemleri (orphan records) engellemek için INNER JOIN kullanıyoruz.
INNER JOIN read_csv_auto('data/cards.csv') c 
    ON t.card_id = c.card_id
WHERE 
    t.rn = 1 
    AND t.transaction_amount > 0 
    AND t.transaction_amount IS NOT NULL;