-- Parla · Day 2 · Check the uploaded files
-- Run after uploading the 7 Parquet files to /Volumes/workspace/parla_raw/landing/

-- 1. Are all 7 files there?
LIST '/Volumes/workspace/parla_raw/landing/';

-- 2. Row counts straight from the files (no tables yet)
SELECT 'customers'     AS file, COUNT(*) AS row_count FROM read_files('/Volumes/workspace/parla_raw/landing/customers.parquet')
UNION ALL SELECT 'orders',        COUNT(*) FROM read_files('/Volumes/workspace/parla_raw/landing/orders.parquet')
UNION ALL SELECT 'conversations', COUNT(*) FROM read_files('/Volumes/workspace/parla_raw/landing/conversations.parquet')
UNION ALL SELECT 'messages',      COUNT(*) FROM read_files('/Volumes/workspace/parla_raw/landing/messages.parquet')
UNION ALL SELECT 'intent_labels', COUNT(*) FROM read_files('/Volumes/workspace/parla_raw/landing/intent_labels.parquet')
UNION ALL SELECT 'agents',        COUNT(*) FROM read_files('/Volumes/workspace/parla_raw/landing/agents.parquet')
UNION ALL SELECT 'bot_releases',  COUNT(*) FROM read_files('/Volumes/workspace/parla_raw/landing/bot_releases.parquet')
ORDER BY file;

-- 3. A first look at the conversations: date range, markets, outcomes
SELECT
  MIN(started_at)                                     AS first_conversation,
  MAX(started_at)                                     AS last_conversation,
  COUNT(DISTINCT customer_id)                         AS customers_contacting,
  ROUND(AVG(CASE WHEN bot_marked_resolved THEN 1 ELSE 0 END), 3)          AS reported_containment,
  ROUND(AVG(CASE WHEN outcome = 'bot_resolved' THEN 1 ELSE 0 END), 3)     AS bot_resolved_share,
  ROUND(AVG(CASE WHEN outcome = 'escalated' THEN 1 ELSE 0 END), 3)        AS escalation_rate
FROM read_files('/Volumes/workspace/parla_raw/landing/conversations.parquet');

-- 4. Schema check: column names and types Databricks inferred
DESCRIBE QUERY SELECT * FROM read_files('/Volumes/workspace/parla_raw/landing/conversations.parquet');
