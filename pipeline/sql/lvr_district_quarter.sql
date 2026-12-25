-- 行政區 × 型態 × 季別的筆數與單價中位數。沒有成交的組合也保留一列，筆數是 0。
WITH quarters AS (SELECT DISTINCT sale_quarter FROM sale),
districts AS (SELECT DISTINCT city, district FROM sale),
home_types AS (SELECT DISTINCT home_type FROM sale),

-- 三張清單的所有組合，畫折線圖時才不會漏掉某一季
grid AS (
    SELECT *
    FROM districts
    CROSS JOIN home_types
    CROSS JOIN quarters
),

prices AS (
    SELECT
        city,
        district,
        home_type,
        sale_quarter,
        COUNT(*) AS sale_count,
        MEDIAN(unit_price) AS median_price
    FROM sale
    GROUP BY city, district, home_type, sale_quarter
)

SELECT
    city,
    district,
    home_type,
    sale_quarter,
    COALESCE(sale_count, 0) AS sale_count,
    -- 筆數太少時中位數不穩定，不公布。門檻和 config.py 的 LVR_MIN_GROUP_SIZE 相同
    CASE WHEN sale_count >= 10 THEN ROUND(median_price, 1) END AS median_price
FROM grid
LEFT JOIN prices USING (city, district, home_type, sale_quarter)
ORDER BY city, district, home_type, sale_quarter;
