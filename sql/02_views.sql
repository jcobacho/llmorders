CREATE OR REPLACE VIEW vw_sales_by_month_country AS
SELECT
    DATE_TRUNC('month', fecha)::DATE AS month,
    pais,
    COUNT(*) AS total_orders,
    ROUND(SUM(importe), 2) AS total_sales
FROM orders
GROUP BY 1, 2
ORDER BY 1, 2;

CREATE OR REPLACE VIEW vw_top_10_customers AS
SELECT
    cliente,
    COUNT(*) AS total_orders,
    ROUND(SUM(importe), 2) AS total_spent
FROM orders
GROUP BY cliente
ORDER BY total_spent DESC, total_orders DESC, cliente ASC
LIMIT 10;
