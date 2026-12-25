-- 短分析用：各區公寓，屋齡 40 到 50 年與 50 年以上的單價。期間和 lvr_age_relative.sql 相同。
WITH complete_quarters AS (
    SELECT DISTINCT sale_quarter
    FROM sale
    ORDER BY sale_quarter DESC
    LIMIT 4 OFFSET 1
),

apartments AS (
    SELECT
        city,
        district,
        unit_price,
        age_years >= 50 AS is_older
    FROM sale
    WHERE
        sale_quarter IN (SELECT sale_quarter FROM complete_quarters)
        AND home_type = '公寓'
        AND age_years >= 40
),

-- FILTER 只計算符合條件的列，一次把兩組放在同一列，方便相比
compared AS (
    SELECT
        city,
        district,
        COUNT(*) FILTER (WHERE NOT is_older) AS younger_count,
        COUNT(*) FILTER (WHERE is_older) AS older_count,
        MEDIAN(unit_price) FILTER (WHERE NOT is_older) AS younger_price,
        MEDIAN(unit_price) FILTER (WHERE is_older) AS older_price
    FROM apartments
    GROUP BY city, district
)

SELECT
    city,
    district,
    younger_count,
    older_count,
    CASE WHEN younger_count >= 10 THEN ROUND(younger_price, 1) END AS younger_price,
    CASE WHEN older_count >= 10 THEN ROUND(older_price, 1) END AS older_price,
    -- 任一組不到 10 筆就不比較
    CASE
        WHEN younger_count >= 10 AND older_count >= 10
            THEN ROUND((older_price / younger_price - 1) * 100, 1)
    END AS gap_percent
FROM compared
ORDER BY city, district;
