import pytest

from src.sql_guard import SQLValidationError, validate_orders_filter_sql, validate_read_only_sql


ALLOWED_OBJECTS = {"orders", "vw_sales_by_month_country", "vw_top_10_customers"}


def test_validate_allows_safe_select_query() -> None:
    sql = "SELECT cliente, SUM(importe) FROM orders GROUP BY cliente"
    validated = validate_read_only_sql(sql, allowed_objects=ALLOWED_OBJECTS)
    assert validated == sql


def test_validate_rejects_non_read_only_query() -> None:
    with pytest.raises(SQLValidationError, match="Only SELECT statements are allowed"):
        validate_read_only_sql("DELETE FROM orders", allowed_objects=ALLOWED_OBJECTS)


def test_validate_rejects_disallowed_object() -> None:
    with pytest.raises(SQLValidationError, match="Disallowed table/view referenced"):
        validate_read_only_sql("SELECT * FROM secret_table", allowed_objects=ALLOWED_OBJECTS)


def test_validate_orders_filter_sql_requires_id_from_orders() -> None:
    with pytest.raises(SQLValidationError, match="must return order id"):
        validate_orders_filter_sql(
            "SELECT pais, SUM(importe) FROM orders GROUP BY pais",
            allowed_objects=ALLOWED_OBJECTS,
        )

    validated = validate_orders_filter_sql(
        "SELECT id FROM orders WHERE pais = 'Espana'",
        allowed_objects=ALLOWED_OBJECTS,
    )
    assert validated.lower().startswith("select id")
