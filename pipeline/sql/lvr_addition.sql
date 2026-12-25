-- 各種增建的比例，以及和同區、同型態、同年、沒有增建的交易相比，單價差多少。
WITH classified AS (
    -- 109 年第 3 季以前的備註沒有寫增建種類，不列入
    SELECT *
    FROM sale
    WHERE sale_quarter >= '109Q3'
),

-- 比較的基準：同區、同型態、同年，備註沒有任何增建的中位數
baseline AS (
    SELECT city, district, home_type, sale_year, MEDIAN(unit_price) AS base_price
    FROM classified
    WHERE NOT has_addition
    GROUP BY city, district, home_type, sale_year
    HAVING COUNT(*) >= 10
),

type_totals AS (
    SELECT city, home_type, COUNT(*) AS type_count
    FROM classified
    GROUP BY city, home_type
),

-- 一筆交易可能同時有好幾種增建，所以每一種各取一次再接起來
additions AS (
    SELECT 1 AS group_order, '陽台外推' AS addition, * FROM classified WHERE has_balcony_addition
    UNION ALL
    SELECT 2, '夾層', * FROM classified WHERE has_mezzanine
    UNION ALL
    SELECT 3, '頂樓加蓋', * FROM classified WHERE has_rooftop_addition
    UNION ALL
    SELECT 4, '其他增建', * FROM classified WHERE has_other_addition
)

SELECT
    additions.city,
    additions.home_type,
    group_order,
    addition,
    COUNT(*) AS sale_count,
    ROUND(COUNT(*) * 100.0 / ANY_VALUE(type_count), 1) AS type_share,
    -- 先算每一筆和基準的差距，再取中位數。沒有基準的交易不影響中位數
    CASE
        WHEN COUNT(base_price) >= 10
            THEN ROUND(MEDIAN(unit_price / base_price - 1) * 100, 1)
    END AS price_gap,
    COUNT(base_price) AS compared_count
FROM additions
INNER JOIN type_totals USING (city, home_type)
LEFT JOIN baseline USING (city, district, home_type, sale_year)
GROUP BY additions.city, additions.home_type, group_order, addition
ORDER BY additions.city, additions.home_type, group_order;
