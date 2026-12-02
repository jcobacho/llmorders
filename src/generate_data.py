import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path


CLIENTS = [f"Cliente_{i:03d}" for i in range(1, 251)]
COUNTRIES = ["España", "Mexico", "Argentina", "Chile", "Colombia", "Peru", "Portugal"]
PRODUCTS = ["Laptop", "Monitor", "Teclado", "Mouse", "Auriculares", "Webcam", "Dock"]
STATUSES = ["pagado", "pendiente", "cancelado"]
BAD_DATES = ["2024-13-40", "31/02/2024", "2024/99/10", "not_a_date", "2024-0a-10"]


def random_date(start: date, end: date) -> str:
    span = (end - start).days
    return (start + timedelta(days=random.randint(0, span))).strftime("%Y-%m-%d")


def build_clean_orders(rows: int) -> list[dict[str, str]]:
    start = date(2024, 1, 1)
    end = date(2024, 12, 31)
    records: list[dict[str, str]] = []

    for _ in range(rows):
        amount = round(random.uniform(20.0, 2500.0), 2)
        records.append(
            {
                "fecha": random_date(start, end),
                "cliente": random.choice(CLIENTS),
                "pais": random.choice(COUNTRIES),
                "producto": random.choice(PRODUCTS),
                "importe": f"{amount:.2f}",
                "estado": random.choice(STATUSES),
            }
        )

    return records


def inject_errors(records: list[dict[str, str]], duplicate_count: int, bad_date_count: int, empty_amount_count: int) -> list[dict[str, str]]:
    if not records:
        return records

    duplicates = [records[i].copy() for i in random.sample(range(len(records)), k=min(duplicate_count, len(records)))]
    records.extend(duplicates)

    date_indexes = random.sample(range(len(records)), k=min(bad_date_count, len(records)))
    for idx in date_indexes:
        records[idx]["fecha"] = random.choice(BAD_DATES)

    amount_indexes = random.sample(range(len(records)), k=min(empty_amount_count, len(records)))
    for idx in amount_indexes:
        records[idx]["importe"] = ""

    random.shuffle(records)
    return records


def write_csv(records: list[dict[str, str]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["fecha", "cliente", "pais", "producto", "importe", "estado"]
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic orders CSV with intentional data issues.")
    parser.add_argument("--rows", type=int, default=1200, help="Number of clean rows before injecting errors.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    parser.add_argument("--output", type=Path, default=Path("data/orders_raw.csv"), help="Output CSV path.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    random.seed(args.seed)

    clean_records = build_clean_orders(args.rows)
    final_records = inject_errors(clean_records, duplicate_count=80, bad_date_count=60, empty_amount_count=60)
    write_csv(final_records, args.output)

    print(
        "Generated CSV:",
        {
            "path": str(args.output),
            "rows_total": len(final_records),
            "rows_clean_initial": args.rows,
            "duplicates_injected": 80,
            "bad_dates_injected": 60,
            "empty_amounts_injected": 60,
        },
    )


if __name__ == "__main__":
    main()
