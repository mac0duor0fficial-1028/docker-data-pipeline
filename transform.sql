-- Drop and rebuild the aggregated summary table cleanly on each pipeline run
DROP TABLE IF EXISTS sales_daily_summary;

CREATE TABLE sales_daily_summary AS
SELECT
    CAST(sale_timestamp AS DATE)                        AS sale_date,
    store_code,
    branch,
    county,
    category,
    COUNT(DISTINCT sale_id)                             AS total_transactions,
    COUNT(DISTINCT NULLIF(customer_id, 'WALK-IN'))      AS registered_customers,
    SUM(quantity::INT)                                  AS total_units_sold,
    ROUND(SUM(discount_kes::NUMERIC), 2)                AS total_discount_kes,
    ROUND(SUM(total_amount_kes::NUMERIC), 2)            AS net_revenue_kes,
    ROUND(AVG(total_amount_kes::NUMERIC), 2)            AS avg_basket_value_kes,
    ROUND(
        SUM(CASE WHEN payment_method = 'M-Pesa' THEN total_amount_kes::NUMERIC ELSE 0 END),
        2
    )                                                   AS mpesa_revenue_kes
FROM sales
WHERE sale_id IS NOT NULL
  AND quantity::INT > 0
  AND total_amount_kes::NUMERIC >= 0
GROUP BY
    CAST(sale_timestamp AS DATE),
    store_code,
    branch,
    county,
    category
ORDER BY
    sale_date DESC,
    net_revenue_kes DESC;

-- Add a composite primary key for fast lookups and data integrity
ALTER TABLE sales_daily_summary
    ADD PRIMARY KEY (sale_date, store_code, category);

