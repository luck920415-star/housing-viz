-- 最新一期各面積組的低度使用比率。
-- 官方只公布比率，坪數分組又和房屋稅籍資料對不起來，所以不估算宅數。
SELECT
    city,
    group_order,
    group_name,
    low_use_rate
FROM area
ORDER BY city, group_order;
