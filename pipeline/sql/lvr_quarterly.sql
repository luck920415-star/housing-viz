-- 全市各季的成交筆數與單價，三種型態各一列，另外加一列「全部」。
WITH by_quarter AS (
    SELECT
        city,
        sale_quarter,
        -- GROUPING SETS 的合計列沒有型態，補上名稱
        COALESCE(home_type, '全部') AS home_type,
        COUNT(*) AS sale_count,
        MEDIAN(unit_price) AS median_price,
        QUANTILE_CONT(unit_price, 0.25) AS lower_price,
        QUANTILE_CONT(unit_price, 0.75) AS upper_price
    FROM sale
    -- 一次算出「分型態」與「不分型態」兩種分組
    GROUP BY GROUPING SETS ((city, sale_quarter, home_type), (city, sale_quarter))
)

SELECT
    city,
    sale_quarter,
    home_type,
    sale_count,
    ROUND(median_price, 1) AS median_price,
    ROUND(lower_price, 1) AS lower_price,
    ROUND(upper_price, 1) AS upper_price,
    -- 往前數四季是去年同一季，第一年沒有可以比的，結果是空值
    ROUND(
        (median_price / LAG(median_price, 4) OVER (
            PARTITION BY city, home_type
            ORDER BY sale_quarter
        ) - 1) * 100,
        1
    ) AS yearly_change,
    -- 最後一季還有交易沒申報，筆數會再增加
    sale_quarter = MAX(sale_quarter) OVER () AS is_partial
FROM by_quarter
ORDER BY city, home_type, sale_quarter;
