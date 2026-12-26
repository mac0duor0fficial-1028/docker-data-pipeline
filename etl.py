import os
import time
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

# Configuration via environment variables (matches docker-compose.yml defaults)
CSV_PATH = os.getenv("CSV_PATH", "data/sales.csv")
SQL_PATH = os.getenv("SQL_PATH", "transform.sql")

DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "retail_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "postgres")

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


def wait_for_db(engine, retries: int = 10, delay: int = 3) -> None:
    """Wait until PostgreSQL is ready to accept connections."""
    for attempt in range(1, retries + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("Connected to PostgreSQL.")
            return
        except OperationalError:
            print(f"Database not ready (attempt {attempt}/{retries}). Retrying in {delay}s...")
            time.sleep(delay)
    raise RuntimeError("Could not connect to PostgreSQL after multiple retries.")


def extract_and_clean(csv_path: str) -> pd.DataFrame:
    """Read mounted CSV and enforce clean column types before loading."""
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Mounted CSV not found at: {csv_path}")

    df = pd.read_csv(csv_path)
    df["sale_timestamp"] = pd.to_datetime(df["sale_timestamp"])
    df["unit_price_kes"] = pd.to_numeric(df["unit_price_kes"], errors="coerce")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").astype("Int64")
    df["discount_kes"] = pd.to_numeric(df["discount_kes"], errors="coerce").fillna(0.0)
    df["total_amount_kes"] = pd.to_numeric(df["total_amount_kes"], errors="coerce")

    df = df.dropna(subset=["sale_id", "sale_timestamp", "store_code", "quantity", "total_amount_kes"])
    print(f"Extracted {len(df)} clean rows from {csv_path}.")
    return df


def load_to_postgres(df: pd.DataFrame, engine) -> None:
    """Load staged DataFrame into the raw 'sales' table."""
    df.to_sql(
        name="sales",
        con=engine,
        if_exists="replace",
        index=False,
        method="multi",
        chunksize=500,
    )
    print(f"Loaded {len(df)} rows into table 'sales'.")


def run_sql_transformations(sql_path: str, engine) -> None:
    """Execute transform.sql inside a committed PostgreSQL transaction."""
    if not os.path.exists(sql_path):
        raise FileNotFoundError(f"SQL transformation file not found at: {sql_path}")

    with open(sql_path, "r", encoding="utf-8") as f:
        sql_script = f.read()

    # Split statements safely on ';' so psycopg2/SQLAlchemy executes each cleanly
    statements = [stmt.strip() for stmt in sql_script.split(";") if stmt.strip()]

    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))

        row_count = conn.execute(text("SELECT COUNT(*) FROM sales_daily_summary")).scalar()

    print(f"Executed {sql_path} successfully. 'sales_daily_summary' now has {row_count} rows.")


def main() -> None:
    engine = create_engine(DATABASE_URL)
    wait_for_db(engine)

    df = extract_and_clean(CSV_PATH)
    load_to_postgres(df, engine)
    run_sql_transformations(SQL_PATH, engine)


if __name__ == "__main__":
    main()

