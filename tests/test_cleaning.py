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
            {
                "fecha": "2024-05-01",
                "cliente": "Cliente_004",
                "pais": "Peru",
                "producto": "Webcam",
                "importe": "0",
                "estado": "pagado",
            },
            {
                "fecha": "2024-05-02",
                "cliente": "Cliente_005",
                "pais": "Peru",
                "producto": "Dock",
                "importe": "-10.00",
                "estado": "pagado",
            },
        ]
    )

    cleaned = clean_orders(raw)

    assert len(cleaned) == 2
    assert cleaned.iloc[0]["cliente"] == "Cliente_001"
    assert float(cleaned.iloc[0]["importe"]) == 100.5
    assert cleaned.iloc[1]["cliente"] == "Cliente_004"
    assert float(cleaned.iloc[1]["importe"]) == 0.0
    assert not (cleaned["importe"] < 0).any()
