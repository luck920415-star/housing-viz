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

## 實價登錄的 JSON

- 產生指令：`uv run python -m pipeline.lvr.build`，再執行 `uv run python -m pipeline.lvr.export`
- 資料來源：內政部地政司「不動產買賣實價登錄批次資料」，臺北市 109 年第 1 季到 115 年第 3 季的季檔，政府資料開放授權條款第 1 版
- 範圍：臺北市 12 個行政區的住宅大樓、華廈與公寓，交易日期在 109 年第 1 季到 115 年第 2 季，篩選條件見 [cleaning_log.md](cleaning_log.md)
- 內容只有彙整結果，沒有門牌、編號與逐筆交易

共同欄位：

| 欄位 | 型別 | 說明 |
|---|---|---|
| `city`、`district` | 文字 | 縣市、行政區 |
| `home_type` | 文字 | 住宅大樓、華廈或公寓。`quarterly.json` 另外有 `全部` |
| `sale_quarter` | 文字 | 交易日期所在的季別，`115Q2` 代表 115 年第 2 季 |
| `sale_count` | 整數 | 成交筆數 |
| `median_price` | 數字 | 單價中位數，單位是萬元／坪，不含車位 |

單價中位數沒有控制屋齡、屋況與樓層。`district_quarter.json` 與 `age.json` 裡少於 10 筆的組別，中位數是空值。

### lvr/quarterly.json

一列代表一季的一種型態，共 104 列。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `lower_price`、`upper_price` | 數字 | 單價的第 25 與第 75 百分位數 |
| `yearly_change` | 數字 | 中位數和前一年同一季相比的變化，單位是 %，109 年是空值 |
| `is_partial` | 是非 | 這一季是否還沒申報齊 |

### lvr/district.json

一列代表一個行政區，共 12 列。最近四季是 `first_quarter` 到 `last_quarter`，前四季是再往前的四季。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `sale_count`、`previous_count` | 整數 | 最近四季、前四季的筆數 |
| `median_price`、`previous_price` | 數字 | 最近四季、前四季的單價中位數 |
| `change` | 數字 | 兩段期間中位數的變化，單位是 % |
| `gap_from_city` | 數字 | 最近四季的中位數和全市中位數的差距，單位是 % |
| `new_share`、`previous_new_share` | 數字 | 屋齡未滿 5 年的百分比，分母是有完工日期的交易。用來判斷單價變化是否和新屋變多同時發生 |
| `price_rank` | 整數 | 單價由高到低的排名 |

### lvr/district_quarter.json

一列代表一個行政區、一種型態的一季，共 936 列。沒有成交的組合也保留，筆數是 0。

### lvr/age.json

一列代表最近四季一種型態的一個屋齡組，共 19 列，沒有成交的組合不列。`type_share` 是該屋齡組占同型態的百分比。沒有完工日期的交易不計入。

### lvr/age_relative.json

短分析「老房子每坪一定比較便宜嗎？」使用。一列代表一種型態的一個屋齡組，共 20 列。期間是最近四個已經申報齊的季別，和 `age.json` 用的最近四季不同。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `group_order`、`group_name` | 整數、文字 | 屋齡組的順序與名稱 |
| `median_ratio` | 數字 | 每一筆單價除以同區同型態同期間的中位數，再取中位數。1 代表和同區同型態一樣 |

### lvr/age_district.json

一列代表一個行政區的公寓，共 12 列。`younger` 是屋齡 40 到 50 年，`older` 是 50 年以上。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `younger_count`、`older_count` | 整數 | 兩組的筆數 |
| `younger_price`、`older_price` | 數字 | 兩組的單價中位數，不到 10 筆是空值 |
| `gap_percent` | 數字 | 50 年以上比 40 到 50 年高多少，單位是 %。任一組不到 10 筆是空值 |

### lvr/addition.json

一列代表一種型態的一種增建，共 12 列，只計算 109 年第 3 季以後的交易。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `addition` | 文字 | 陽台外推、夾層、頂樓加蓋或其他增建 |
| `type_share` | 數字 | 占同型態交易的百分比。一筆可能有好幾種增建，加總會超過實際有增建的比例 |
| `price_gap` | 數字 | 和同區、同型態、同年、沒有任何增建的中位數相比，差距的中位數，單位是 %。只是兩組的差異，不代表增建造成價格變動 |
| `compared_count` | 整數 | 找得到比較基準的筆數 |

