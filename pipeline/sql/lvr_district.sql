-- 最近四季各行政區的單價、排名、和全市的差距，以及和前四季相比的變化。
WITH quarter_order AS (
    SELECT
        sale_quarter,
        -- 最新一季是 1，往前遞增
        ROW_NUMBER() OVER (ORDER BY sale_quarter DESC) AS quarters_ago
    FROM (SELECT DISTINCT sale_quarter FROM sale)
),

recent AS (
    SELECT
        sale.*,
        -- 第 1 到 4 季是最近一年，第 5 到 8 季是前一年
        CASE WHEN quarters_ago <= 4 THEN 'latest' ELSE 'previous' END AS time_window
    FROM sale
    INNER JOIN quarter_order USING (sale_quarter)
    WHERE quarters_ago <= 8
),

by_district AS (
    SELECT
        city,
        district,
        -- FILTER 讓同一次 GROUP BY 分別算兩段期間
        MIN(sale_quarter) FILTER (WHERE time_window = 'latest') AS first_quarter,
        MAX(sale_quarter) FILTER (WHERE time_window = 'latest') AS last_quarter,
        COUNT(*) FILTER (WHERE time_window = 'latest') AS sale_count,
        COUNT(*) FILTER (WHERE time_window = 'previous') AS previous_count,
        MEDIAN(unit_price) FILTER (WHERE time_window = 'latest') AS median_price,
        MEDIAN(unit_price) FILTER (WHERE time_window = 'previous') AS previous_price,
        -- 屋齡未滿 5 年的比例，用來判斷單價變化是不是因為新屋變多。屋齡是空值的不計入
        AVG(CAST(age_years < 5 AS INTEGER)) FILTER (WHERE time_window = 'latest') AS new_share,
        AVG(CAST(age_years < 5 AS INTEGER)) FILTER (
            WHERE time_window = 'previous'
        ) AS previous_new_share
    FROM recent
    GROUP BY city, district
),

-- 全市中位數要用逐筆交易算，不能拿各區的中位數再平均
by_city AS (
    SELECT city, MEDIAN(unit_price) AS city_price
    FROM recent
    WHERE time_window = 'latest'
    GROUP BY city
)

SELECT
    city,
    district,
    first_quarter,
    last_quarter,
    sale_count,
    previous_count,
    ROUND(median_price, 1) AS median_price,
    ROUND(previous_price, 1) AS previous_price,
    ROUND((median_price / previous_price - 1) * 100, 1) AS change,
    ROUND((median_price / city_price - 1) * 100, 1) AS gap_from_city,
    ROUND(new_share * 100, 1) AS new_share,
    ROUND(previous_new_share * 100, 1) AS previous_new_share,
    RANK() OVER (PARTITION BY city ORDER BY median_price DESC) AS price_rank
FROM by_district
INNER JOIN by_city USING (city)
ORDER BY city, price_rank;
