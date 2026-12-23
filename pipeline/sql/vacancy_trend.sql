-- 全國與兩市各期的比率，以及和前一年同一個半年相比的變化（百分點）。
-- 上半年與下半年的用電季節不同，所以分組要包含 half，不能直接和上一期比。
SELECT
    city,
    period,
    year,
    half,
    low_use_homes,
    low_use_rate,
    ROUND(
        low_use_rate - LAG(low_use_rate) OVER (PARTITION BY city, half ORDER BY year),
        2
    ) AS rate_change
FROM city
ORDER BY city, year, half;