### lvr/filing_lag.json

一列代表一季，共 26 列，用來判斷最近的季別申報齊了沒有。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `observed_lag` | 整數 | 手上最新的季檔距離這一季有幾季 |
| `same_quarter`、`one_later`、`two_later`、`three_or_more_later` | 數字 | 交易出現在同一季、後一季、後兩季、後三季以上季檔的百分比，還沒有季檔可看的是空值 |

### lvr/cleaning_steps.json 與 lvr/cleaning_special.json

`cleaning_steps.json` 是每道篩選的 `step`、`before`、`removed`、`after`。`cleaning_special.json` 是各類特殊交易的 `category` 與 `matched`。

### lvr/geocode_levels.json

清理後的交易比對到門牌位置資料的層級。`level` 是 `exact`（到號）、`lane`（到巷弄）、`road`（到路段）或 `failed`，`sales` 是筆數，`share` 是比例。

### lvr/meta.json

| 欄位 | 說明 |
|---|---|
| `sale_count` | 清理後的總筆數 |
| `first_quarter`、`last_quarter` | 最早與最晚的季別 |
| `min_group_size` | 公布中位數需要的最少筆數 |
| `complete_quarters` | 短分析使用的期間，最近四個已經申報齊的季別的第一季與最後一季 |
| `cities` | 涵蓋的縣市 |
| `sources` | 資料名稱、提供機關、資料期間、授權與網址 |

## 房價模型的 JSON

由 `uv run python -m pipeline.model.train` 產生。模型的作法與限制見 [模型說明](model_card.md)。

`model` 欄位的 `rule` 是同區同型態中位數，`hedonic` 是特徵價格迴歸，`tree` 是 LightGBM。`metrics`、`tuning`、`alternatives` 等檔案共用這些指標：

| 欄位 | 說明 |
|---|---|
| `sales` | 筆數 |
| `median_ape` | 中位數絕對百分比誤差，0.0695 代表 6.95% |
| `mean_ape` | 平均絕對百分比誤差 |
| `within_10_percent` | 誤差在 10% 以內的比例 |
| `median_error` | 有正負號的誤差中位數，正值代表預測偏高 |

| 檔案 | 內容 |
|---|---|
| `model/metrics.json` | 三個模型在驗證期（`valid`）與測試期（`test`）的表現 |
| `model/metrics_by_district.json`、`model/metrics_by_home_type.json` | 測試期分行政區、分型態的表現 |
| `model/metrics_by_building_seen.json` | 測試期依同一門牌在訓練期有沒有成交過（`building_seen`）分開的表現 |
| `model/tuning.json` | LightGBM 各組設定在驗證期的表現，`rounds` 是樹的數量，`is_chosen` 是選用的一組 |
| `model/level_tuning.json` | 用訓練期最後 `quarters` 季的平均當價格水準，迴歸在驗證期的表現 |
| `model/alternatives.json` | 測試期的對照，只供說明，沒有用來挑選模型 |
| `model/hedonic_terms.json` | 迴歸的項目、係數與標準誤，應變數是 log(單價) |
| `model/price_index.json` | 控制房屋條件後的房價指數，109Q1 為 100 |
| `model/opponent.json` | 猜題對手在驗證期與測試期的表現，位置只有方格中心與取整的捷運距離 |
| `model/shap_importance.json` | 各項目平均讓 LightGBM 的預測改變多少，0.1966 代表 19.66%，不分增減 |
| `model/sample_steps.json` | 建模樣本每道篩選的筆數 |
| `model/meta.json` | 期間、筆數、離群值筆數、補值筆數、誤差差距的 95% 區間（`error_gap_interval`）與資料來源 |

## 房價猜猜看的 JSON

由 `uv run python -m pipeline.guess.export` 產生，要先跑過 `pipeline.model.train`。沒有門牌、精確座標與實價登錄編號。抽題的條件見 [清理紀錄](cleaning_log.md)。

### guess/questions.json

