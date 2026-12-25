# Tableau 使用說明

用 `data/processed/` 的檔案在 Tableau Public 做儀表板時，可以用哪些檔案、怎麼連接，以及容易弄錯的地方。欄位的完整定義見 [資料字典](data_dictionary.md)。

## 連接資料

Tableau Public 可以直接讀 JSON 與 GeoJSON，不用先轉檔。JSON 在「連線」選 JSON 檔案，GeoJSON 選空間檔案。JSON 會出現選擇結構層級的視窗，這裡的檔案都只有一層，選最上層即可。

做行政區地圖時，把 `vacancy/districts.geojson` 和 `vacancy/latest.json` 用 `city` 與 `district` 兩個欄位關聯。房價的地圖換成 `lvr/district.json`，只有臺北市 12 區。

Tableau Public 只支援擷取資料，不會自動更新。資料檔更新後，要重新整理再發布一次。

## 適合使用的檔案

| 想呈現的內容 | 檔案 | 一列代表 |
|---|---|---|
| 各區低度使用住宅的宅數與比率 | `vacancy/latest.json`、`vacancy/districts.geojson` | 一個行政區，最新一期 |
| 低度使用比率的歷年變化 | `vacancy/trend.json` | 全國或一個市的一期 |
| 屋齡與低度使用 | `vacancy/age.json` | 一個地區的一個屋齡組 |
| 每季成交筆數與單價 | `lvr/quarterly.json` | 一種型態的一季 |
| 各區單價與變化 | `lvr/district.json` | 一個行政區，最近四季 |
| 各區、各型態、每季單價 | `lvr/district_quarter.json` | 一區、一種型態的一季 |
| 屋齡與單價 | `lvr/age_relative.json` | 一種型態的一個屋齡組 |
| 三個模型的表現 | `model/metrics.json`、`model/metrics_by_district.json` | 一個模型在一段期間或一個行政區 |

`lvr/district_quarter.json` 有 12 區、3 種型態、26 季，最適合做可以篩選的儀表板。

## 容易弄錯的地方

- 比率與中位數不能加總或平均。Tableau 會自動把數字欄位設成 `SUM`，把好幾列放在同一個標記時，結果就不對。`low_use_rate`、`median_price` 這類欄位要確認一個標記只對到一列資料。
- `lvr/quarterly.json` 的 `home_type` 有一類是「全部」，和三種型態一起加總會重複計算。
- 用好幾個區的中位數算不出全市的中位數。全市數字直接用 `quarterly.json` 的「全部」。
- `sale_quarter` 與 `period` 是文字，`115Q2` 不會自動變成日期。文字的大小順序就是時間順序，直接排序即可。
- 低度使用比率分上半年與下半年，用電季節不同。比較歷年變化時，把 `half` 放進篩選或顏色，只比同一個半年。
- 沒有值的 `median_price` 是筆數不到 10 筆，不是 0。
- 最後一季還沒申報齊，`quarterly.json` 用 `is_partial` 標記。圖上要註明，或把它篩掉。
- 顯示低度使用比率時同時放上宅數。偏遠區的住宅少，比率容易跳動。

## 要標示的文字

- 低度使用住宅是平均每月用電在 60 度以下的住宅，不等於空屋。
- `vacancy/age.json` 的宅數是估算值，由官方比率乘上住宅數量。
- 資料來源與授權列在 [README](../README.md) 的最後一節。
