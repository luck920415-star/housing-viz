-- 短分析用：各型態、各屋齡組的單價，以及和同區同型態相比的倍數。
-- 最後一季還沒申報齊，所以跳過它，取之前的四季。
WITH complete_quarters AS (
    SELECT DISTINCT sale_quarter
    FROM sale
    ORDER BY sale_quarter DESC
    LIMIT 4 OFFSET 1
),

known AS (
    SELECT
        city,
        home_type,
        unit_price,
        -- 同區、同型態的中位數當作比較基準，排除「老房子剛好在比較貴的區」的影響
        unit_price / MEDIAN(unit_price) OVER (PARTITION BY city, district, home_type) AS ratio,
        CASE
            WHEN age_years < 5 THEN 1
            WHEN age_years < 10 THEN 2
            WHEN age_years < 20 THEN 3
            WHEN age_years < 30 THEN 4
            WHEN age_years < 40 THEN 5
            WHEN age_years < 50 THEN 6
            ELSE 7
        END AS group_order
    FROM sale
    WHERE
        sale_quarter IN (SELECT sale_quarter FROM complete_quarters)
        AND age_years IS NOT NULL
),

group_names (group_order, group_name) AS (
    VALUES
    (1, '未滿 5 年'),
    (2, '5 到 10 年'),
    (3, '10 到 20 年'),
    (4, '20 到 30 年'),
    (5, '30 到 40 年'),
    (6, '40 到 50 年'),
    (7, '50 年以上')
)

SELECT
    city,
    home_type,
    group_order,
    group_name,
    COUNT(*) AS sale_count,
    CASE WHEN COUNT(*) >= 10 THEN ROUND(MEDIAN(unit_price), 1) END AS median_price,
    CASE WHEN COUNT(*) >= 10 THEN ROUND(MEDIAN(ratio), 3) END AS median_ratio
FROM known
INNER JOIN group_names USING (group_order)
GROUP BY city, home_type, group_order, group_name
ORDER BY city, home_type, group_order;
