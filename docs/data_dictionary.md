# 資料字典

記錄 `data/processed/` 每個輸出檔的欄位。

## vacancy/districts.geojson

- 產生指令：`uv run python -m pipeline.vacancy.boundary`
- 資料來源：內政部國土測繪中心「鄉鎮市區界線(TWD97經緯度)」，114 年 3 月 18 日版，政府資料開放授權條款第 1 版
- 一個圖徵代表：一個行政區，共 41 區
- 處理方式：兩市取自同一份圖資，確認相鄰的區沒有重疊與縫隙後，以 40 公尺的容許誤差一起簡化。座標為 WGS84 經緯度

| 欄位 | 型別 | 說明 |
|---|---|---|
| `city` | 文字 | 縣市 |
| `district` | 文字 | 行政區 |
| `lon`、`lat` | 數字 | 行政區內部代表點的經緯度，用來排列街區與放置宅數圓圈 |

## 空屋之城的 JSON

- 產生指令：`uv run python -m pipeline.vacancy.build`，再執行 `uv run python -m pipeline.vacancy.export`
- 資料來源：內政部不動產資訊平台「低度使用(用電)住宅、待售新成屋」與「房屋稅籍住宅類數量」，資料期間 109 年上半年到 114 年下半年
- 查詢寫在 [pipeline/sql](../pipeline/sql/README.md)，比率的修正方式見 [cleaning_log.md](cleaning_log.md)

共同欄位：

| 欄位 | 型別 | 說明 |
|---|---|---|
| `city` | 文字 | 縣市，`全國` 代表全國 |
| `period` | 文字 | 期別，`114H2` 代表 114 年下半年 |
| `low_use_homes` | 整數 | 低度使用（用電）住宅宅數，官方推估值 |
| `low_use_rate` | 數字 | 低度使用住宅比率，單位是 % |

### vacancy/latest.json

一列代表最新一期的一個行政區，共 41 列。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `district` | 文字 | 行政區 |
| `housing_stock` | 整數 | 同期房屋稅籍住宅類數量 |
| `city_share` | 數字 | 占全市低度使用住宅的百分比 |
| `windows_total` | 整數 | 總窗數，一扇窗 100 宅 |
| `windows_dark` | 整數 | 暗窗數，代表低度使用住宅 |

窗戶數的捨入規則是總窗數與暗窗數分別四捨五入，不為了湊整調整。住宅很少的行政區，窗戶呈現的比率會和實際比率有落差，所以網站顯示比率時一定同時顯示實際宅數與比率。

### vacancy/trend.json

一列代表全國或一個縣市的一期，共 36 列。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `year` | 整數 | 民國年 |
| `half` | 整數 | 1 是上半年，2 是下半年 |
| `rate_change` | 數字 | 和前一年同一個半年相差的百分點，第一年是空值 |

### vacancy/age.json

一列代表最新一期全國或一個縣市的一個屋齡組，共 21 列。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `group_order` | 整數 | 組別順序 |
| `group_name` | 文字 | 官方的屋齡分組名稱 |
| `estimated_homes` | 整數 | 低度使用宅數的估算值，由比率乘上同期、同屋齡的房屋稅籍住宅類數量 |
| `estimated_share` | 數字 | 占該地區估算宅數的百分比 |
| `stock_share` | 數字 | 該屋齡組占該地區全部住宅的百分比 |

### vacancy/area.json

一列代表最新一期全國或一個縣市的一個面積組，共 15 列。欄位有 `group_order`、`group_name` 與 `low_use_rate`。官方的面積分組和房屋稅籍資料對不起來，所以沒有宅數。

### vacancy/meta.json

網站文字用到的設定值，來自 `pipeline/config.py`。

| 欄位 | 說明 |
|---|---|
| `latest_period`、`first_period` | 資料的最新與最早一期 |
| `homes_per_window` | 一扇窗代表的宅數 |
| `low_use_kwh` | 低度使用的每月用電度數門檻 |
| `cities` | 空屋之城涵蓋的縣市 |
| `recomputed_periods` | 比率改用重算值的期別 |
| `sources` | 資料名稱、提供機關、資料期間、授權與網址 |
