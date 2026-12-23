# SQL 查詢

這個資料夾的查詢把整理好的 Parquet 彙整成網站用的 JSON，用 DuckDB 執行。

先產生 Parquet，再執行查詢與檢查。

```
uv run python -m pipeline.vacancy.build
uv run python -m pipeline.vacancy.export
```

第二個指令會逐一執行 `vacancy_*.sql`，檢查列數、占比加總與捨入方式，通過的才輸出到 `data/processed/vacancy/`，不通過的會說明哪裡不對。

## 可以用的表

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

## 查詢

輸出的檔名是去掉 `vacancy_` 的名稱，例如 `vacancy_latest.sql` 輸出 `latest.json`。

| 查詢 | 列數 | 內容 |
|---|---|---|
| `vacancy_area.sql` | 15 | 全國與兩市各面積組的比率 |
| `vacancy_latest.sql` | 41 | 最新一期各行政區的宅數、比率、占全市的比例與窗戶數 |
| `vacancy_trend.sql` | 36 | 全國與兩市歷年的比率，以及和前一年同一個半年的差距 |
| `vacancy_age.sql` | 21 | 全國與兩市各屋齡組的比率、估算宅數，以及低度使用住宅與全部住宅的占比 |

欄位定義見 [資料字典](../../docs/data_dictionary.md)。

## 寫法說明

- 最新一期用 `MAX(period)` 找，更新資料時不用改查詢。`period` 的格式固定是三位數年度加 `H1` 或 `H2`，文字的大小順序就是時間順序。
- 占全市的比例用 `SUM(...) OVER (PARTITION BY city)`。用 `GROUP BY` 會把行政區合併成一列，視窗函數可以算出全市加總又保留每一區。
- 和前一年相比用 `LAG(...) OVER (PARTITION BY city, half ORDER BY year)`。分組裡要有 `half`，少了它，上一列會變成同一年的另一個半年，用電季節不同，不能比。第一年沒有前一年，結果是空值。
- 屋齡別先用 `WITH` 算出還沒四捨五入的估算宅數，再算占比，避免先捨入造成的誤差。
