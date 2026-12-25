# SQL 查詢

這個資料夾的查詢把整理好的 Parquet 彙整成 JSON，用 DuckDB 執行。`vacancy_` 開頭的是空屋之城，`lvr_` 開頭的是實價登錄。

## 空屋之城

先產生 Parquet，再執行查詢與檢查。

```
uv run python -m pipeline.vacancy.build
uv run python -m pipeline.vacancy.export
```

第二個指令會逐一執行 `vacancy_*.sql`，檢查列數、占比加總與捨入方式，通過的才輸出到 `data/processed/vacancy/`，不通過的會說明哪裡不對。

### 可以用的表

查詢裡直接寫表名，不用處理檔案路徑。

| 表 | 一列代表 | 欄位 |
|---|---|---|
| `district` | 一個行政區的一期 | `city`、`district`、`period`、`year`、`half`、`low_use_homes`、`low_use_rate`、`housing_stock` |
| `city` | 全國、臺北市或新北市的一期 | `city`、`period`、`year`、`half`、`low_use_homes`、`low_use_rate`、`housing_stock` |
| `age` | 最新一期的一個屋齡組 | `city`、`group_order`、`group_name`、`low_use_rate`、`housing_stock` |
| `area` | 最新一期的一個面積組 | `city`、`group_order`、`group_name`、`low_use_rate` |

- `period` 的格式是 `114H2`，`half` 是 1（上半年）或 2（下半年）。
- `low_use_rate` 的單位是 %，6.39 代表 6.39%。
- `housing_stock` 是同期的房屋稅籍住宅類數量，也就是比率的分母。

寫法範例，查某一期住宅最多的五個區：

```sql
SELECT district, housing_stock
FROM district
WHERE period = '109H1'
ORDER BY housing_stock DESC
LIMIT 5;
```

### 查詢

輸出的檔名是去掉 `vacancy_` 的名稱，例如 `vacancy_latest.sql` 輸出 `latest.json`。

| 查詢 | 列數 | 內容 |
|---|---|---|
| `vacancy_area.sql` | 15 | 全國與兩市各面積組的比率 |
| `vacancy_latest.sql` | 41 | 最新一期各行政區的宅數、比率、占全市的比例與窗戶數 |
| `vacancy_trend.sql` | 36 | 全國與兩市歷年的比率，以及和前一年同一個半年的差距 |
| `vacancy_age.sql` | 21 | 全國與兩市各屋齡組的比率、估算宅數，以及低度使用住宅與全部住宅的占比 |

欄位定義見 [資料字典](../../docs/data_dictionary.md)。

### 寫法說明

- 最新一期用 `MAX(period)` 找，更新資料時不用改查詢。`period` 的格式固定是三位數年度加 `H1` 或 `H2`，文字的大小順序就是時間順序。
- 占全市的比例用 `SUM(...) OVER (PARTITION BY city)`。用 `GROUP BY` 會把行政區合併成一列，視窗函數可以算出全市加總又保留每一區。
- 和前一年相比用 `LAG(...) OVER (PARTITION BY city, half ORDER BY year)`。分組裡要有 `half`，少了它，上一列會變成同一年的另一個半年，用電季節不同，不能比。第一年沒有前一年，結果是空值。
- 屋齡別先用 `WITH` 算出還沒四捨五入的估算宅數，再算占比，避免先捨入造成的誤差。

## 實價登錄

```
uv run python -m pipeline.lvr.build
uv run python -m pipeline.lvr.export
```

第二個指令執行 `lvr_*.sql`，再用 pandas 從逐筆資料重算一次來核對，兩種寫法的結果相同才輸出到 `data/processed/lvr/`。

可以用的表只有 `sale`，一列代表一筆清理後的交易，欄位見 [資料字典](../../docs/data_dictionary.md) 的「只留在本機的逐筆資料」。

| 查詢 | 列數 | 回答的問題 |
|---|---|---|
| `lvr_quarterly.sql` | 104 | 全市各季的單價與筆數怎麼變 |
| `lvr_district.sql` | 12 | 最近四季哪個行政區單價高，和前四季比變多少 |
| `lvr_district_quarter.sql` | 936 | 每個行政區、每種型態各季的單價 |
| `lvr_age.sql` | 19 | 不同屋齡的單價差多少 |
| `lvr_addition.sql` | 12 | 有增建的交易占多少，單價和沒有增建的差多少 |
| `lvr_filing_lag.sql` | 26 | 最近一季的交易申報齊了沒有 |

### lvr_quarterly.sql

