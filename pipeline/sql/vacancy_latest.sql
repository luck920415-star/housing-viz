-- 最新一期 41 個行政區的低度使用狀況、占全市的比例與窗戶數。
WITH latest AS (
    SELECT *
    FROM district
    -- 期別格式固定是 114H2，文字排序就等於時間排序
    WHERE period = (SELECT MAX(period) FROM district)
)

SELECT
    city,
    district,
    period,
    low_use_homes,
    low_use_rate,
    housing_stock,
    -- 分母是全市加總，但每一列仍保留行政區，所以用視窗函數而不是 GROUP BY
    ROUND(low_use_homes * 100.0 / SUM(low_use_homes) OVER (PARTITION BY city), 1) AS city_share,
    -- 一扇窗 100 宅，總窗數與暗窗數分別四捨五入
    CAST(ROUND(housing_stock / 100.0) AS INTEGER) AS windows_total,
    CAST(ROUND(low_use_homes / 100.0) AS INTEGER) AS windows_dark
FROM latest
ORDER BY city, low_use_homes DESC;
