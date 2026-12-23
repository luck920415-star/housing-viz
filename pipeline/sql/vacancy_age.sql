-- 估算最新一期各屋齡組的低度使用宅數，並和該組的住宅占比對照。
-- 官方只公布比率，宅數是「比率 × 同期同屋齡的住宅數」的估算值。
WITH estimated AS (
    SELECT
        city,
        group_order,
        group_name,
        low_use_rate,
        housing_stock,
        housing_stock * low_use_rate / 100 AS homes
    FROM age
)

SELECT
    city,
    group_order,
    group_name,
    low_use_rate,
    CAST(ROUND(homes) AS INTEGER) AS estimated_homes,
    ROUND(homes * 100 / SUM(homes) OVER (PARTITION BY city), 1) AS estimated_share,
    ROUND(housing_stock * 100.0 / SUM(housing_stock) OVER (PARTITION BY city), 1) AS stock_share
FROM estimated
ORDER BY city, group_order;
