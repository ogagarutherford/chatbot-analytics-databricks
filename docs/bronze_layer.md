# Bronze layer (Day 3)

Notebook: `databricks/notebooks/02_bronze_load.py` (Databricks source format; import via Workspace → Import).

## What it does
1. Reads each Parquet file from `/Volumes/workspace/parla_raw/landing/` with PySpark.
2. Adds two audit columns: `_source_file` (from Spark's `_metadata.file_path`) and `_ingested_at`.
3. Writes each one as a managed **Delta** table in `workspace.parla_bronze` (overwrite, so re-runs are safe).
4. Runs 11 data-quality checks: unique and non-null keys, referential integrity between tables, valid time ranges and CSAT values. The notebook stops if any check fails.
5. Shows Delta table history and time travel (`versionAsOf`).

## Tables

| Table | Rows | Key |
|---|---|---|
| customers | 25,000 | customer_id |
| orders | 70,958 | order_id |
| conversations | 117,019 | conversation_id |
| messages | 903,346 | conversation_id + message_seq |
| intent_labels | 3,000 | conversation_id |
| agents | 60 | agent_id |
| bot_releases | 5 | bot_version |

## Why bronze stays raw
Bronze is the system of record for what arrived. Cleaning, type fixes and derived fields happen in silver (Day 4),
so any problem can always be traced back to the original data.
