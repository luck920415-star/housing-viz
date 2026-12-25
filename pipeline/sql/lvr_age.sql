-- 最近四季各型態、各屋齡組的筆數與單價。沒有完工日期的交易不列入。
WITH recent_quarters AS (
    SELECT DISTINCT sale_quarter
    FROM sale
    ORDER BY sale_quarter DESC
    LIMIT 4
),

grouped AS (
    SELECT
        city,
        home_type,
        unit_price,
        -- 每組包含下限、不含上限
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
        sale_quarter IN (SELECT sale_quarter FROM recent_quarters)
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
    -- 視窗函數套在 COUNT 外面，分母是同型態各組的合計
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY city, home_type), 1) AS type_share,
    CASE WHEN COUNT(*) >= 10 THEN ROUND(MEDIAN(unit_price), 1) END AS median_price
FROM grouped
INNER JOIN group_names USING (group_order)
GROUP BY city, home_type, group_order, group_name
ORDER BY city, home_type, group_order;
