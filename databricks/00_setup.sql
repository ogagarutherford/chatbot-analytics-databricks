-- Parla · Day 2 · Databricks setup
-- Run in Databricks: SQL Editor (or a notebook cell with %sql), serverless compute.
-- Uses the built-in `workspace` catalog that every Free Edition account has.

-- One schema per layer of the lakehouse (medallion architecture)
CREATE SCHEMA IF NOT EXISTS workspace.parla_raw     COMMENT 'Parla: landing zone for raw Parquet files (Volume)';
CREATE SCHEMA IF NOT EXISTS workspace.parla_bronze  COMMENT 'Parla: raw data as Delta tables, unchanged';
CREATE SCHEMA IF NOT EXISTS workspace.parla_silver  COMMENT 'Parla: cleaned, typed and enriched tables';
CREATE SCHEMA IF NOT EXISTS workspace.parla_gold    COMMENT 'Parla: dbt marts and KPI tables';

-- A managed Volume to hold the uploaded files
CREATE VOLUME IF NOT EXISTS workspace.parla_raw.landing
  COMMENT 'Synthetic Parla source files (Parquet), uploaded on Day 2';

SHOW SCHEMAS IN workspace LIKE 'parla*';
