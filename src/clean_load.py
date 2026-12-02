import argparse
from pathlib import Path

import duckdb
import pandas as pd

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


def load_orders_to_duckdb(df: pd.DataFrame, duckdb_path: Path) -> None:
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(duckdb_path))
    try:
        connection.execute("DROP TABLE IF EXISTS orders")
        connection.execute(
            """
            CREATE TABLE orders (
                id BIGINT,
                fecha DATE,
                cliente VARCHAR,
                pais VARCHAR,
                producto VARCHAR,
                importe DOUBLE,
                estado VARCHAR
            )
            """
        )

        load_df = df.copy().reset_index(drop=True)
        load_df.insert(0, "id", load_df.index + 1)
        connection.register("orders_load_df", load_df)
        connection.execute(
            """
            INSERT INTO orders (id, fecha, cliente, pais, producto, importe, estado)
            SELECT id, fecha, cliente, pais, producto, importe, estado
            FROM orders_load_df
            """
        )
        connection.unregister("orders_load_df")
    finally:
        connection.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean raw orders CSV and load data into DuckDB.")
    parser.add_argument("--input", type=Path, default=Path("data/orders_raw.csv"), help="Input CSV path.")
    parser.add_argument("--output", type=Path, default=Path("data/orders_clean.csv"), help="Output cleaned CSV path.")
    parser.add_argument(
        "--duckdb-path",
        type=Path,
        default=Path(settings.duckdb_path),
        help="DuckDB file path where cleaned orders will be stored.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Skip DuckDB load and only write cleaned CSV.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    raw_df = read_orders_csv(args.input)
    cleaned_df = clean_orders(raw_df)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(args.output, index=False)

    if not args.dry_run:
        load_orders_to_duckdb(cleaned_df, args.duckdb_path)

    print(
        "Clean/load completed:",
        {
            "input_rows": len(raw_df),
            "clean_rows": len(cleaned_df),
            "removed_rows": len(raw_df) - len(cleaned_df),
            "output_csv": str(args.output),
            "loaded_to_db": not args.dry_run,
            "duckdb_path": str(args.duckdb_path),
        },
    )


if __name__ == "__main__":
    main()
