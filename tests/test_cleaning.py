import pandas as pd

from src.clean_load import clean_orders


def test_clean_orders_removes_invalid_rows_and_duplicates() -> None:
    raw = pd.DataFrame(
        [
            {
                "fecha": "2024-03-10",
                "cliente": "Cliente_001",
                "pais": "Espana",
                "producto": "Laptop",
                "importe": "100.50",
                "estado": "pagado",
            },
            {
                "fecha": "2024-03-10",
                "cliente": "Cliente_001",
                "pais": "Espana",
                "producto": "Laptop",
                "importe": "100.50",
                "estado": "pagado",
            },
            {
                "fecha": "31/02/2024",
                "cliente": "Cliente_002",
                "pais": "Mexico",
                "producto": "Mouse",
                "importe": "25.00",
                "estado": "pagado",
            },
            {
                "fecha": "2024-04-01",
                "cliente": "Cliente_003",
                "pais": "Chile",
                "producto": "Monitor",
                "importe": "",
                "estado": "pendiente",
            },
        ]
    )

    cleaned = clean_orders(raw)

    assert len(cleaned) == 1
    assert cleaned.iloc[0]["cliente"] == "Cliente_001"
    assert float(cleaned.iloc[0]["importe"]) == 100.5
