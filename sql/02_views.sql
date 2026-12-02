CREATE SCHEMA IF NOT EXISTS analytics;

CREATE OR REPLACE VIEW analytics.vw_sales_by_month_country AS
SELECT
    DATE_TRUNC('month', fecha)::date AS month,
    pais,
    COUNT(*) AS total_orders,
    ROUND(SUM(importe)::numeric, 2) AS total_sales
FROM analytics.orders
GROUP BY 1, 2
ORDER BY 1, 2;

CREATE OR REPLACE VIEW analytics.vw_top_10_customers AS
SELECT
    cliente,
    COUNT(*) AS total_orders,
    ROUND(SUM(importe)::numeric, 2) AS total_spent
FROM analytics.orders
GROUP BY cliente
ORDER BY total_spent DESC, total_orders DESC, cliente ASC
LIMIT 10;
