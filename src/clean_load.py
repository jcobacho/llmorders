import argparse
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from src.settings import settings


EXPECTED_COLUMNS = ["fecha", "cliente", "pais", "producto", "importe", "estado"]


def read_orders_csv(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    missing_columns = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns in CSV: {missing_columns}")
    return df[EXPECTED_COLUMNS].copy()


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()

    cleaned["fecha"] = pd.to_datetime(cleaned["fecha"], errors="coerce", utc=False)
    cleaned["importe"] = pd.to_numeric(cleaned["importe"], errors="coerce")

    cleaned = cleaned.dropna(subset=["fecha", "importe", "cliente", "pais", "producto", "estado"])

    cleaned["cliente"] = cleaned["cliente"].astype(str).str.strip()
    cleaned["pais"] = cleaned["pais"].astype(str).str.strip()
    cleaned["producto"] = cleaned["producto"].astype(str).str.strip()
    cleaned["estado"] = cleaned["estado"].astype(str).str.strip().str.lower()

    cleaned = cleaned.drop_duplicates(subset=EXPECTED_COLUMNS, keep="first")

    cleaned["fecha"] = cleaned["fecha"].dt.date
    cleaned["importe"] = cleaned["importe"].round(2)

    return cleaned


def ensure_orders_table(database_url: str) -> None:
    engine = create_engine(database_url)
    create_sql = """
    CREATE SCHEMA IF NOT EXISTS analytics;

    CREATE TABLE IF NOT EXISTS analytics.orders (
        id BIGSERIAL PRIMARY KEY,
        fecha DATE NOT NULL,
        cliente TEXT NOT NULL,
        pais TEXT NOT NULL,
        producto TEXT NOT NULL,
        importe NUMERIC(12,2) NOT NULL,
        estado TEXT NOT NULL
    );
    """
    with engine.begin() as conn:
        conn.execute(text(create_sql))


def load_orders_to_postgres(df: pd.DataFrame, database_url: str) -> None:
    engine = create_engine(database_url)
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE analytics.orders"))

    df.to_sql(
        "orders",
        con=engine,
        schema="analytics",
        if_exists="append",
        index=False,
        method="multi",
        chunksize=500,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean raw orders CSV and load data into PostgreSQL.")
    parser.add_argument("--input", type=Path, default=Path("data/orders_raw.csv"), help="Input CSV path.")
    parser.add_argument("--output", type=Path, default=Path("data/orders_clean.csv"), help="Output cleaned CSV path.")
    parser.add_argument(
        "--database-url",
        type=str,
        default=settings.database_url_writer,
        help="PostgreSQL connection string used by ETL writer user.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Skip database load and only write cleaned CSV.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    raw_df = read_orders_csv(args.input)
    cleaned_df = clean_orders(raw_df)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(args.output, index=False)

    if not args.dry_run:
        ensure_orders_table(args.database_url)
        load_orders_to_postgres(cleaned_df, args.database_url)

    print(
        "Clean/load completed:",
        {
            "input_rows": len(raw_df),
            "clean_rows": len(cleaned_df),
            "removed_rows": len(raw_df) - len(cleaned_df),
            "output_csv": str(args.output),
            "loaded_to_db": not args.dry_run,
        },
    )


if __name__ == "__main__":
    main()
