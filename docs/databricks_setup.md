# Databricks setup (Day 2)

## Workspace
- **Edition:** Databricks Free Edition (serverless compute only, Unity Catalog enabled, no DBFS).
- **Catalog:** `workspace` (built in). Each lakehouse layer gets its own schema:

| Schema | Layer | Contents |
|---|---|---|
| `workspace.parla_raw` | Landing | Volume `landing` with the 7 raw Parquet files |
| `workspace.parla_bronze` | Bronze | Raw data as Delta tables, unchanged (Day 3) |
| `workspace.parla_silver` | Silver | Cleaned, typed, enriched tables (Day 4) |
| `workspace.parla_gold` | Gold | dbt marts and KPI tables (Days 5–7) |

## Steps
1. Run `databricks/00_setup.sql` in the SQL Editor to create the schemas and the Volume.
2. Upload the files from `data/raw/` to the Volume:
   **Catalog → workspace → parla_raw → Volumes → landing → Upload to this volume.**
3. Run `databricks/01_check_raw_files.sql` and compare row counts with the generator output.

## Expected row counts

| File | Rows |
|---|---|
| agents | 60 |
| bot_releases | 5 |
| conversations | 117,019 |
| customers | 25,000 |
| intent_labels | 3,000 |
| messages | 903,346 |
| orders | 70,958 |

## Notes
- File path pattern: `/Volumes/workspace/parla_raw/landing/<table>.parquet`
- `read_files()` reads files directly without creating a table, which is useful for checks before loading.
