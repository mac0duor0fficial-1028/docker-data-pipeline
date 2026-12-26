# docker-data-pipeline
Dockerized Python &amp; PostgreSQL ETL pipeline that ingests retail sales CSVs and transforms them into daily summary tables using SQL.

## Architecture & Flow

```text
data/sales.csv (Bind Mount)
       │
       ▼
  [ etl container ]  ──▶  Loads raw data into PostgreSQL (`sales`)
       │
       ▼
  [ transform.sql ]  ──▶  Aggregates daily KPIs into (`sales_daily_summary`)
```

## Project Structure

```text
docker-data-pipeline/
├── data/
│   └── sales.csv          # Source retail sales dataset (KES)
├── etl.py                 # Python extraction, cleaning, and load script
├── transform.sql          # PostgreSQL aggregation query
├── requirements.txt       # Python dependencies (pandas, sqlalchemy, psycopg2-binary)
├── Dockerfile             # Lightweight Python 3.11 ETL image
├── docker-compose.yml     # Multi-container orchestration (ETL + PostgreSQL 16)
├── .env.example           # Template for database and pipeline environment variables
├── .dockerignore          # Excludes local data, cache, and git files from image builds
└── .gitignore             # Excludes local environments, secrets, and artifacts from Git
```

## Prerequisites

* [Docker](https://docs.docker.com/get-docker/) & [Docker Compose](https://docs.docker.com/compose/)

## Quick Start

1. **Clone the repository and enter the project folder:**
   ```bash
   git clone https://github.com/<your-username>/<repo-name>.git
   cd <repo-name>
   ```

2. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```

3. **Place your source CSV inside `data/`:**
   Ensure `data/sales.csv` is present before starting the pipeline.

4. **Build and run the pipeline:**
   ```bash
   docker compose up --build
   ```
   The `etl` container waits for PostgreSQL (`retail_pg`) to pass its healthcheck, loads `sales.csv`, executes `transform.sql`, and exits cleanly while the database remains running.

## Verify Results in PostgreSQL

Query the aggregated summary table directly inside the running PostgreSQL container:

```bash
docker exec -it retail_pg psql -U postgres -d retail_db -c "
SELECT sale_date, branch, category, total_transactions, net_revenue_kes, mpesa_revenue_kes
FROM sales_daily_summary
LIMIT 10;
"
```

## Cleanup

Stop the containers while preserving database storage (`pgdata` volume):

```bash
docker compose down
```

To remove containers **and** reset the database volume:

```bash
docker compose down -v
```
---

This project is open source under the [MIT Licensing](LICENSE)
