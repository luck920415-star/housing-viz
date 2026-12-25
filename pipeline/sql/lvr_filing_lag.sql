-- 每一季的交易，隔了幾季才出現在季檔。用來判斷最近一季申報齊了沒有。
WITH numbered AS (
    SELECT
        city,
        sale_quarter,
        filing_lag,
        -- 把 115Q2 換算成連續的季數，才能相減
        CAST(SUBSTR(sale_quarter, 1, 3) AS INTEGER) * 4
        + CAST(SUBSTR(sale_quarter, 5, 1) AS INTEGER) AS quarter_number
    FROM sale
),

with_latest AS (
    SELECT
        *,
        -- 手上最新的季檔，距離這一季的交易有幾季
        MAX(quarter_number + filing_lag) OVER () - quarter_number AS observed_lag
    FROM numbered
)

SELECT
    city,
    sale_quarter,
    COUNT(*) AS sale_count,
    observed_lag,
    -- 還沒看到的季檔是空值，不能當成 0
    ROUND(AVG(CAST(filing_lag = 0 AS INTEGER)) * 100, 1) AS same_quarter,
    ROUND(AVG(CAST(filing_lag = 1 AS INTEGER)) * 100, 1) AS one_later,
    CASE
        WHEN observed_lag >= 2 THEN ROUND(AVG(CAST(filing_lag = 2 AS INTEGER)) * 100, 1)
    END AS two_later,
    CASE
        WHEN observed_lag >= 3 THEN ROUND(AVG(CAST(filing_lag >= 3 AS INTEGER)) * 100, 1)
    END AS three_or_more_later
FROM with_latest
GROUP BY city, sale_quarter, observed_lag
ORDER BY city, sale_quarter;