一列代表一題，共 300 題。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `id` | 整數 | 題號，順序已經打亂 |
| `district`、`road` | 文字 | 行政區、路段 |
| `lon`、`lat` | 數字 | 200 公尺方格中心的經緯度，不是房子的位置 |
| `mrt_station`、`mrt_distance` | 文字、整數 | 最近的捷運站、直線距離（公尺，取整到 50） |
| `home_type`、`has_elevator` | 文字、是非 | 型態、有無電梯 |
| `age` | 整數 | 交易時的屋齡（年），四捨五入 |
| `floor`、`total_floors` | 整數 | 樓層、總樓層，沒有填是空值 |
| `area` | 整數 | 不含車位的坪數，四捨五入 |
| `rooms`、`living_rooms`、`bathrooms` | 整數 | 房、廳、衛。都是 0 時，資料沒有說明是開放格局還是沒有填 |
| `has_management`、`has_parking` | 是非 | 有無管理組織、是否含車位 |
| `additions` | 文字清單 | 備註寫到的增建種類 |
| `sale_month` | 文字 | 交易的民國年月 |
| `price` | 數字 | 實際單價（萬元／坪），不含車位 |
| `model_price` | 數字 | 猜題對手的預測 |
| `hint_price` | 數字 | 提示，同區同型態在訓練期最後四季的單價中位數 |
| `base_price` | 數字 | 模型拆解的起點，等於模型在訓練資料的平均預測，換算成訓練期最後兩季的價格水準 |
| `factors` | 物件 | 各項目讓預測乘上的倍數。`base_price` 乘上全部倍數等於 `model_price`，四捨五入的差距在 0.5% 以內 |

### guess/meta.json

| 欄位 | 說明 |
|---|---|
| `question_count`、`per_district`、`round_size` | 題數、每區題數、一輪幾題 |
| `cell_meters`、`distance_step` | 方格邊長、捷運距離的取整單位（公尺） |
| `periods` | 訓練、驗證與測試期 |
| `hint_quarters`、`level_quarters` | 提示使用的期間、價格水準使用的期間 |
| `opponent_test` | 猜題對手在測試期的表現 |
| `factor_labels` | 拆解項目的中文名稱 |
| `sample_steps` | 出題條件每一步剩下的筆數 |
| `sources` | 資料名稱、提供機關、資料期間、授權與網址 |

## 只留在本機的逐筆資料

`data/interim/lvr/location.parquet` 是每筆交易比對到的座標，`match_level` 是比對層級，`x`、`y` 是 TWD97 TM2，`lon`、`lat` 是經緯度。`data/interim/model/test_prediction.parquet` 是測試期每筆交易的特徵與三個模型的預測單價，`data/interim/model/test_shap.parquet` 是各項目的 SHAP 值（log），各欄相加等於 log(預測單價)。`test_shap_opponent.parquet` 是猜題對手的 SHAP 值。`test_prediction.parquet` 的 `opponent` 是猜題對手的預測，`shown_lon`、`shown_lat`、`shown_mrt_distance` 是模糊化後的位置與捷運距離。這些檔案都不進 git。

`data/interim/lvr/sale.parquet` 一列代表一筆清理後的交易，有完整門牌，不進 git，也不給前端使用。

| 欄位 | 說明 |
|---|---|
| `sale_id`、`address`、`note` | 實價登錄的編號、門牌與備註原文 |
| `sale_date`、`sale_year`、`sale_quarter` | 交易日期、民國年、季別 |
| `file_season`、`filing_lag` | 出自哪一份季檔，和交易那一季相差幾季 |
| `home_type`、`is_type_from_floors` | 型態，以及是否由套房依總樓層歸類 |
| `main_use` | 登記用途 |
| `floor`、`total_floors`、`is_ground_floor` | 樓層、總樓層、是否一樓 |
| `built_date`、`age_years` | 完工日期、交易時的屋齡（年） |
| `rooms`、`living_rooms`、`bathrooms` | 房、廳、衛的數量 |
| `has_elevator`、`has_management` | 有無電梯、管理組織，空值代表沒有填 |
| `has_parking` | 是否含車位 |
| `area_ping`、`home_price_wan`、`unit_price` | 不含車位的坪數、總價（萬元）、單價（萬元／坪） |
| `is_price_outlier`、`is_tiny_area` | 單價離群、未滿 5 坪的旗標，只供檢視 |
| `has_addition` | 備註有任何一種增建 |
| `has_balcony_addition`、`has_mezzanine`、`has_rooftop_addition`、`has_other_addition`、`has_unspecified_addition` | 陽台外推、夾層、頂樓加蓋、其他增建、沒有寫種類的增建 |
| `has_lease`、`is_bare_shell`、`price_includes_extras` | 備註寫含租約、毛胚屋、總價含裝潢或稅費等項目 |
