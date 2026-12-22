# dbt setup (Day 5)

dbt Core with the `dbt-databricks` adapter runs in the Codespace and builds models in Databricks
through the **Serverless Starter Warehouse**.

## Layout

```
dbt/
├── dbt_project.yml          # project config; staging -> parla_staging (views), marts -> parla_gold (tables)
├── profiles.yml             # connection, read from environment variables (no secrets in git)
├── macros/generate_schema_name.sql
└── models/staging/          # 7 stg_ views over workspace.parla_silver + 31 tests
```

## Connection (once per Codespace)
1. Databricks → **SQL Warehouses** → *Serverless Starter Warehouse* → **Connection details**: copy *Server hostname* and *HTTP path*.
2. Databricks → your profile icon → **Settings → Developer → Access tokens → Generate new token** (lifetime 90 days). Copy it.
3. In the repo root: `cp .env.example .env`, paste the three values into `.env`.
4. Load them: `set -a && source .env && set +a`.

## Commands (from the `dbt/` folder)

| Command | What it does |
|---|---|
| `dbt debug` | Checks the connection |
| `dbt run --select staging` | Builds the 7 staging views in `workspace.parla_staging` |
| `dbt test --select staging` | Runs the 31 tests |
| `dbt build --select staging` | Run and test together |
| `dbt docs generate` | Builds the documentation site |

## Tests on staging (31)
Unique and not-null keys on every model; accepted values for market, channel, outcome, predicted intent, sender and CSAT;
relationships from conversations to customers and agents, and from messages and intent labels to conversations.