1. `GROUPING SETS` 在一次掃描裡算出兩種分組，一種分型態，一種不分型態。全市的中位數一定要從逐筆交易算，把三種型態的中位數平均起來會得到錯的數字。
2. 不分型態的那一組，`home_type` 是空值，用 `COALESCE` 補成「全部」。
3. `LAG(median_price, 4)` 取往前四列的值。每一季都有資料，所以往前四列就是去年同一季，可以避開季節差異。變化率用還沒四捨五入的中位數算。
4. `MAX(sale_quarter) OVER ()` 是整張表最後一季，等於它的列標記為還沒申報齊。

### lvr_district.sql

1. `quarter_order` 用 `ROW_NUMBER` 把季別由新到舊編號，更新資料後不用改日期。
2. `recent` 只留最近八季，並標記是最近四季還是前四季。
3. `by_district` 用 `FILTER (WHERE ...)`，在同一次 `GROUP BY` 分別算兩段期間，不用寫兩個子查詢再合併。
4. `by_city` 從逐筆交易算全市中位數，再算每一區和全市的差距。
5. `new_share` 是未滿 5 年的比例。`AVG` 會略過空值，所以沒有完工日期的交易不在分母裡。單價上漲時要對照這個比例，才不會把新屋變多當成漲價。
6. `RANK()` 依單價由高到低排名，同分的排名相同。

### lvr_district_quarter.sql

1. `grid` 用 `CROSS JOIN` 列出行政區、型態、季別的所有組合。
2. `prices` 算實際有成交的組合。
3. 用 `LEFT JOIN` 接起來，沒有成交的組合筆數補 0，折線圖才不會漏掉那一季。
4. 少於 10 筆的組別不輸出中位數，因為少數幾筆就能決定結果。

### lvr_age.sql

1. 子查詢用 `DISTINCT`、`ORDER BY`、`LIMIT 4` 取最近四季。
2. `CASE WHEN` 由小到大判斷，先符合的先決定，所以每組只要寫上限。
3. `group_names` 是用 `VALUES` 寫的小對照表，把組別編號接回名稱，排序也用編號，不會被中文字的順序影響。
4. `SUM(COUNT(*)) OVER (...)` 是先分組計數，再用視窗函數把同型態的筆數加起來當分母。

### lvr_age_relative.sql

短分析「老房子每坪一定比較便宜嗎？」的第一張圖。

1. `complete_quarters` 用 `LIMIT 4 OFFSET 1` 跳過最後一季，因為那一季還沒申報齊。
2. `MEDIAN(unit_price) OVER (PARTITION BY city, district, home_type)` 把同區同型態的中位數放到每一筆交易旁邊，逐筆相除得到 `ratio`。視窗函數不會像 `GROUP BY` 那樣把列合併，所以一個子查詢就能完成。
3. 最後同時輸出單價中位數與 `ratio` 的中位數。如果老公寓剛好集中在比較貴的區，前者會偏高，後者不受影響。兩個數字一起看，才知道差距有多少來自行政區。
4. 只控制了行政區與型態，樓層、坪數、土地持分與屋況都沒有控制。

### lvr_age_district.sql

短分析的第二張圖，在每一區裡面比較兩個屋齡組的公寓。

1. `is_older` 是布林值，`FILTER (WHERE is_older)` 與 `FILTER (WHERE NOT is_older)` 在同一列算出兩組。
2. 只選公寓，因為屋齡 50 年以上的交易約九成是公寓。
3. 少於 10 筆的組別不輸出單價，差距也留空值。

### lvr_addition.sql

1. `classified` 只取 109 年第 3 季以後，因為之前的備註沒有寫增建種類。
2. `baseline` 是比較基準，取同區、同型態、同年而且沒有任何增建的單價中位數，並用 `HAVING` 排除少於 10 筆的組別。直接比較有增建與沒有增建的平均，會混入行政區與年份的差異。
3. `additions` 用 `UNION ALL` 把四種增建各取一次。一筆交易可能同時有好幾種，用 `CASE WHEN` 只會被分到其中一種。
4. 每一筆先除以自己的基準，再取中位數。結果只說明兩組差多少，屋齡、樓層等條件沒有控制，不能解讀成增建的影響。

### lvr_filing_lag.sql

1. 季別是文字，不能直接相減，所以先換算成連續的季數。
2. `observed_lag` 是手上最新的季檔距離那一季有幾季。最後一季只有 1，代表還看不到後兩季的季檔。
3. `AVG(CAST(條件 AS INTEGER))` 是符合條件的比例。
4. 還看不到的季檔用空值表示。寫成 0 會被誤讀成沒有延後申報的交易。
